"""The whole add-on with both `commands` and `settings_write` on: a fake mower connects over TLS, and every frame
the add-on sends it is recorded. Nobody sends a command from Home Assistant, so with both options on only the
local.time answer, get_properties on existing pairs and settings reads (2:50 "g" on the READS keys) may appear: the
options open commands to Home Assistant, they never make the add-on act by itself."""
import asyncio
import functools
import json
import logging

from conftest import DID, MODEL, UID, Client

from mower_local import __main__ as main
from mower_local import discovery, tables
from mower_local.config import Config
from mower_local.robot import Robot
from mower_local.store import Store


def allowed(topic, msg):
    if topic == f"/result/{DID}/":
        return set(msg) == {"id", "method", "params"} and msg["method"] == "local.time" and type(msg["params"]) is int
    if topic != f"/ctrl/{DID}/" or set(msg) != {"mid", "did", "id", "method", "from", "params"}:
        return False
    if msg["method"] == "get_properties":
        return all((i["siid"], i["piid"]) in tables.EXISTING and i["did"] == DID for i in msg["params"])
    if msg["method"] == "action":
        p = msg["params"]
        return (p["siid"], p["aiid"]) == (2, 50) and len(p["in"]) == 1 and p["in"][0]["m"] == "g" \
            and p["in"][0]["t"] in tables.READS
    return False


def test_full_session_with_both_options_on(tls_files, tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(main, "Robot", functools.partial(Robot, poll_delay=0.05, poll_interval=0.3))
    cfg = Config(tls_cert_file=tls_files[0], tls_key_file=tls_files[1], advertise_host="127.0.0.1",
                 broker_port=0, web_port=0, commands=True, settings_write=True)
    frames = []

    async def go():
        app = await main.start(cfg, str(tmp_path), host="127.0.0.1")
        port = app.broker._server.sockets[0].getsockname()[1]
        mower = await Client.open(port, f"device_{DID}", username=DID)
        assert mower.connack.return_code == 0
        await mower.subscribe(f"/ctrl/{DID}/", f"/result/{DID}/")
        await mower.publish(f"/query/{DID}/{UID}/{MODEL}/eu/", json.dumps(
            {"did": DID, "id": 7, "data": {"id": 7, "method": "local.query_time", "params": {}}}).encode())
        loop = asyncio.get_running_loop()
        end = loop.time() + 2.0
        while loop.time() < end:
            try:
                pkt = await mower.recv(0.2)
            except TimeoutError:
                continue
            msg = json.loads(pkt.payload)
            frames.append((pkt.topic, msg))
            if msg.get("method") == "get_properties":
                result = [{"siid": i["siid"], "piid": i["piid"], "code": 0, "value": 1} for i in msg["params"]]
                await mower.publish(f"/recv/{DID}/{UID}/{MODEL}/eu/", json.dumps({"id": msg["id"], "result": result}).encode())
            elif msg.get("method") == "action":
                await mower.publish(f"/recv/{DID}/{UID}/{MODEL}/eu/", json.dumps(
                    {"id": msg["id"], "data": {"id": msg["id"], "result": {"code": 0, "out": [{"r": 0, "d": {}}]}}}).encode())
        mower.close()
        state = app.robot.state()
        await main.stop(app)
        return state
    with caplog.at_level(logging.INFO):
        state = asyncio.run(asyncio.wait_for(go(), 15))
    assert frames, "the add-on sent nothing"
    bad = [f for f in frames if not allowed(*f)]
    assert bad == []
    methods = [m.get("method") for _, m in frames]
    assert methods[0] == "local.time" and "get_properties" in methods
    reads = [m["params"]["in"][0]["t"] for _, m in frames if m.get("method") == "action"]
    assert reads[:2] == ["DEV", "CFG"] and "MAPL" in reads
    assert state["commands"] is True and state["settings_write"] is True
    assert Store(tmp_path).did() == DID
    assert Store(tmp_path).robot_address() == ("127.0.0.1", "127.0.0.1")  # pinned from the first session
    assert "option commands is ON" in caplog.text and "option settings_write is ON" in caplog.text


def test_setup_mode_without_tls(tmp_path):
    async def go():
        app = await main.start(Config(web_port=0, advertise_host="127.0.0.1"), str(tmp_path), host="127.0.0.1")
        try:
            return app.setup_mode, app.broker._server
        finally:
            await main.stop(app)
    setup_mode, server = asyncio.run(go())
    assert setup_mode is True and server is None


def test_mqtt_from_supervisor():
    cfg = main.mqtt_from_supervisor(Config(), {"host": "core-mosquitto", "port": 1883, "username": "u",
                                               "password": "p"}, resolves=lambda h: False)
    assert (cfg.mqtt_host, cfg.mqtt_port, cfg.mqtt_username) == ("127.0.0.1", 1883, "u")
    assert main.mqtt_from_supervisor(Config(mqtt_host="h"), {"host": "x"}).mqtt_host == "h"


def test_broker_hosts():
    cfg = Config(advertise_host="192.0.2.10")
    assert main.broker_hosts(cfg) == ["192.0.2.10"]
    assert main.broker_hosts(cfg, "198.51.100.4", ["198.51.100.4"]) == ["192.0.2.10", "198.51.100.4"]
    assert main.broker_hosts(Config(advertise_host="192.0.2.10", bind_host="0.0.0.0"), "198.51.100.4") == ["0.0.0.0"]
    assert main.broker_hosts(Config()) is None  # nothing known: every address, as before


def test_resolve_local_keeps_only_this_hosts_addresses(monkeypatch):
    monkeypatch.setattr(main.socket, "getaddrinfo", lambda name, *a: [(2, 1, 6, "", ("127.0.0.1", 0)),
                                                                      (2, 1, 6, "", ("192.0.2.99", 0))])
    monkeypatch.setattr(main.preflight, "is_local", lambda a: a == "127.0.0.1")
    assert main.resolve_local(["broker.example"]) == ["127.0.0.1"]


def test_robot_address_store_and_re_pin(tmp_path):
    store = Store(tmp_path)
    assert store.robot_address() == (None, None)
    store.set_robot_address("192.0.2.7", "192.0.2.1")
    assert store.robot_address() == ("192.0.2.7", "192.0.2.1")
    store.forget_robot_address()
    assert store.robot_address() == (None, None)
    from mower_local import config
    for value, ok in (("any", True), ("192.0.2.7", True), ("anything", False)):
        (tmp_path / "options.json").write_text(json.dumps({"device_ip": value}))
        try:
            assert config.load(str(tmp_path / "options.json")).device_ip == value and ok
        except config.ConfigError:
            assert not ok


def test_relay_mode_turns_every_option_off_and_wires_the_upstream(tls_files, tmp_path):
    cfg = Config(tls_cert_file=tls_files[0], tls_key_file=tls_files[1], advertise_host="127.0.0.1", broker_port=0,
                 web_port=0, commands=True, settings_write=True, schedule_edit=True, map_edit=True, mode="relay",
                 upstream_host="127.0.0.1")

    async def go():
        app = await main.start(cfg, str(tmp_path), host="127.0.0.1")
        try:
            r = app.robot
            return (r.commands, r.settings_write, r.map_edit, r.schedule_edit, r.relay, app.broker.relay.own,
                    app.broker.recorder is r.recorder, discovery.subscriptions(app.cfg, DID))
        finally:
            await main.stop(app)
    *flags, own, same, subs = asyncio.run(go())
    assert flags == [False, False, False, False, True]
    assert {"127.0.0.1", "::1"} <= own and same and subs == []
