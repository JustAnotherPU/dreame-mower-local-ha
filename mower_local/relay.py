"""Relay mode: the mower's session is passed byte for byte to the real vendor broker, and every PUBLISH both ways is
recorded, so the formats the vendor app sends can be learned while the app works normally.

Nothing is injected, dropped or changed. The mower's CONNECT (its credentials included) goes where it normally goes
and is never logged or recorded. The upstream address comes from a public resolver or the upstream_host option,
never from this host's resolver (your DNS points the broker name here), and an address of this host is refused.
"""
import asyncio
import base64
import collections
import datetime
import hashlib
import html
import ipaddress
import json
import logging
import os
import re
import socket
import ssl
import struct
import time
import urllib.request

from . import mqtt_codec as m
from . import tables

log = logging.getLogger(__name__)

# asked in turn, certificates checked. Quad9 answers HTTP/1.1 with 505 (it wants HTTP/2, which urllib lacks).
DOH = ("https://1.1.1.1/dns-query", "https://dns.google/dns-query")
CONNECT_TIMEOUT = 10.0  # seconds for the upstream TCP connect and TLS handshake
RELAY_DIR = "relay"
FILE_CAP = 20 * 1024 * 1024  # bytes per JSONL file; a full file continues in <date>.<n>.jsonl
KEEP_FILES = 30
RECENT = 100  # commands kept in memory for the sensor and the /relay page
# a key holding any of these (any case, any depth) has its value masked; it over-masks some keys on purpose
SECRET_PARTS = ("sn", "serial", "token", "mac", "did", "uid", "pwd", "pass", "pin", "ssid", "lat", "lon", "secret",
                "email", "user", "sign", "auth", "cert")
SECRET_KEYS = {"ip", "localip", "key"}  # masked on an exact match only (as parts they are in too many keys)
_MAC = re.compile(r"\b[0-9A-Fa-f]{2}([:-])(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}\b"
                  r"|\b[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}\b|\b[0-9A-Fa-f]{12}\b")
_URL_QUERY = re.compile(r"(https?://[^\s?#\"']*)\?[^\s#\"']*")
BACKOFF_MAX = 300.0  # seconds between upstream tries after failures in a row


class Refused(Exception):
    pass


def resolve_public(name, urls=DOH, context=None, timeout=5.0):
    """IPv4 addresses of name over DNS-over-HTTPS (RFC 8484 wire format, the resolvers' certificates checked), []
    when none answers. Plain DNS is never used: this host's resolver points the broker name at the add-on, and an
    unauthenticated answer could send the mower's credentials anywhere."""
    question = b"".join(bytes([len(p)]) + p.encode("ascii") for p in name.split(".")) + b"\0" + struct.pack(">HH", 1, 1)
    query = base64.urlsafe_b64encode(struct.pack(">HHHHHH", 0, 0x0100, 1, 0, 0, 0) + question).rstrip(b"=").decode()
    ctx = context or ssl.create_default_context()
    for url in urls:
        req = urllib.request.Request(f"{url}?dns={query}", headers={"Accept": "application/dns-message"})
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                found = _answers(r.read(4096), question)
        except (OSError, ValueError, struct.error, IndexError) as e:  # URLError and SSL errors are OSErrors
            log.info("relay: DNS-over-HTTPS answer not used (%s)", type(e).__name__)
            continue
        if found:
            return found
    return []


def _answers(data, question):
    _, flags, _, an = struct.unpack(">HHHH", data[:8])
    if flags & 0x000F or not data[12:].startswith(question):
        raise ValueError("not the answer to our question")
    i, out = 12 + len(question), []
    for _ in range(an):
        while data[i] and data[i] & 0xC0 != 0xC0:  # the answer's name: labels, or a pointer
            i += data[i] + 1
        i += 2 if data[i] else 1
        kind, klass, _, size = struct.unpack(">HHIH", data[i:i + 10])
        if kind == 1 and klass == 1 and size == 4:
            out.append(socket.inet_ntoa(data[i + 10:i + 14]))
        i += 10 + size
    return out


