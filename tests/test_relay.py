"""Relay mode: a fake vendor broker upstream, the real broker in relay mode, and a fake mower client."""
import asyncio
import base64
import contextlib
import http.server
import json
import logging
import shutil
import socket
import ssl
import struct
import subprocess
import threading
import urllib.parse
from pathlib import Path

import pytest
from conftest import DID, MODEL, UID, client_ssl

from mower_local import guard, relay
from mower_local import mqtt_codec as m
from mower_local.broker import Broker, tls_context
from mower_local.robot import Robot

NAME = "broker.test"
SECRET = "pw-never-logged-42"


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 10))


@pytest.fixture(scope="session")
def upstream_files(tmp_path_factory):
    """A throwaway certificate for the fake vendor broker, valid for NAME (tmp dir only, never committed)."""
    openssl = shutil.which("openssl")
    if openssl is None:
        pytest.skip("openssl CLI not available")
    d = tmp_path_factory.mktemp("up")
    cert, key = d / "up-cert.pem", d / "up-key.pem"
    subprocess.run([openssl, "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                    "-keyout", str(key), "-out", str(cert), "-days", "1", "-subj", f"/CN={NAME}",
                    "-addext", f"subjectAltName=DNS:{NAME},IP:127.0.0.1"], check=True, capture_output=True)
    return str(cert), str(key)


class FakeVendor:
    """Records every byte it gets; answers CONNACK, then sends what the test queues."""

    def __init__(self):
        self.got, self.sent, self.connections, self.to_send = b"", b"", 0, []
        self.writer, self.connack = None, 0

    async def handle(self, reader, writer):
        self.connections += 1
        self.writer = writer
        buf = b""
        while data := await reader.read(65536):
            self.got += data
            packets, buf = m.parse(buf + data)
            for pkt in packets:
                if isinstance(pkt, m.Connect):
                    self.send(m.build_connack(self.connack))
                    for raw in self.to_send:
                        self.send(raw)

    def send(self, raw):
        self.sent += raw
        self.writer.write(raw)


@contextlib.asynccontextmanager
async def setup(tls_files, upstream_files, own=(), pin="", context="trusted", resolve=None, broker=None):
    vendor = FakeVendor()
    up = await asyncio.start_server(vendor.handle, "127.0.0.1", 0, ssl=tls_context(*upstream_files))
    port = up.sockets[0].getsockname()[1]
    if context == "trusted":
        context = ssl.create_default_context(cafile=upstream_files[0])
    b = broker or Broker(DID, device_ip="::1")  # relay mode needs the mower pinned by a local session first
    b.relay = relay.Upstream(NAME, port, own, upstream_host="" if resolve else "127.0.0.1", pin=pin,
                             context=context, resolve=resolve or (lambda n: []))
    server = await b.start("::1", 0, tls_context(*tls_files))  # the mower on ::1, the vendor on 127.0.0.1: two hosts
    try:
        yield b, server.sockets[0].getsockname()[1], vendor
    finally:
        await b.stop()
        up.close()
        await up.wait_closed()


async def mower(port, extra=b""):
    r, w = await asyncio.open_connection("::1", port, ssl=client_ssl())
    raw = m.build_connect(f"device_{DID}", "user-placeholder", SECRET, 30) + extra
    w.write(raw)
    return r, w, raw


async def read_until(reader, n, timeout=3.0, quiet_ok=False):
    data = b""
    while len(data) < n:
        try:
            chunk = await asyncio.wait_for(reader.read(65536), timeout)
        except (ConnectionError, ssl.SSLError):
            break
        except TimeoutError:
            if not quiet_ok:  # a closed connection is not the same as a quiet one
                raise
            break
        if not chunk:
            break
        data += chunk
    return data


APP = json.dumps({"id": 501, "method": "action", "params": {"did": DID, "siid": 2, "aiid": 50,
                                                            "in": [{"m": "s", "t": "BAT", "d": {"type": "power",
                                                                                                 "value": [20, 90, 1]}}]}})
REPLY = json.dumps({"id": 501, "data": {"id": 501, "result": {"siid": 2, "aiid": 50, "code": 0,
                                                              "out": [{"r": 0}]}}})


