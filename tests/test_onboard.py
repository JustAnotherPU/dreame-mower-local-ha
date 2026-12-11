"""Setup routes and page: ingress only, settings, certificate, the learned DID; nothing secret in any answer."""
import asyncio
import json
import stat
from pathlib import Path

import pytest
from conftest import http_request

from mower_local import httpd, onboard, web
from mower_local.config import Config
from mower_local.store import Store
from mower_local.ui import setup as page

DID = "-123456789"


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 10))


async def _serve(store, options, ssl_root="/ssl"):
    ctx = type("Ctx", (), {})()
    ctx.providers = [onboard.Onboard(store, options, ssl_root=ssl_root), page.SetupPage()]
    server = await web.serve("127.0.0.1", 0, lambda: {"online": False}, ctx=ctx)
    return server, server.sockets[0].getsockname()[1]


async def call(store, method, path, body=None, options=Config(), ssl_root="/ssl"):
    server, port = await _serve(store, options, ssl_root)
    try:
        raw = json.dumps(body).encode() if body is not None else b""
        status, headers, data = await http_request(port, method, path, raw,
                                                   {"Content-Type": "application/json"}, tls=False)
    finally:
        await httpd.stop(server)
    return status, headers, data


@pytest.fixture
def ingress(monkeypatch):
    web.INGRESS_PEERS.add("127.0.0.1")


def test_setup_routes_refuse_non_ingress(tmp_path):
    status, _, _ = run(call(Store(tmp_path), "GET", "/api/setup/status"))
    assert status == 403  # loopback is `ha`, not `ingress`
    status, _, _ = run(call(Store(tmp_path), "GET", "/"))
    assert status == 403


def test_state_is_ha_and_get_only(tmp_path):
    status, _, data = run(call(Store(tmp_path), "GET", "/api/state"))
    assert status == 200 and json.loads(data) == {"online": False}
    assert run(call(Store(tmp_path), "POST", "/api/state", {}))[0] == 405


def test_page_is_served_with_csp(tmp_path, ingress):
    status, headers, data = run(call(Store(tmp_path), "GET", "/api/hassio_ingress/abc/"))
    assert status == 200 and b"Dreame Mower Local setup" in data
    assert "default-src 'self'" in headers["content-security-policy"]
    html = data.decode()
    js = (Path(page.__file__).parent / "setup.js").read_text()
    for ident in ("btn-preflight", "btn-watch", "btn-settings", "btn-cert-upload", "btn-cert-paths",
                  "btn-restart-top", "btn-did-forget", "in-advertise", "in-device-ip", "in-dns", "recipes",
                  "dns-seen"):
        assert f'id="{ident}"' in html and f'"{ident}"' in js


def test_status_and_settings(tmp_path, ingress):
    store = Store(tmp_path)
    status, _, data = run(call(store, "POST", "/api/setup/settings", {"advertise_host": "192.0.2.10", "dns": "on"}))
    assert status == 200 and json.loads(data)["restart"] is True
    assert stat.S_IMODE((tmp_path / "setup.json").stat().st_mode) == 0o600
    store.set_did(DID)
    status, _, data = run(call(store, "GET", "/api/setup/status", options=Config(device_ip="192.0.2.20")))
    body = json.loads(data)
    assert status == 200 and body["settings"]["advertise_host"] == "192.0.2.10"
    assert body["settings"]["source"] == {"advertise_host": "setup", "device_ip": "option", "dns": "setup"}
    assert body["did"] == {"source": "learned"} and DID not in data.decode()
    assert run(call(store, "POST", "/api/setup/settings", {"advertise_host": "nope"}))[0] == 400
    assert run(call(store, "POST", "/api/setup/settings", {"camera_pin": "1234"}))[0] == 400
    applied = onboard.apply(Config(), store)
    assert (applied.advertise_host, applied.dns) == ("192.0.2.10", "on")


def test_forget_did(tmp_path, ingress):
    store = Store(tmp_path)
    store.set_did(DID)
    assert run(call(store, "POST", "/api/setup/did/forget", {}, options=Config(device_id=DID)))[0] == 409
    assert store.did() == DID
    assert run(call(store, "POST", "/api/setup/did/forget", {}))[0] == 200
    assert store.did() is None


def test_certificate_upload_and_paths(tmp_path, ingress, tls_files):
    store = Store(tmp_path / "data")
    cert, key = (Path(p).read_text() for p in tls_files)
    status, _, data = run(call(store, "POST", "/api/setup/certificate", {"cert_pem": cert, "key_pem": key}))
    assert status == 200, data
    assert "PRIVATE" not in data.decode() and "CERTIFICATE" not in data.decode()
    assert stat.S_IMODE((tmp_path / "data" / "tls").stat().st_mode) == 0o700
    applied = onboard.apply(Config(), store)
    assert applied.tls_cert_file.endswith("tls/cert.pem") and applied.tls_key_file.endswith("tls/key.pem")
    status, _, data = run(call(store, "POST", "/api/setup/certificate", {"cert_pem": key, "key_pem": cert}))
    assert status == 400
    ssl_root = Path(tls_files[0]).parent
    status, _, _ = run(call(store, "POST", "/api/setup/certificate",
                            {"cert_path": tls_files[0], "key_path": tls_files[1]}, ssl_root=str(ssl_root)))
    assert status == 200
    status, _, _ = run(call(store, "POST", "/api/setup/certificate",
                            {"cert_path": "/etc/hosts", "key_path": tls_files[1]}, ssl_root=str(ssl_root)))
    assert status == 400


def test_unreadable_setup_json_is_never_overwritten(tmp_path, ingress):
    (tmp_path / "setup.json").write_text("{not json")
    store = Store(tmp_path)
    assert run(call(store, "POST", "/api/setup/settings", {"dns": "on"}))[0] == 409
    assert (tmp_path / "setup.json").read_text() == "{not json"
