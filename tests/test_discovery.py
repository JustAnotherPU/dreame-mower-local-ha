"""MQTT discovery: payload snapshots with the options off and on, command topics only with `commands`, and a
session that never subscribes with both options off and hands commands on when they are on."""
import asyncio
import json

from helpers import DID, FIXTURES, FakeBroker, fixture

from mower_local import discovery, entities
from mower_local import mqtt_codec as m
from mower_local.config import Config
from mower_local.robot import Robot

CFG = Config(device_name="Dreame Mower")
CFG_ON = Config(device_name="Dreame Mower", commands=True, settings_write=True)


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _keys(v)


ALL_KEYS = frozenset(e[3]["needs"] for e in discovery.ENTITIES.values() if "needs" in e[3])  # a mower with every key


def test_configs_match_the_snapshots():
    snap = json.loads((FIXTURES / "discovery_snapshot.json").read_text())
    assert json.loads(json.dumps(discovery.configs(CFG, DID, "1.2.3_4567"))) == snap["off"]
    assert json.loads(json.dumps(discovery.configs(CFG_ON, DID, "1.2.3_4567"))) == snap["on"]


def test_no_command_topic_with_options_off_and_unique_ids_kept():
    configs = discovery.configs(CFG, DID)
    for topic, payload in configs.items():
        if payload is None:
            continue
        assert not any("command" in k or k in ("cmd_t", "set_topic") for k in _keys(payload)), topic
        assert payload["unique_id"].endswith("_local") and f"/{payload['unique_id']}/config" in topic
    lawn = [p for t, p in configs.items() if t.startswith("homeassistant/lawn_mower/")]
    assert len(lawn) == 1 and lawn[0]["activity_state_topic"] == "~/mower/state"
    # the 0.1 unique ids are all still there, so Home Assistant keeps the same entities
    for suffix in ("mower", "battery", "status", "error", "charging", "task", "remaining_minutes", "firmware", "online"):
        assert any(t.endswith(f"_{DID}_{suffix}_local/config") and p for t, p in configs.items())


def test_options_on_add_commands_and_controls():
    configs = discovery.configs(CFG_ON, DID, None, ALL_KEYS)
    lawn = next(p for t, p in configs.items() if t.startswith("homeassistant/lawn_mower/"))
    assert lawn["start_mowing_command_topic"] == "~/mower/start" and lawn["dock_command_topic"] == "~/mower/dock"
    assert all(p is not None for t, p in configs.items()
               if "relay_last_from_app" not in t and "camera_on" not in t)  # relay mode; the camera option
    subs = discovery.subscriptions(CFG_ON, DID)
    assert discovery.COMMAND_TOPIC in subs and f"mower_local/{DID}/set/set_dnd_window" in subs
    assert not any("+" in t or "#" in t for t in subs)  # exact topics: our own state topics never come back
    commands_only = discovery.subscriptions(Config(commands=True), DID)
    assert not any("/set/" in t for t in commands_only) and len(commands_only) == 12  # 3 lawn, 8 buttons, JSON


def test_states_from_the_docked_fixture():
    b = FakeBroker()
    r = Robot(b)
    b.push(*fixture("status_docked_charged.json"))
    s = discovery.states(DID, r)
    base = f"mower_local/{DID}"
    assert s[f"{base}/mower/state"] == b"docked" and s[f"{base}/battery/state"] == b"100"
    assert s[f"{base}/online/state"] == b"ON" and s[f"{base}/availability"] == b"online"
    assert s[f"{base}/progress/state"] == b"None" and s[f"{base}/position/state"] == b"None"  # no map, no pose yet
    assert b"SERIAL" not in b"".join(s.values())