def fingerprint(der):
    return hashlib.sha256(der).hexdigest()


class Upstream:
    """Opens the TLS connection to the real broker for one mower session."""

    def __init__(self, name, port, own, upstream_host="", pin="", insecure=False, resolve=resolve_public,
                 context=None):
        self.name, self.port, self.own = name, port, set(own)
        self.upstream_host, self.insecure = upstream_host, insecure is True
        self.pin = pin.replace(":", "").lower()
        self._resolve = resolve
        self._delay, self._next_try = 0.0, 0.0  # backoff after failures in a row
        if context is None:
            context = ssl.create_default_context()  # the system CAs and the hostname
            if self.pin or self.insecure:  # checked by fingerprint below, or (insecure) not at all
                context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
        self.context = context

    async def open(self, local=""):
        """(reader, writer) of a checked TLS connection to the vendor broker, or raise. After a failure the next
        tries wait 2, 4, 8 ... up to BACKOFF_MAX seconds; sessions in between are refused at once."""
        if time.monotonic() < self._next_try:
            raise Refused(f"vendor broker failed just before; next try in {self._next_try - time.monotonic():.0f} s")
        try:
            got = await self._open(local)
        except BaseException:
            self._delay = min(max(self._delay * 2, 2.0), BACKOFF_MAX)
            self._next_try = time.monotonic() + self._delay
            raise
        self._delay = self._next_try = 0.0
        return got

    async def _open(self, local):
        ips = [self.upstream_host] if self.upstream_host else await asyncio.to_thread(self._resolve, self.name)
        if not ips:
            raise Refused("the broker name did not resolve over DNS-over-HTTPS; set upstream_host")
        ip = ips[0]
        if ip in self.own | {local} or ipaddress.ip_address(ip).is_unspecified:
            raise Refused("the upstream address is this host: relaying would loop")
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(
                ip, self.port, ssl=self.context, server_hostname=self.name), CONNECT_TIMEOUT)
        except ssl.SSLCertVerificationError:
            await self._log_fingerprint(ip)
            raise
        if self.pin:
            got = fingerprint(writer.get_extra_info("ssl_object").getpeercert(binary_form=True))
            if got != self.pin:
                writer.close()
                raise Refused("the upstream certificate does not match upstream_fingerprint")
        elif self.insecure:
            log.warning("relay: upstream certificate NOT checked (upstream_insecure is on)")
        return reader, writer

    async def _log_fingerprint(self, ip):
        """After a failed check: the certificate's sha256, so the owner can compare it and set upstream_fingerprint."""
        ctx = ssl.create_default_context()
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
        try:
            _, w = await asyncio.wait_for(asyncio.open_connection(ip, self.port, ssl=ctx,
                                                                  server_hostname=self.name), CONNECT_TIMEOUT)
            der = w.get_extra_info("ssl_object").getpeercert(binary_form=True)
            w.close()
            log.warning("relay: the upstream certificate is not trusted by the system CAs; its sha256 is %s. Set "
                        "upstream_fingerprint to it only if you checked it is the vendor's broker", fingerprint(der))
        except (OSError, TimeoutError, ssl.SSLError):
            pass


def _secret_key(k):
    k = str(k).lower()
    return k in SECRET_KEYS or any(p in k for p in SECRET_PARTS)


def _mask(v, did):
    if isinstance(v, dict):
        serial = (v.get("siid"), v.get("piid")) == tables.SERIAL  # the serial travels as a property value
        return {("<DID>" if did and str(k) == did else k):
                ("<masked>" if _secret_key(k) or serial and k == "value" else _mask(x, did)) for k, x in v.items()}
    if isinstance(v, list):
        return [_mask(x, did) for x in v]
    if isinstance(v, str):
        if v[:1] in ("{", "["):  # JSON inside a string: masked inside, then written back compact
            try:
                return json.dumps(_mask(json.loads(v), did), separators=(",", ":"), ensure_ascii=False)
            except (ValueError, RecursionError):
                pass
        v = v.replace(did, "<DID>") if did else v
        return _MAC.sub("<MAC>", _URL_QUERY.sub(r"\1?<masked>", v))
    if type(v) is int and did and str(v) == did:
        return "<DID>"
    return v


