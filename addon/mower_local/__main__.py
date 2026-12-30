"""Add-on entry point: python -m mower_local [options.json] [data dir].

Setup mode: with no TLS pair (option or /data/setup.json) only the web port, the pre-flight checks and (dns: on) the
DNS responder run; nothing mower-facing listens.

Listeners, host network (`host` given, as in tests, binds every listener there instead):
    mower MQTT broker_port (19973) all addresses | web 8098 loopback + the Supervisor network address
    voice packs voice_port (19977) plain HTTP, all addresses, LAN peers only (voice.py; outside setup mode)
    DNS 53/udp bind_host or advertise_host (dns: on)

Setup routes (peer class "ingress"), besides onboard.Onboard's:
    GET  /api/setup/preflight   {"ok": true, "checks": [...], "dns_names": [...]}, run again at most every 10 s
    POST /api/setup/restart     {} -> the Supervisor restarts this add-on a moment after the answer
Peer class "ha":
    GET  /api/garden            the current map as garden JSON (404 until a map was read)
"""
import asyncio
import dataclasses
import ipaddress
import json
import logging
import math
import signal
import socket
import sys
import urllib.parse
from types import SimpleNamespace

from . import config, dnsd, entities, httpd, onboard, preflight, relay, supervisor, tables, uploads, voice, web
from . import mqtt_codec as m
from .ble_link import BleLink
from .broker import Broker, tls_context
from .commands import Commands
from .discovery import BASE, Discovery
from .robot import Robot
from .store import Store
from .ui import setup as setup_page

log = logging.getLogger(__name__)

SUPERVISOR_TIMEOUT = 10.0
RESTART_DELAY = 0.5
PREFLIGHT_PERIOD = 10.0


def dns_names(cfg):
    # not measured on a mower: the broker name Dreame's vacuums use (config.VENDORS)
    return [f"{cfg.robot_shard}.mt.{cfg.region}.{cfg.api_domain}"]


def resolve_local(names):
    """Addresses of this host that the names resolve to (the mower's broker name, pointed here by your DNS)."""
    found = set()
    for name in names:
        try:
            found |= {a[4][0] for a in socket.getaddrinfo(name, None, socket.AF_INET)}
        except OSError:
            continue
    return sorted(a for a in found if preflight.is_local(a))


def broker_hosts(cfg, pinned_local=None, resolved=()):
    """Where the broker listens: bind_host when set; else advertise_host, the address the pinned mower reached
    and the local addresses its broker name resolves to. None (every address) only when none of those is known."""
    if cfg.bind_host:
        return [cfg.bind_host]
    hosts = sorted({h for h in (cfg.advertise_host, pinned_local, *resolved) if h})
    return hosts or None


def binds(cfg, host, pinned_local=None, resolved=()):
    if host is not None:
        return dict.fromkeys(("broker", "web", "dns"), host)
    local = cfg.bind_host or cfg.advertise_host or None
    gateway = [web.SUPERVISOR_GATEWAY] if supervisor.token() and preflight.is_local(web.SUPERVISOR_GATEWAY) else []
    return {"broker": broker_hosts(cfg, pinned_local, resolved), "web": ["127.0.0.1", *gateway], "dns": local}


def port_list(cfg, setup_mode):
    out = [(cfg.web_port, "tcp", "127.0.0.1")]
    if not setup_mode:
        out += [(cfg.broker_port, "tcp", ""), (cfg.voice_port, "tcp", "")]
    if cfg.dns == "on":
        out.append((53, "udp", cfg.bind_host or cfg.advertise_host))
    return out


async def supervisor_call(method, path):
    """(status, data) of a Supervisor request, or (None, None). Never logs the token or the body."""
    token = supervisor.token()
    if token is None:
        return None, None
    try:
        status, body = await asyncio.wait_for(supervisor.fetch(
            method, supervisor.SUPERVISOR + path, b"", {"Authorization": f"Bearer {token}"}), SUPERVISOR_TIMEOUT)
        data = json.loads(body).get("data") if status == 200 and body else None
    except (*supervisor.ERRORS, TimeoutError, AttributeError) as e:
        log.warning("Supervisor %s failed: %s", path, type(e).__name__)
        return None, None
    return status, data if isinstance(data, dict) else None