def test_bytes_pass_unchanged_both_ways_and_publishes_are_recorded(tls_files, upstream_files, tmp_path, caplog):
    caplog.set_level(logging.DEBUG)

    async def go():
        async with setup(tls_files, upstream_files) as (b, port, vendor):
            b.recorder = rec = relay.Recorder(tmp_path, did=lambda: b.did)
            seen = []
            b.on_robot_publish(lambda t, p: seen.append(t))
            down = [m.build_suback(1, [1]), m.build_publish(f"/ctrl/{DID}/", APP.encode(), 1, 9)]
            vendor.to_send = down
            sub = m.build_subscribe(1, [(f"/ctrl/{DID}/", 1)])
            r, w, raw = await mower(port, extra=sub)
            got = await read_until(r, len(m.build_connack(0)) + sum(map(len, down)))
            up_more = m.build_puback(9) + m.build_publish(f"/recv/{DID}/{UID}/{MODEL}/eu/", REPLY.encode(), 1, 3) \
                + m.build_pingreq()
            w.write(up_more)
            await w.drain()
            for _ in range(100):
                if len(vendor.got) >= len(raw) + len(up_more):
                    break
                await asyncio.sleep(0.02)
            w.close()
            return vendor, got, raw + up_more, rec, seen
    vendor, got, mower_sent, rec, seen = run(go())
    assert vendor.got == mower_sent  # the CONNECT, SUBSCRIBE, PUBACK, PUBLISH and PINGREQ, byte for byte
    assert got == vendor.sent  # CONNACK, SUBACK and the app's PUBLISH, byte for byte
    assert seen == [f"/recv/{DID}/{UID}/{MODEL}/eu/"]  # the mower's publishes still reach the add-on's handlers
    last = rec.last()
    assert last["summary"] == "action 2:50 s BAT"
    assert last["body"]["params"]["in"][0]["d"] == {"type": "power", "value": [20, 90, 1]}
    assert last["body"]["params"]["did"] == "<masked>" and last["reply"]["result"]["out"] == [{"r": 0}]
    lines = [json.loads(x) for f in (tmp_path / "relay").glob("*.jsonl") for x in f.read_text().splitlines()]
    assert [x["dir"] for x in lines] == ["to_mower", "from_mower"]
    assert lines[1]["topic"] == f"/recv/<DID>/<UID>/{MODEL}/eu/"
    text = "".join(f.read_text() for f in (tmp_path / "relay").glob("*.jsonl")) + caplog.text
    assert SECRET not in text and "user-placeholder" not in text and DID not in text and UID not in text


def test_failed_certificate_check_closes_the_mower_session(tls_files, upstream_files, caplog):
    async def go():
        async with setup(tls_files, upstream_files, context=None) as (b, port, vendor):  # system CAs only
            r, w, _ = await mower(port)
            data = await read_until(r, 1)
            return data, vendor.got
    data, vendor_got = run(go())
    assert data == b""  # closed, no CONNACK from us
    assert b"device_" not in vendor_got  # the CONNECT never went to an unchecked broker
    assert "not trusted by the system CAs" in caplog.text and SECRET not in caplog.text


def test_pinned_fingerprint(tls_files, upstream_files):
    pem = open(upstream_files[0]).read()
    pin = relay.fingerprint(ssl.PEM_cert_to_DER_cert(pem))

    async def go(p):
        async with setup(tls_files, upstream_files, pin=p, context=None) as (b, port, vendor):
            r, w, _ = await mower(port)
            return await read_until(r, 4), vendor.got
    data, _ = run(go(":".join(pin[i:i + 2] for i in range(0, 64, 2)).upper()))
    assert data == m.build_connack(0)
    data, got = run(go("0" * 64))
    assert data == b"" and b"device_" not in got


@pytest.mark.parametrize("own, answer", [({"127.0.0.1"}, "127.0.0.1"),  # one of this host's listed addresses
                                         (set(), "::1")])  # the address the mower dialled
def test_no_loop_to_this_host(tls_files, upstream_files, caplog, own, answer):
    async def go():
        async with setup(tls_files, upstream_files, own=own, resolve=lambda n: [answer]) \
                as (b, port, vendor):
            r, w, _ = await mower(port)
            return await read_until(r, 1), vendor.connections
    data, connections = run(go())
    assert data == b"" and connections == 0
    assert "relaying would loop" in caplog.text


def doh_answer(query, ip):
    """The wire answer a DNS-over-HTTPS resolver gives: the question echoed and one A record."""
    head, question = query[:12], query[12:]
    return head[:2] + struct.pack(">HHHHH", 0x8180, 1, 1, 0, 0) + question + b"\xc0\x0c" + \
        struct.pack(">HHIH", 1, 1, 60, 4) + socket.inet_aton(ip)


