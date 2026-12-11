"""Web port: GET /api/state and the setup page's routes. Trimmed from mova-local's web.py (see
THIRD_PARTY_NOTICES.md): no debug command endpoint, no camera, no extras.

Default deny. Every route has one peer class, `ha` or `ingress` (see peer_allowed); a peer in no class gets 403 on
every path, and a peer outside a route's class gets 403 before its body is read. Provider routes are
{(method, path): (handler, class)} on objects in ctx.providers, called as handler(ctx, req, body).
"""
import json
import re

from . import httpd
from .broker import _peer_ip

_INGRESS = re.compile(r"/api/hassio_ingress/[^/]+")
# Class `ingress`: the Supervisor's ingress proxy only. Loopback is never in it: on the host network HA core and
# every other host-network add-on arrive as loopback.
INGRESS_PEERS = {"172.30.32.2"}
SUPERVISOR_GATEWAY = "172.30.32.1"  # HA core on the Supervisor network
# Class `ha`: loopback, HA core and the ingress proxy (accepted risk: host-network add-ons share loopback)
HA_PEERS = {"127.0.0.1", "::1", SUPERVISOR_GATEWAY} | INGRESS_PEERS
PEER_CLASSES = ("ingress", "ha")
BUILT_IN = {"/api/state": "ha"}


def without_supervisor():
    """No Supervisor token: 172.30.32.x is trusted nowhere, since off the Supervisor it can be any container on a
    Docker network. `ha` keeps loopback, `ingress` is empty (the setup page is then unreachable). In place, because
    peer_allowed reads the sets on every call."""
    INGRESS_PEERS.clear()
    HA_PEERS.clear()
    HA_PEERS.update({"127.0.0.1", "::1"})


def _path(target):
    path = target.split("?", 1)[0]
    m = _INGRESS.match(path)
    if m:  # strip the ingress prefix before routing
        path = path[m.end():] or "/"
    return path


def peer_allowed(peer, cls):
    plain = _peer_ip(peer) if peer else None
    if cls == "ingress":
        return plain in INGRESS_PEERS
    return cls == "ha" and plain in HA_PEERS


def _json_type(req):
    return req.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json"


async def _json_body(req):
    if not _json_type(req):
        return None, (415, {"ok": False, "error": "Content-Type must be application/json"}, {})
    try:
        body = json.loads(await req.body())
    except (ValueError, RecursionError):  # UnicodeDecodeError is a ValueError
        return None, (400, {"ok": False, "error": "body is not valid JSON"}, {})
    if not isinstance(body, dict):
        return None, (400, {"ok": False, "error": "body must be a JSON object"}, {})
    return body, None


def provider_routes(ctx):
    """{path: {method: (handler, class)}} from ctx.providers; a bad or clashing route raises ValueError at start."""
    out = {}
    for p in getattr(ctx, "providers", ()):
        for (method, path), (handler, cls) in getattr(p, "routes", {}).items():
            if method not in ("GET", "POST") or cls not in PEER_CLASSES or not isinstance(path, str) \
                    or not path.startswith("/") or "?" in path or path in BUILT_IN or method in out.get(path, {}):
                raise ValueError(f"provider route {method} {path!r} ({cls}) is malformed or already taken")
            out.setdefault(path, {})[method] = (handler, cls)
    return out


def _refused(cls):
    return 403, {"ok": False, "error": f"{cls} peers only"}, {}


async def serve(host, port, state, ctx=None):
    """Start the web listener. state() returns the /api/state snapshot; ctx.providers carry the setup routes."""
    routes = provider_routes(ctx)

    async def handler(req):
        path = _path(req.target)
        if not any(peer_allowed(req.peer, c) for c in PEER_CLASSES):
            return 403, {"ok": False, "error": "not allowed from this address"}, {}  # default deny
        if path in routes:
            methods = routes[path]
            if req.method not in methods:
                return 405, {"error": "method not allowed"}, {"Allow": ", ".join(methods)}
            route_handler, cls = methods[req.method]
            if not peer_allowed(req.peer, cls):
                return _refused(cls)
            body = None
            if req.method == "POST":
                body, error = await _json_body(req)
                if error:
                    return error
            return await route_handler(ctx, req, body)
        if path == "/api/state":
            if not peer_allowed(req.peer, "ha"):
                return _refused("ha")
            if req.method != "GET":
                return 405, {"error": "method not allowed"}, {"Allow": "GET"}
            return 200, state(), {}
        return 404, {"error": "not found"}, {}
    return await httpd.serve(host, port, handler)
