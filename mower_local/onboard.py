"""Setup state and flows: setup.json, the certificate, the learned DID. Trimmed from mova-local's onboard.py (see
THIRD_PARTY_NOTICES.md): the video licence and camera PIN flows are gone. Standard library only.

Files (written by Store.write_atomic, so 0600; their folders 0700):
    /data/setup.json          values the setup page manages: advertise_host, device_ip, dns, tls_cert_file,
                              tls_key_file (Config field names)
    /data/tls/cert.pem, key.pem   an uploaded certificate pair, never shown again
    /data/device_id           the DID learned from the mower's first CONNECT (broker.py)
An unreadable setup.json is never written over (answers 409).

The option rule: a non-empty add-on option wins over setup.json. The TLS pair is taken as a whole from one side.
`apply(cfg, store)` returns the Config to run with.

Routes (peer class "ingress"). Bodies are JSON objects; unknown keys answer 400. Every answer is {"ok": bool, ...}.
No answer carries a PEM or the DID.
    GET  /api/setup/status        settings and their source, certificate set/source, DID source, mower online
    POST /api/setup/settings      {advertise_host?, device_ip?: IPv4 or "", dns?: "off"|"on"}
    POST /api/setup/certificate   {cert_pem, key_pem} (stored under /data/tls) or {cert_path, key_path} (under /ssl)
    POST /api/setup/did/forget    {} removes the learned DID, so the next mower to connect is learned (restart)
"""
import dataclasses
import ipaddress
import json
import logging
import os
from pathlib import Path

from . import preflight
from .config import Config

log = logging.getLogger(__name__)

SETUP_FILE = "setup.json"
TLS_DIR = "tls"
CERT, KEY = "tls/cert.pem", "tls/key.pem"
PEM_MAX = 64 * 1024
DATED = ("expired", "not_yet_valid")  # expiry is shown, not refused: the mower is the real test
GROUPS = (("advertise_host",), ("device_ip",), ("dns",), ("tls_cert_file", "tls_key_file"))


class Unreadable(Exception):
    """setup.json exists but does not parse as an object."""


def _ok(**kw):
    return 200, {"ok": True, **kw}, {}


def _no(status, error, **kw):
    return status, {"ok": False, "error": error, **kw}, {}


def _defaults():
    return {f.name: f.default for f in dataclasses.fields(Config)}


def _valid(name, value):
    return value in ("off", "on") if name == "dns" else isinstance(value, str)


def effective(cfg, setup):
    """{name: value} that setup.json fills in: per group, only when every option of it is unset."""
    defaults, out = _defaults(), {}
    for group in GROUPS:
        if any(getattr(cfg, k) != defaults[k] for k in group):
            continue  # the option wins, as a whole
        values = {k: setup.get(k) for k in group}
        if all(_valid(k, v) for k, v in values.items()):
            out.update(values)
    return out


def apply(cfg, store):
    setup = store.read_json(SETUP_FILE)
    return dataclasses.replace(cfg, **effective(cfg, setup if isinstance(setup, dict) else {}))


def _ipv4(value):
    try:
        return value == "" or (isinstance(value, str) and str(ipaddress.IPv4Address(value)) == value)
    except ValueError:
        return False


SETTINGS = {"advertise_host": _ipv4, "device_ip": _ipv4, "dns": lambda v: v in ("off", "on")}