def _resolves(host):
    try:
        socket.getaddrinfo(host, None)
        return True
    except (OSError, UnicodeError):
        return False


def mqtt_from_supervisor(cfg, svc, resolves=_resolves):
    """Empty mqtt_host: HA's broker from the Supervisor's mqtt service, else cfg unchanged. A name this
    host-network container cannot resolve becomes 127.0.0.1 (the broker add-on publishes its port on the host)."""
    if cfg.mqtt_host or not isinstance(svc, dict) or not isinstance(svc.get("host"), str) or not svc["host"]:
        return cfg
    if svc.get("ssl") is True:
        log.warning("Home Assistant's broker needs TLS: set mqtt_host to a plain MQTT listener")
        return cfg
    port = svc.get("port") if type(svc.get("port")) is int else cfg.mqtt_port
    host = svc["host"] if resolves(svc["host"]) else "127.0.0.1"
    user, password = svc.get("username"), svc.get("password")
    log.info("mqtt_host not set: using Home Assistant's broker %s:%d from the Supervisor", host, port)
    return dataclasses.replace(cfg, mqtt_host=host, mqtt_port=port, mqtt_username=user if isinstance(user, str) else "",
                               mqtt_password=password if isinstance(password, str) else "")


def primary_ipv4(info):
    for iface in (info or {}).get("interfaces") or []:
        if isinstance(iface, dict) and iface.get("primary"):
            for addr in ((iface.get("ipv4") or {}).get("address") or []):
                try:
                    return str(ipaddress.IPv4Interface(str(addr)).ip)
                except ValueError:
                    continue
    return None


class BrokerStats:
    """preflight.BrokerStats over the broker's per-peer counters, filtered to device_ip when it is set."""

    def __init__(self, app):
        self.app = app

    def _rows(self):
        counters, ip = self.app.broker.peer_counters(), self.app.broker.device_ip
        return [v for k, v in counters.items() if not ip or k == ip]

    @property
    def tcp_accepted(self):
        return sum(r["tcp_accepted"] for r in self._rows())

    @property
    def tls_failed(self):
        return sum(r["tls_failed"] for r in self._rows())

    @property
    def robot_connected(self):
        return self.app.broker.robot_online


def mqtt_probe(cfg):
    if not cfg.mqtt_host:
        return None

    async def probe():
        r, w = await asyncio.wait_for(asyncio.open_connection(cfg.mqtt_host, cfg.mqtt_port), 5.0)
        try:
            w.write(m.build_connect(f"{BASE}_preflight", cfg.mqtt_username or None, cfg.mqtt_password or None, 10))
            buf, packets = b"", []
            while not packets:
                data = await asyncio.wait_for(r.read(4096), 5.0)
                if not data:
                    raise ConnectionResetError("closed before CONNACK")
                packets, buf = m.parse(buf + data)
            code = packets[0].return_code if isinstance(packets[0], m.Connack) else 255
            if code == 0:
                w.write(m.build_publish(f"{BASE}/preflight", b"ok") + m.build_disconnect())
                await w.drain()
            return code
        finally:
            w.close()
    return probe