@contextlib.contextmanager
def doh_server(upstream_files, ip="203.0.113.7"):
    asked = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["dns"][0]
            query = base64.urlsafe_b64decode(q + "=" * (-len(q) % 4))
            asked.append((self.headers["Accept"], query))
            body = doh_answer(query, ip)
            self.send_response(200)
            self.send_header("Content-Type", "application/dns-message")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(*upstream_files)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f"https://127.0.0.1:{srv.server_address[1]}/dns-query", asked
    finally:
        srv.shutdown()
        srv.server_close()


def test_dns_over_https_with_a_checked_certificate(upstream_files):
    with doh_server(upstream_files) as (url, asked):
        trusted = ssl.create_default_context(cafile=upstream_files[0])
        assert relay.resolve_public(NAME, (url,), trusted, 2.0) == ["203.0.113.7"]
        assert asked[0][0] == "application/dns-message"
        n = len(asked)
        assert relay.resolve_public(NAME, (url,), ssl.create_default_context(), 2.0) == []  # untrusted: no answer
        assert len(asked) == n  # the query never left over an unchecked connection
        assert relay.resolve_public(NAME, ("https://127.0.0.1:1/dns-query", url), trusted, 2.0) == ["203.0.113.7"]


def test_relay_never_uses_plain_dns():
    src = Path(relay.__file__).read_text()
    assert "SOCK_DGRAM" not in src and "sendto" not in src


def test_guard_and_robot_send_nothing_in_relay_mode():
    for kw in ({}, {"commands": True, "settings_write": True, "map_edit": True, "schedule_edit": True}):
        with pytest.raises(guard.Denied):
            guard.check_ctrl("get_properties", [{"siid": 2, "piid": 1}], DID, relay=True, **kw)
    with pytest.raises(guard.Denied):
        guard.check_result({"method": "local.time", "params": 1765400000}, relay=True)

    async def go():
        b = Broker(DID)
        b.relay = object()
        r = Robot(b, relay=True, poll_delay=0)
        r._on_state(True)
        await asyncio.sleep(0.05)
        r._on_publish(f"/query/{DID}/{UID}/{MODEL}/eu/", json.dumps({"id": 3, "method": "local.query_time"}).encode())
        r._on_publish(f"/recv/{DID}/{UID}/{MODEL}/eu/", json.dumps(
            {"id": 9, "data": {"id": 9, "result": [{"siid": 3, "piid": 1, "code": 0, "value": 77}]}}).encode())
        return r._tasks, r.cache
    tasks, cache = run(go())
    assert not tasks  # no poll
    assert cache.get((3, 1)) == 77  # the app's read reply fills the cache


def test_recorder_masks_and_caps(tmp_path, monkeypatch):
    monkeypatch.setattr(relay, "FILE_CAP", 400)
    rec = relay.Recorder(tmp_path, did=lambda: DID)
    mac1, mac2 = ":".join(["ee"] * 6), ":".join(["EE"] * 5 + ["01"])  # synthetic, built so no MAC sits in the tree
    body = {"id": 1, "method": "set", "params": {"mac": mac1, "token": "t0k", "note": f"x {DID}", "n": int(DID),
                                                 "path": mac2}}
    for _ in range(6):
        rec.record("to_mower", f"/ctrl/{DID}/", json.dumps(body).encode())
    files = sorted((tmp_path / "relay").glob("*.jsonl"))
    assert len(files) > 1 and all(f.stat().st_size <= 400 for f in files)
    text = "".join(f.read_text() for f in files)
    assert DID not in text and "t0k" not in text and mac1 not in text and mac2 not in text
    assert rec.last()["body"]["params"] == {"mac": "<masked>", "token": "<masked>", "note": "x <DID>", "n": "<DID>",
                                            "path": "<MAC>"}


def test_serial_property_and_odd_ids_are_safe(tmp_path):
    from mower_local import entities, tables
    rec = relay.Recorder(tmp_path, did=lambda: DID)
    serial = "SN-SYNTHETIC-0042"
    rec.record("from_mower", f"/status/{DID}/{UID}/{MODEL}/eu/", json.dumps({"method": "properties_changed", "params": [
        {"siid": tables.SERIAL[0], "piid": tables.SERIAL[1], "value": serial}]}).encode())
    rec.record("to_mower", f"/ctrl/{DID}/", json.dumps({"id": [1], "method": "get_properties", "params": []}).encode())
    assert serial not in "".join(f.read_text() for f in (tmp_path / "relay").glob("*.jsonl"))

    class R:
        recorder = rec
    assert entities._relay_last(R) == {"at": rec.last()["at"], "summary": "get_properties"}  # no body, no reply