class Onboard:
    def __init__(self, store, options, ssl_root="/ssl", online=lambda: False):
        """options: the raw add-on Config (config.load()), not apply()'s result."""
        self.store, self.cfg, self._ssl_root, self._online = store, options, ssl_root, online
        r = "/api/setup/"
        self.routes = {("GET", r + "status"): (self._status, "ingress"),
                       ("POST", r + "settings"): (self._settings, "ingress"),
                       ("POST", r + "certificate"): (self._certificate, "ingress"),
                       ("POST", r + "did/forget"): (self._forget_did, "ingress")}

    def _setup(self):
        data = self.store.read_json(SETUP_FILE)
        if data is None and not (self.store.root / SETUP_FILE).exists():
            return {}
        if not isinstance(data, dict):
            raise Unreadable
        return data

    def _write_setup(self, updates):
        self.store.write_atomic(SETUP_FILE, json.dumps({**self._setup(), **updates}).encode())

    async def _status(self, ctx, req, body):
        try:
            setup = self._setup()
        except Unreadable:
            return _no(409, "setup.json cannot be read; fix or remove it")
        eff = dataclasses.replace(self.cfg, **effective(self.cfg, setup))
        defaults = _defaults()

        def source(group):
            return "option" if any(getattr(self.cfg, k) != defaults[k] for k in group) else \
                "setup" if all(setup.get(k) for k in group) else "unset"
        did = "option" if self.cfg.device_id else "learned" if self.store.did() else "none"
        return _ok(settings={"advertise_host": eff.advertise_host, "device_ip": eff.device_ip, "dns": eff.dns,
                             "source": {g[0]: source(g) for g in GROUPS[:3]}},
                   certificate={"set": bool(eff.tls_cert_file and eff.tls_key_file), "source": source(GROUPS[3])},
                   did={"source": did}, mower={"online": bool(self._online())},
                   read_only=True)

    async def _settings(self, ctx, req, body):
        if not body or set(body) - set(SETTINGS):
            return _no(400, f"give one or more of {', '.join(SETTINGS)}, nothing else")
        bad = sorted(k for k, v in body.items() if not SETTINGS[k](v))
        if bad:
            return _no(400, f"invalid value for {', '.join(bad)}")  # never echo the value
        try:
            self._write_setup(body)
        except Unreadable:
            return _no(409, "setup.json cannot be read; fix or remove it")
        log.info("setup settings stored: %s", ", ".join(sorted(body)))
        return _ok(stored=sorted(body), restart=True)

    async def _forget_did(self, ctx, req, body):
        if body:
            return _no(400, "takes no parameters")
        if self.cfg.device_id:
            return _no(409, "the DID is set in the add-on options: change it there")
        self.store.forget_did()
        log.info("learned DID removed; the next mower to connect after a restart is learned")
        return _ok(restart=True)

    async def _certificate(self, ctx, req, body):
        keys = set(body)
        if keys == {"cert_pem", "key_pem"}:
            return await self._cert_upload(body["cert_pem"], body["key_pem"])
        if keys == {"cert_path", "key_path"}:
            return await self._cert_paths(body["cert_path"], body["key_path"])
        return _no(400, "give cert_pem and key_pem, or cert_path and key_path under /ssl")

    async def _cert_upload(self, cert, key):
        if not all(isinstance(v, str) and 0 < len(v) <= PEM_MAX for v in (cert, key)):
            return _no(400, "each PEM must be text of at most 64 KiB", outcome="invalid")
        try:
            setup = self._setup()
        except Unreadable:
            return _no(409, "setup.json cannot be read; fix or remove it")
        d = self.store.root / TLS_DIR
        d.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(d, 0o700)
        tmp = {CERT: CERT + ".new", KEY: KEY + ".new"}
        try:
            self.store.write_atomic(tmp[CERT], cert.encode())
            self.store.write_atomic(tmp[KEY], key.encode())
            result = await preflight.check_certificate(str(self.store.root / tmp[CERT]),
                                                       str(self.store.root / tmp[KEY]))
            if not result.ok and result.outcome not in DATED:
                log.info("certificate upload refused: %s", result.outcome)
                return _no(400, result.message, outcome=result.outcome)
            for final, new in tmp.items():
                os.replace(self.store.root / new, self.store.root / final)
        finally:
            for new in tmp.values():
                (self.store.root / new).unlink(missing_ok=True)
        self.store.write_atomic(SETUP_FILE, json.dumps({**setup, "tls_cert_file": str(self.store.root / CERT),
                                                        "tls_key_file": str(self.store.root / KEY)}).encode())
        log.info("certificate pair stored")
        return _ok(certificate=result.as_dict(), restart=True,
                   overridden_by_option=bool(self.cfg.tls_cert_file or self.cfg.tls_key_file))

    async def _cert_paths(self, cert, key):
        root = Path(os.path.realpath(self._ssl_root))
        paths = []
        for p in (cert, key):
            real = Path(os.path.realpath(p)) if isinstance(p, str) and p else None
            if real is None or real == root or not real.is_relative_to(root):
                return _no(400, "the files must be under /ssl", outcome="invalid")
            paths.append(str(real))
        try:
            setup = self._setup()
        except Unreadable:
            return _no(409, "setup.json cannot be read; fix or remove it")
        result = await preflight.check_certificate(*paths)
        if not result.ok and result.outcome not in DATED:
            log.info("certificate paths refused: %s", result.outcome)
            return _no(400, result.message, outcome=result.outcome)
        self.store.write_atomic(SETUP_FILE, json.dumps({**setup, "tls_cert_file": paths[0],
                                                        "tls_key_file": paths[1]}).encode())
        log.info("certificate paths stored")
        return _ok(certificate=result.as_dict(), restart=True,
                   overridden_by_option=bool(self.cfg.tls_cert_file or self.cfg.tls_key_file))