def test_session_publishes_and_never_subscribes():
    async def go():
        got, done = [], asyncio.Event()

        async def ha_broker(reader, writer):
            buf = b""
            while True:
                data = await reader.read(65536)
                if not data:
                    return
                packets, buf = m.parse(buf + data)
                for p in packets:
                    got.append(p)
                    if isinstance(p, m.Connect):
                        writer.write(m.build_connack(0))
                if sum(isinstance(p, m.Publish) for p in got) >= 20:
                    done.set()
        server = await asyncio.start_server(ha_broker, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        b = FakeBroker()
        r = Robot(b)
        b.push(*fixture("status_docked_charged.json"))
        cfg = Config(mqtt_host="127.0.0.1", mqtt_port=port, mqtt_username="user", mqtt_password="pw")
        d = discovery.Discovery(cfg, b, r, on_command=lambda t, p: None)
        d.start()
        await asyncio.wait_for(done.wait(), 5)
        await d.stop()
        server.close()
        return got
    got = asyncio.run(go())
    assert isinstance(got[0], m.Connect) and got[0].will_topic == f"mower_local/{DID}/bridge"
    assert not any(isinstance(p, (m.Subscribe, m.Unsubscribe)) for p in got)
    pubs = {p.topic: p.payload for p in got if isinstance(p, m.Publish)}
    assert all(p.retain for p in got if isinstance(p, m.Publish))
    assert pubs[f"mower_local/{DID}/bridge"] == b"online"
    assert pubs[f"mower_local/{DID}/mower/state"] == b"docked"
    assert not any(b"command" in t.encode() for t in pubs)


def test_session_with_commands_subscribes_and_hands_on_only_live_messages():
    async def go():
        got, handed, done = [], [], asyncio.Event()

        async def ha_broker(reader, writer):
            buf = b""
            while True:
                data = await reader.read(65536)
                if not data:
                    return
                packets, buf = m.parse(buf + data)
                for p in packets:
                    got.append(p)
                    if isinstance(p, m.Connect):
                        writer.write(m.build_connack(0))
                    if isinstance(p, m.Subscribe):
                        writer.write(m.build_publish(discovery.COMMAND_TOPIC, b'{"action":"start"}', retain=True))
                        writer.write(m.build_publish(discovery.COMMAND_TOPIC, b'{"action":"dock"}'))
        server = await asyncio.start_server(ha_broker, "127.0.0.1", 0)
        b = FakeBroker()
        r = Robot(b)
        cfg = Config(mqtt_host="127.0.0.1", mqtt_port=server.sockets[0].getsockname()[1], commands=True)

        def on_command(topic, payload):
            handed.append((topic, payload))
            done.set()
        d = discovery.Discovery(cfg, b, r, on_command=on_command)
        d.start()
        await asyncio.wait_for(done.wait(), 5)
        await d.stop()
        server.close()
        return got, handed
    got, handed = asyncio.run(go())
    subs = [p for p in got if isinstance(p, m.Subscribe)]
    assert len(subs) == 1 and discovery.COMMAND_TOPIC in [t for t, _ in subs[0].topics]
    assert handed == [(discovery.COMMAND_TOPIC, b'{"action":"dock"}')]  # the retained start was dropped


def test_an_entity_that_needs_a_cfg_key_waits_for_the_mower_to_report_it():
    def shown(keys):
        return {t.split("/")[2].removeprefix(f"mower_local_{DID}_").removesuffix("_local")
                for t, p in discovery.configs(CFG_ON, DID, None, keys).items() if p is not None}
    assert "set_daylight_saving" not in shown(None)  # CFG not read yet
    assert "set_daylight_saving" not in shown(frozenset({"WRP", "FDP"}))  # a mower without the key
    assert {"set_daylight_saving", "set_weather_forecast"} <= shown(frozenset({"DLS", "WRF"}))
    assert "set_frost" in shown(None)  # entities without "needs" do not wait
    for p in discovery.configs(CFG_ON, DID, None, frozenset({"DLS", "WRF"})).values():
        assert p is None or "needs" not in p


def test_every_published_attribute_set_is_announced():
    made = set(entities.attributes(Robot(FakeBroker())))
    assert made and made <= set(discovery.ATTRIBUTES)