class GardenRoute:
    """GET /api/garden: the current map as garden JSON (mapdata.py), for the dashboard card and tools/garden_card.py."""

    def __init__(self, robot, store=None):
        self.robot, self.store = robot, store
        self.routes = {("GET", "/api/garden"): (self._garden, "ha"), ("GET", "/api/runs"): (self._runs, "ha"),
                       ("GET", "/api/uploads"): (self._uploads, "ha")}

    async def _uploads(self, ctx, req, body):
        """GET /api/uploads: the files the mower uploaded; ?name=<name from the list>: one file's bytes."""
        q = dict(p.split("=", 1) for p in req.query.split("&") if "=" in p) if req.query else {}
        if "name" not in q:
            return 200, {"uploads": uploads.listing(self.store.root)}, {}
        try:
            path = uploads.resolve(self.store.root, urllib.parse.unquote(q["name"]))
            data = path.read_bytes() if path.stat().st_size <= uploads.MAX_UPLOAD else None
        except (ValueError, OSError):
            data = None
        return (200, data, {"Content-Type": "application/octet-stream"}) if data is not None \
            else (404, {"ok": False, "error": "no such upload"}, {})

    async def _runs(self, ctx, req, body):
        """GET /api/runs: the kept runs (entry and point count), newest first; ?at=<unix s>: one run in full."""
        q = dict(p.split("=", 1) for p in req.query.split("&") if "=" in p) if req.query else {}
        if "at" in q:
            run = self.store.run(int(q["at"])) if q["at"].isdigit() else None
            return (200, run, {}) if run else (404, {"ok": False, "error": "no such run"}, {})
        out = []
        for at in self.store.runs():
            run = self.store.run(at) or {}
            out.append({**(run.get("entry") or {}), "at": at, "trail_points": len(run.get("trail") or []),
                        "battery_samples": len(run.get("battery") or [])})
        return 200, {"runs": out}, {}

    async def _garden(self, ctx, req, body):
        r = self.robot
        if r.garden is None:
            return 404, {"ok": False, "error": "no map read yet"}, {}
        return 200, {**r.garden, **entities.card_extras(r)}, {}


class SetupRoutes:
    def __init__(self, app):
        self.app, self.results, self.at = app, [], -math.inf
        self._lock = asyncio.Lock()
        self._tasks = set()
        self.routes = {("GET", "/api/setup/preflight"): (self._preflight, "ingress"),
                       ("POST", "/api/setup/restart"): (self._restart, "ingress")}

    async def _preflight(self, ctx, req, body):
        app = self.app
        async with self._lock:
            loop = asyncio.get_running_loop()
            if loop.time() - self.at >= PREFLIGHT_PERIOD:
                pctx = preflight.Context(
                    advertise_host=app.cfg.advertise_host, bind_host=app.cfg.bind_host,
                    ports=[p for p in app.ports if (p[0], p[1]) not in app.held], dns_names=dns_names(app.cfg),
                    cert_file=app.cfg.tls_cert_file, key_file=app.cfg.tls_key_file,
                    broker_stats=None if app.setup_mode else BrokerStats(app), mqtt_probe=mqtt_probe(app.cfg),
                    broker_port=app.cfg.broker_port, vendor_port=app.cfg.vendor_port, entity_id_check=False)
                results = await preflight.run_all(pctx)
                held = [r for r in app.port_results if (r.detail.get("port"), r.detail.get("proto")) in app.held]
                self.results = [r.as_dict() for r in held + [r for r in results if r.id != "entity_ids"]]
                self.at = loop.time()
        seen = app.dns.seen() if app.dns is not None else None  # None: the built-in DNS is off
        return 200, {"ok": True, "checks": self.results, "dns_names": dns_names(app.cfg), "dns_seen": seen}, {}

    async def _restart(self, ctx, req, body):
        if body:
            return 400, {"ok": False, "error": "send {}"}, {}
        if supervisor.token() is None:
            return 503, {"ok": False, "error": "no Supervisor token: restart the add-on from its page"}, {}

        async def later():
            await asyncio.sleep(RESTART_DELAY)
            status, _ = await supervisor_call("POST", "/addons/self/restart")
            log.info("restart asked of the Supervisor: %s", status)
        task = asyncio.get_running_loop().create_task(later())
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return 200, {"ok": True, "restarting": True}, {}