def test_a_publish_in_the_same_read_as_the_connect_is_recorded(tls_files, upstream_files, tmp_path):
    async def go():
        async with setup(tls_files, upstream_files) as (b, port, vendor):
            b.recorder = rec = relay.Recorder(tmp_path, did=lambda: b.did)
            r, w, raw = await mower(port, extra=m.build_publish(f"/status/{DID}/{UID}/{MODEL}/eu/", b'{"method":"x"}'))
            await read_until(r, 4)
            for _ in range(50):
                if len(vendor.got) >= len(raw):
                    break
                await asyncio.sleep(0.02)
            return vendor.got == raw, [json.loads(x)["dir"] for f in (tmp_path / "relay").glob("*.jsonl")
                                       for x in f.read_text().splitlines()]
    same, dirs = run(go())
    assert same and dirs == ["from_mower"]


# ---- 0.5.1: audit fixes -------------------------------------------------------------------------------------------

def test_relay_learns_nothing_and_refuses_an_unpinned_mower(tls_files, upstream_files, caplog):
    learned = []

    async def go(broker):
        async with setup(tls_files, upstream_files, broker=broker) as (b, port, vendor):
            r, w, _ = await mower(port)
            data = await read_until(r, 4)
            return data, vendor.connections, b.robot_online
    for broker in (Broker(DID), Broker(None, device_ip="::1", learn_did=learned.append)):
        data, connections, online = run(go(broker))
        assert data == m.build_connack(5) and connections == 0 and not online
    assert learned == [] and "run one session in local mode first" in caplog.text


@pytest.mark.parametrize("code, online", [(0, True), (5, False)])
def test_robot_online_only_after_the_vendor_accepts(tls_files, upstream_files, code, online):
    async def go():
        b = Broker(DID, device_ip="::1")
        states = []
        b.on_robot_state(states.append)
        async with setup(tls_files, upstream_files, broker=b) as (b, port, vendor):
            vendor.connack = code
            r, w, _ = await mower(port)
            await read_until(r, 4)
            await asyncio.sleep(0.05)
            return list(states), b.robot_online  # a copy: the teardown adds False
    states, now = run(go())
    assert (states, now) == (([True], True) if online else ([], False))


def test_a_mower_gone_while_dialling_never_has_its_connect_sent(tls_files, upstream_files, caplog):
    caplog.set_level(logging.INFO)

    async def go():
        gate = asyncio.Event()
        loop = asyncio.get_running_loop()

        def slow(name):  # runs in a thread: wait until the mower has gone
            asyncio.run_coroutine_threadsafe(gate.wait(), loop).result(5)
            return ["127.0.0.1"]
        async with setup(tls_files, upstream_files, resolve=slow) as (b, port, vendor):
            r, w, _ = await mower(port)
            await asyncio.sleep(0.1)
            w.close()
            await asyncio.sleep(0.1)
            gate.set()
            await asyncio.sleep(0.3)
            return vendor.got
    assert b"device_" not in run(go())
    assert "its CONNECT was not sent" in caplog.text


def test_upstream_failures_back_off():
    calls = []

    def resolve(name):
        calls.append(name)
        return []

    async def go():
        up = relay.Upstream(NAME, 1, set(), resolve=resolve)
        for _ in range(3):
            with pytest.raises(relay.Refused):
                await up.open()
        return up._delay
    delay = run(go())
    assert len(calls) == 1 and delay == 2.0  # the 2nd and 3rd sessions were refused without a lookup


def test_insecure_needs_a_fixed_upstream_host(tmp_path):
    from mower_local import config
    f = tmp_path / "o.json"
    f.write_text(json.dumps({"upstream_insecure": True}))
    with pytest.raises(config.ConfigError, match="upstream_insecure"):
        config.load(f)
    f.write_text(json.dumps({"upstream_insecure": True, "upstream_host": "198.51.100.4"}))
    assert config.load(f).upstream_insecure is True