def mask_topic(topic):
    parts = topic.split("/")
    if len(parts) > 2 and parts[2]:
        parts[2] = "<DID>"
    if len(parts) > 4 and parts[3]:
        parts[3] = "<UID>"
    return "/".join(parts)


def summary(body):
    """'method' plus siid/aiid and the 2:50 key or opcode, for the sensor."""
    if not isinstance(body, dict):
        return "?"
    method, params = str(body.get("method"))[:40], body.get("params")
    if isinstance(params, dict):
        where = f" {params.get('siid')}:{params.get('aiid', params.get('piid'))}"
        items = params.get("in")
        if isinstance(items, list) and items and isinstance(items[0], dict):
            it = items[0]
            where += f" {it.get('m')} {it.get('t', it.get('o'))}"
        return method + where
    if isinstance(params, list) and params and isinstance(params[0], dict):
        return f"{method} " + ",".join(f"{p.get('siid')}:{p.get('piid')}" for p in params[:4])
    return method


class Recorder:
    """Masked JSONL of every PUBLISH both ways under <root>/relay/, and the recent app commands with their replies."""

    def __init__(self, root, did=lambda: None, clock=None):
        self.folder = root / RELAY_DIR
        self._did = did
        self._now = clock or (lambda: datetime.datetime.now(datetime.timezone.utc))
        self.recent = collections.deque(maxlen=RECENT)
        self._waiting = {}  # command id -> its entry in recent
        self.on_reply = lambda command, reply: None  # __main__: robot.relay_reply, with the masked bodies
        self.failed = False
        self._path, self._size = None, 0  # the file being written and its size

    def _next_file(self, day, need):
        """Pick the file to write (a new day, or the current one full) and prune old files: not on every line."""
        self.folder.mkdir(parents=True, exist_ok=True)
        n, path = 0, self.folder / f"{day}.jsonl"
        while path.exists() and path.stat().st_size + need > FILE_CAP:
            n += 1
            path = self.folder / f"{day}.{n}.jsonl"
        self._path, self._size = path, path.stat().st_size if path.exists() else 0
        for old in sorted(self.folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[:-KEEP_FILES + 1]:
            old.unlink(missing_ok=True)

    def clear(self):
        """Delete every recording (the JSONL files under relay/) and forget the recent commands."""
        self.recent.clear()
        self._waiting.clear()
        self._path, n = None, 0
        for f in self.folder.glob("*.jsonl") if self.folder.is_dir() else ():
            f.unlink(missing_ok=True)
            n += 1
        log.info("relay recordings cleared (%d files)", n)
        return n

    def last(self):
        return self.recent[-1] if self.recent else None

    def record(self, direction, topic, payload, **extra):
        did = self._did() or ""
        try:
            body = json.loads(payload)
        except (ValueError, RecursionError):  # UnicodeDecodeError is a ValueError
            body = None
        entry = {"at": self._now().isoformat(timespec="milliseconds"), "dir": direction, "topic": mask_topic(topic),
                 **extra}
        if body is None:
            entry["bytes"] = len(payload)
        else:
            entry["body"] = _mask(body, did)
        self._write(entry)
        inner = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
        rid = inner.get("id") if isinstance(inner, dict) else None
        rid = rid if type(rid) in (int, str) else None
        if extra.get("dropped"):  # shown on the page too, never matched with a reply
            self.recent.append({"at": entry["at"], "summary": f"DROPPED ({extra['dropped']})", "body": entry.get("body"),
                                "reply": None})
            return
        if direction == "to_mower" and isinstance(body, dict) and "method" in body and topic.startswith("/ctrl/"):
            cmd = {"at": entry["at"], "summary": summary(_mask(body, did))[:255], "body": entry["body"], "reply": None}
            self.recent.append(cmd)
            if rid is not None:
                self._waiting[rid] = cmd
                while len(self._waiting) > RECENT:
                    self._waiting.pop(next(iter(self._waiting)))
        elif direction == "from_mower" and rid in self._waiting and topic.startswith("/recv/"):
            cmd = self._waiting.pop(rid)
            cmd["reply"] = _mask(inner, did)
            try:
                self.on_reply(cmd["body"], cmd["reply"])
            except Exception:
                log.exception("relay: reading an app reply failed")

    def _write(self, entry):
        line = (json.dumps(entry, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
        try:
            day = self._now().strftime("%Y-%m-%d")
            if self._path is None or not self._path.name.startswith(day) or self._size + len(line) > FILE_CAP:
                self._next_file(day, len(line))
            fd = os.open(self._path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            with os.fdopen(fd, "ab") as f:
                f.write(line)
            self._size += len(line)
            self.failed = False
        except OSError as e:
            if not self.failed:
                log.warning("relay record not written: %s", type(e).__name__)
            self.failed = True


def split(buf, max_size=m.MAX_PACKET):
    """(the raw bytes of every complete MQTT packet in buf, the leftover). Raises ProtocolError like m.parse."""
    out, pos = [], 0
    while len(buf) - pos >= 2:
        length, mult, i = 0, 1, pos + 1
        while True:
            if i - pos > 4:
                raise m.ProtocolError("remaining length longer than 4 bytes")
            if i >= len(buf):
                return out, buf[pos:]
            length += (buf[i] & 0x7F) * mult
            mult *= 128
            i += 1
            if not buf[i - 1] & 0x80:
                break
        if length > max_size:
            raise m.ProtocolError("packet exceeds the size cap")
        if len(buf) - i < length:
            break
        out.append(buf[pos:i + length])
        pos = i + length
    return out, buf[pos:]


async def pump(src, dst, on_packet, pending=b"", keep=None):
    """Forward whole packets from src to dst, each one's bytes unchanged, until src closes. pending: bytes read before
    and not forwarded yet. keep(pkt, raw) False drops a packet (keep answers the sender itself). on_packet sees every
    forwarded packet. Whole packets only, so a packet written by keep to the other side never lands inside one. A
    malformed stream raises ProtocolError: the session ends rather than pass what cannot be checked."""
    buf = pending
    while True:
        raws, buf = split(buf)
        for raw in raws:
            pkt = m.parse(raw)[0][0]
            if keep is not None and not keep(pkt, raw):
                continue
            dst.write(raw)
            try:
                on_packet(pkt)
            except Exception:
                log.exception("relay: recording a packet failed")
        if raws:
            await dst.drain()
        data = await src.read(65536)
        if not data:
            return
        buf += data


OTA_WORDS = re.compile(r"ota|upgrade|firmware|otc", re.I)  # in a method name (miIO.ota, ota_*, _otc.info)
OTA_URL = re.compile(r"https?://[^\s\"']+", re.I)
OTA_FILE = re.compile(r"\.(bin|pkg|img|zip|tar\.gz)$", re.I)
OTA_OP = 8  # tables.py: task opcode 8 is OTA
OTA_PAIRS = ()  # (siid, aiid) pairs known as OTA on this mower: none in tables.py or PROTOCOL.md yet
VOICE_OP = 16  # task opcode 16: download a voice pack (vendor app, relay 11 Dec: d {"url", "type": 0})
VOICE_URL = re.compile(r"https://static\.tsingting\.tech/p\d{1,6}/audio_ogg/[A-Za-z_]{2,8}\.tar\.gz")


def voice_pack(v):
    """True for exactly the vendor app's voice pack task: o 16, d {"url": a Dreame audio_ogg archive, "type": int}."""
    d = v.get("d")
    return (type(v.get("o")) is int and v["o"] == VOICE_OP and isinstance(d, dict) and set(d) == {"url", "type"}
            and type(d["type"]) is int and isinstance(d["url"], str) and VOICE_URL.fullmatch(d["url"]) is not None)


def ota_reason(payload):
    """Why a PUBLISH from the vendor broker looks like a firmware update, or None. Errs on the side of dropping."""
    try:
        body = json.loads(payload)
    except (ValueError, RecursionError):
        low = payload.lower()
        return "raw bytes with an ota key" if b'"ota' in low or b"ota_" in low else None
    return _ota_in(body)


def _ota_in(v):
    if isinstance(v, dict):
        method = v.get("method")
        if isinstance(method, str) and OTA_WORDS.search(method):
            return f"method {method[:40]}"
        if voice_pack(v):
            return None  # a voice pack archive, not firmware: the mower fetches it itself
        if type(v.get("o")) is int and v["o"] == OTA_OP:
            return "task opcode 8 (OTA)"
        if (v.get("siid"), v.get("aiid")) in OTA_PAIRS:
            return "an OTA action"
        values = v.values()
    elif isinstance(v, list):
        values = v
    elif isinstance(v, str):
        for url in OTA_URL.findall(v):
            path = url.split("?", 1)[0].split("#", 1)[0]
            if OTA_FILE.search(path) or "/ota" in path.lower() or "firmware" in url.lower():
                return "a firmware URL"
        return None
    else:
        return None
    for x in values:
        found = _ota_in(x)
        if found:
            return found
    return None


class RelayPage:
    """GET /relay on ingress: the recent app commands, newest first, as plain JSON in <pre> blocks."""

    def __init__(self, recorder):
        self.recorder = recorder
        self.routes = {("GET", "/relay"): (self._page, "ingress"), ("GET", "/relay.js"): (self._js, "ingress"),
                       ("POST", "/relay/clear"): (self._clear, "ingress")}

    async def _clear(self, ctx, req, body):
        return 200, {"ok": True, "deleted_files": await asyncio.to_thread(self.recorder.clear)}, {}

    async def _js(self, ctx, req, body):
        return 200, _JS, {"Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-store",
                          "X-Content-Type-Options": "nosniff"}

    async def _page(self, ctx, req, body):
        rows = []
        for c in reversed(self.recorder.recent):
            text = json.dumps({"command": c["body"], "reply": c["reply"]}, indent=1, ensure_ascii=False)
            rows.append(f"<h3>{html.escape(c['at'])} {html.escape(c['summary'])}</h3><pre>{html.escape(text)}</pre>")
        page = ("<!doctype html><meta charset=utf-8><title>Relay</title><h1>Commands from the app</h1>"
                "<p>Recordings can hold maps, schedules and other private data. They are kept out of backups; clear "
                "them when you are done.</p><p><button type=button id=clear>Clear recordings</button> "
                "<span id=msg role=status></span></p><script src=relay.js></script>"
                + ("".join(rows) or "<p>None recorded yet (relay mode off, or no app command since the start).</p>"))
        return 200, page.encode(), {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
                                    "X-Content-Type-Options": "nosniff",
                                    "Content-Security-Policy": "default-src 'none'; script-src 'self'; "
                                                               "connect-src 'self'; base-uri 'none'"}


_JS = b"""document.getElementById("clear").addEventListener("click", async () => {
  if (!confirm("Delete every relay recording? This cannot be undone.")) return;
  const r = await fetch("relay/clear", {method: "POST", headers: {"Content-Type": "application/json"}, body: "{}"});
  document.getElementById("msg").textContent = r.ok ? "Cleared." : "Not cleared (" + r.status + ").";
  if (r.ok) setTimeout(() => location.reload(), 800);
});
"""