async def start(cfg, root, host=None):
    """Build and start every listener. Returns a namespace of the parts. host: bind everything there (tests)."""
    store = Store(root)
    options = cfg
    cfg = onboard.apply(options, store)
    if host is None and supervisor.token() is None:
        web.without_supervisor()
        log.warning("no Supervisor token: the setup page is unreachable; /api/state answers loopback only")
    if cfg.relay:  # the vendor broker talks to the mower; the add-on only listens
        cfg = dataclasses.replace(cfg, commands=False, settings_write=False, map_edit=False, schedule_edit=False,
                                  **{f: False for f in tables.FAMILIES + tables.BLE_OPTIONS})
        log.warning("relay mode: the mower's session goes to the vendor broker and is recorded; commands, writes "
                    "and reads from the add-on are off")
    for name in tables.OPTIONS + tables.BLE_OPTIONS:
        log.info("option %s is %s", name, "ON" if getattr(cfg, name) else "off")
    setup_mode = not (cfg.tls_cert_file and cfg.tls_key_file)
    tls = None if setup_mode else tls_context(cfg.tls_cert_file, cfg.tls_key_file)  # raises before anything listens
    if not cfg.advertise_host and host is None:
        _, info = await supervisor_call("GET", "/network/info")
        found = primary_ipv4(info) or preflight.discover_advertise_host() or ""
        cfg = dataclasses.replace(cfg, advertise_host=found)
        log.info("advertise_host not set: using %s (confirm it on the setup page)", found or "none")
    if not cfg.mqtt_host and host is None:
        _, svc = await supervisor_call("GET", "/services/mqtt")
        cfg = await asyncio.to_thread(mqtt_from_supervisor, cfg, svc)
    if cfg.device_ip == "any":  # re-pin: forget the stored address, the next mower session pins a new one
        store.forget_robot_address()
        log.info("device_ip is any: the mower's address will be pinned again from its next session")
    pinned_peer, pinned_local = store.robot_address()
    resolved = await asyncio.to_thread(resolve_local, dns_names(cfg)) if host is None and not cfg.bind_host else []
    where = binds(cfg, host, pinned_local, resolved)
    log.info("broker listens on %s", "every address" if where["broker"] is None else
             f"{len(where['broker'])} address(es)")
    app = SimpleNamespace(cfg=cfg, store=store, setup_mode=setup_mode, dns=None, discovery=None, held=set(), voice=None,
                          tasks=set())
    app.ports = port_list(cfg, setup_mode)
    app.port_results = await preflight.check_ports(app.ports)  # before our own listeners hold them

    did = cfg.device_id or store.did()
    device_ip = cfg.device_ip if cfg.device_ip not in ("", "any") else (pinned_peer or "")
    app.broker = broker = Broker(did, device_ip, learn_did=None if cfg.device_id else store.set_did,
                                 integration_api=False,  # mower clients only: nothing else may connect
                                 learn_ip=None if device_ip else store.set_robot_address)
    app.robot = robot = Robot(broker, commands=cfg.commands, settings_write=cfg.settings_write,
                              map_edit=cfg.map_edit, schedule_edit=cfg.schedule_edit, relay=cfg.relay,
                              model=cfg.device_model, **{f: getattr(cfg, f) for f in tables.FAMILIES})
    robot.recorder = recorder = relay.Recorder(store.root, did=lambda: broker.did)
    recorder.on_reply = robot.relay_reply
    robot.restore_counts(store.counts())
    robot.on_counts = store.keep_counts
    if cfg.ble is True and not cfg.relay:
        if not cfg.ble_token or len(cfg.ble_token) < 12:
            log.warning("ble is on but ble_token is empty or shorter than 12 characters: no Bluetooth link")
        else:
            robot.ble = BleLink(cfg.ble_token, lambda: broker.did,
                                {o for o in tables.OPTIONS + tables.BLE_OPTIONS if getattr(cfg, o) is True})
            await robot.ble.start(cfg.ble_port)
            log.info("Bluetooth link: waiting for the companion integration on 127.0.0.1:%d", cfg.ble_port)
    if cfg.relay:
        own = {"127.0.0.1", "::1", cfg.advertise_host, pinned_local or "", *resolved, *(where["broker"] or ())} - {""}
        broker.relay = relay.Upstream(dns_names(cfg)[0], cfg.broker_port, own, cfg.upstream_host,
                                      cfg.upstream_fingerprint, cfg.upstream_insecure)
        broker.recorder = recorder
        broker.relay_block_ota = cfg.relay_block_ota is not False
        broker.on_ota_blocked = lambda rule: robot.notices.append(
            {"event_type": "alert", "alert": "ota_blocked", "rule": rule})
        if not broker.relay_block_ota:
            log.warning("relay_block_ota is off: a firmware update from the vendor cloud would reach the mower")
    robot.firmware, robot.remember_firmware = store.last_firmware(), store.remember_firmware
    robot.hb_firmware, robot.remember_hb_firmware = store.heartbeat_firmware(), store.remember_heartbeat_firmware
    robot.worklog.extend(store.worklog()[-robot.worklog.maxlen:])
    robot.on_mission, robot.on_map, robot.on_run = store.add_mission, store.keep_map, store.keep_run
    robot.on_schedule_backup = store.keep_schedule
    app.setup_routes = SetupRoutes(app)
    ctx = SimpleNamespace(providers=[onboard.Onboard(store, options, online=lambda: broker.robot_online),
                                     app.setup_routes, setup_page.SetupPage(), GardenRoute(robot, store),
                                     relay.RelayPage(recorder)])

    if not setup_mode:
        await broker.start(where["broker"], cfg.broker_port, tls)
        app.held.add((cfg.broker_port, "tcp"))
        # the address the mower's session reached (another VLAN than advertise_host, maybe), else advertise_host
        reached = lambda: store.robot_address()[1] or cfg.advertise_host  # noqa: E731
        packs = voice.VoicePacks(voice.SHARE if host is None else root, reached, cfg.voice_port)
        def stored(path):
            m = uploads.wifi_map(path)
            if m is not None:
                robot.wifi_map = m
                log.info("Wi-Fi coverage map received: %d x %d cells", m["cols"], m["rows"])
            else:  # names are <did>_<hhmmss>.<suffix>
                st = path.stat()
                robot.note_upload(path.name.partition(".")[2], st.st_size, int(st.st_mtime))
        robot.wifi_map = uploads.latest_wifi(store.root)
        ups = uploads.Uploads(store.root, lambda: cfg.device_ip if cfg.device_ip not in ("", "any")
                              else store.robot_address()[0], stored)

        async def files(req):  # voice packs out, the mower's uploads in
            return await (packs.handle(req) if req.method in ("GET", "HEAD") and voice.PATH.fullmatch(req.path)
                          else ups.handle(req))
        try:  # every address: LAN peers only; a busy port costs voice packs and uploads, not the add-on
            app.voice = await httpd.serve(host, cfg.voice_port, files)
            robot.voice_source = packs.url
            robot.upload_base = lambda: f"http://{reached()}:{cfg.voice_port}"
            app.held.add((cfg.voice_port, "tcp"))
        except OSError as e:
            log.error("voice pack server not started on port %d (%s): the mower gets the vendor's address",
                      cfg.voice_port, type(e).__name__)
    if cfg.dns == "on":
        try:
            app.dns = await dnsd.start([] if setup_mode else dns_names(cfg), cfg.advertise_host, where["dns"])
            app.held.add((53, "udp"))
        except (OSError, ValueError) as e:
            log.error("built-in DNS not started: %s", type(e).__name__)

    def state():
        return {**robot.state(), "setup_mode": setup_mode, "map_copies": store.map_copies(),
                "dns": None if app.dns is None else {"seen": app.dns.seen()}}
    app.web = await web.serve(where["web"], cfg.web_port, state, ctx=ctx)
    app.held.add((cfg.web_port, "tcp"))
    if cfg.mqtt_host and not setup_mode:
        app.discovery = Discovery(cfg, broker, robot, on_command=Commands(robot).handle)
        app.discovery.start()
    elif not cfg.mqtt_host:
        log.warning("no MQTT broker for Home Assistant: no entities are published")
    return app


async def stop(app):
    if app.discovery is not None:
        await app.discovery.stop()
    await httpd.stop(app.web)
    if app.voice is not None:
        await httpd.stop(app.voice)
    if app.dns is not None:
        app.dns.stop()
    await app.broker.stop()


async def main(options="/data/options.json", root="/data"):
    cfg = config.load(options)
    logging.basicConfig(level=cfg.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = await start(cfg, root)
    done = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, done.set)
    await done.wait()
    await stop(app)


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:3]))