def test_masking_by_key_part_inside_strings_and_all_mac_forms(tmp_path):
    rec = relay.Recorder(tmp_path, did=lambda: DID)
    colon, dash = ":".join(["0a"] * 6), "-".join(["0B"] * 6)  # synthetic, built at run time
    dot, bare = ".".join(["0c0c"] * 3), "0d" * 6
    inner = json.dumps({"deviceSn": "S-1", "wifi": {"SSID": "home", "pinCode": "1234", "lat": 50.1, "lon": 4.3}})
    body = {"id": 7, "method": "action", "params": {
        "did": DID, DID: "keyed by the DID", "n": int(DID), "note": f"a {colon} b {dash} c {dot} d {bare}",
        "url": "https://x.example/f?sig=abc&exp=1", "blob": inner, "userPwd": "pw-x1", "authToken": "tok-x2",
        "in": [{"m": "s", "t": "BAT", "d": {"type": "power", "value": [20, 90, 1]}}]}}
    rec.record("to_mower", f"/ctrl/{DID}/", json.dumps(body).encode())
    text = "".join(f.read_text() for f in (tmp_path / "relay").glob("*.jsonl"))
    for secret in (DID, colon, dash, dot, bare, "S-1", "home", "1234", "50.1", "sig=abc", "pw-x1", "tok-x2"):
        assert secret not in text, secret
    got = rec.last()["body"]["params"]
    assert got["<DID>"] == "keyed by the DID" and got["n"] == "<DID>" and got["url"] == "https://x.example/f?<masked>"
    assert json.loads(got["blob"]) == {"deviceSn": "<masked>", "wifi": {"SSID": "<masked>", "pinCode": "<masked>",
                                                                         "lat": "<masked>", "lon": "<masked>"}}
    assert got["in"] == [{"m": "s", "t": "BAT", "d": {"type": "power", "value": [20, 90, 1]}}]  # the format survives


def test_clear_recordings_from_the_page(tmp_path):
    rec = relay.Recorder(tmp_path, did=lambda: DID)
    rec.record("to_mower", f"/ctrl/{DID}/", b'{"id":1,"method":"get_properties","params":[]}')
    page = relay.RelayPage(rec)
    assert page.routes[("POST", "/relay/clear")][1] == "ingress" and page.routes[("GET", "/relay")][1] == "ingress"
    status, body, _ = run(page.routes[("POST", "/relay/clear")][0](None, None, {}))
    assert status == 200 and body["deleted_files"] == 1
    assert list((tmp_path / "relay").glob("*.jsonl")) == [] and rec.last() is None
    rec.record("to_mower", f"/ctrl/{DID}/", b'{"id":2,"method":"x"}')  # writing goes on after a clear
    assert len(list((tmp_path / "relay").glob("*.jsonl"))) == 1


def test_recordings_are_not_backed_up():
    assert '  - "relay/*"' in (Path(__file__).parent.parent / "addon" / "config.yaml").read_text().split(
        "backup_exclude:", 1)[1].splitlines()[1]


# ---- 0.5.2: firmware updates from the vendor broker never reach the mower -----------------------------------------

OTA = json.dumps({"id": 88, "method": "miIO.ota", "params": {"url": "https://cdn.example/fw/a1.bin", "md5": "00"}})
NORMAL = json.dumps({"id": 89, "method": "get_properties", "params": [{"did": DID, "siid": 3, "piid": 1}]})


async def after_connect(vendor, r, n):
    """The mower side: read until n bytes after the CONNACK."""
    return await read_until(r, len(m.build_connack(0)) + n)


@pytest.mark.parametrize("qos", [0, 1, 2])
def test_ota_is_dropped_and_acknowledged_with_ids_kept(tls_files, upstream_files, tmp_path, qos, caplog):
    blocked = []

    async def go():
        async with setup(tls_files, upstream_files) as (b, port, vendor):
            b.recorder = rec = relay.Recorder(tmp_path, did=lambda: b.did)
            b.on_ota_blocked = blocked.append
            ota = m.build_publish(f"/ctrl/{DID}/", OTA.encode(), qos, 11 if qos else None)
            normal = m.build_publish(f"/ctrl/{DID}/", NORMAL.encode(), 1, 12)
            vendor.to_send = [ota, normal]
            r, w, raw = await mower(port)
            got = await after_connect(vendor, r, len(normal))
            if qos == 2:
                vendor.send(m.build_pubrel(11))
            w.write(m.build_puback(12))
            await w.drain()
            await asyncio.sleep(0.2)
            more = await read_until(r, 1, timeout=0.2, quiet_ok=True)
            return got, more, vendor.got[len(raw):], normal, rec
    got, more, to_vendor, normal, rec = run(go())
    assert got == m.build_connack(0) + normal and more == b""  # the mower saw neither the update nor its PUBREL
    acks = {0: b"", 1: m.build_puback(11), 2: m.build_pubrec(11) + m.build_pubcomp(11)}[qos]
    assert to_vendor == acks + m.build_puback(12)  # our acks under the vendor's id 11, then the mower's own ack
    assert blocked == ["method miIO.ota"] and "dropped a firmware update" in caplog.text
    entries = [json.loads(x) for f in (tmp_path / "relay").glob("*.jsonl") for x in f.read_text().splitlines()]
    dropped = [e for e in entries if e.get("dropped") == "ota"]
    assert len(dropped) == 1 and dropped[0]["dir"] == "to_mower" and dropped[0]["rule"] == "method miIO.ota"
    assert dropped[0]["topic"] == "/ctrl/<DID>/" and rec.recent[0]["summary"] == "DROPPED (ota)"


def test_block_off_lets_the_update_through(tls_files, upstream_files):
    async def go():
        async with setup(tls_files, upstream_files) as (b, port, vendor):
            b.relay_block_ota = False
            ota = m.build_publish(f"/ctrl/{DID}/", OTA.encode(), 1, 11)
            vendor.to_send = [ota]
            r, w, _ = await mower(port)
            return await after_connect(vendor, r, len(ota)), ota
    got, ota = run(go())
    assert got == m.build_connack(0) + ota


@pytest.mark.parametrize("payload", [
    {"method": "miIO.ota"}, {"method": "ota_start"}, {"method": "_otc.info"}, {"method": "Firmware_Upgrade"},
    {"id": 1, "data": {"method": "set_upgrade", "params": {}}},  # a method at any depth
    {"method": "action", "params": {"siid": 2, "aiid": 50, "in": [{"m": "a", "p": 0, "o": 8}]}},  # task opcode 8
    {"method": "action", "params": {"in": [{"m": "s", "t": "X", "d": {"u": "http://h/pkg/a1.tar.gz?x=1"}}]}},
    {"method": "set", "params": ["see https://h.example/OTA/latest"]},
    {"method": "set", "params": {"src": "https://h.example/dl/Firmware-4.3.7"}},
    {"method": "set", "params": {"src": "https://h.example/a/b.img"}},
    {"method": "set", "params": {"src": "https://h.example/a/b.pkg#frag"}},
    {"method": "set", "params": {"src": "https://h.example/a/b.ZIP"}},
])
def test_each_ota_rule(payload):
    assert relay.ota_reason(json.dumps(payload).encode())


@pytest.mark.parametrize("raw, dropped", [(b'not json "ota_url": x', True), (b'{"ota" broken', True),
                                          (b"\x00\x01 binary", False), (b"plain text", False)])
def test_raw_payload_rule(raw, dropped):
    assert bool(relay.ota_reason(raw)) is dropped


@pytest.mark.parametrize("payload", [
    json.loads(APP), json.loads(NORMAL), {"method": "properties_changed", "params": [{"siid": 2, "piid": 1, "value": 13}]},
    {"method": "set", "params": {"src": "https://h.example/map/m.json"}}, {"id": 5, "result": {"o": 9}},
])
def test_ordinary_traffic_is_not_ota(payload):
    assert relay.ota_reason(json.dumps(payload).encode()) is None


def test_the_option_defaults_on(tmp_path):
    from mower_local import config
    f = tmp_path / "o.json"
    f.write_text("{}")
    assert config.load(f).relay_block_ota is True and Broker(DID).relay_block_ota is True


def test_voice_pack_task_passes_the_ota_guard():
    import json
    from mower_local import relay
    def frame(d, o=16):
        return json.dumps({"method": "action", "params": {"siid": 2, "aiid": 50,
                           "in": [{"m": "a", "p": 0, "o": o, "d": d}]}}).encode()
    ok = {"url": "https://static.tsingting.tech/p2255/audio_ogg/FR.tar.gz", "type": 0}
    assert relay.ota_reason(frame(ok)) is None
    assert relay.ota_reason(frame(ok, o=8)) is not None
    for bad in ({**ok, "url": "https://static.tsingting.tech/p2255/firmware/FR.tar.gz"},
                {**ok, "url": "https://evil.example/p2255/audio_ogg/FR.tar.gz"},
                {**ok, "url": "http://static.tsingting.tech/p2255/audio_ogg/FR.tar.gz"},
                {**ok, "url": ok["url"] + "?x=/ota.bin"},
                {**ok, "md5": "x"}):
        assert relay.ota_reason(frame(bad)) is not None, bad
