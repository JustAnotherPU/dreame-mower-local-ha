"""Robot: the time answer, both reply envelopes, the poll and the DEV/CFG reads, by shape only."""
import asyncio
import json
import logging

import pytest
from helpers import DID, FakeBroker, FakeMower, fixture, settle

from mower_local import settings, tables
from mower_local.broker import RobotOffline
from mower_local.robot import Robot, RobotError, body_of

NOW = 1765380000


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 5))


def test_query_time_gets_local_time_on_result():
    b = FakeBroker()
    Robot(b, clock=lambda: NOW + 0.7)
    b.push(*fixture("query_time.json"))
    assert b.sent == [(f"/result/{DID}/", {"id": 42, "method": "local.time", "params": NOW})]


def test_other_queries_get_no_answer(caplog):
    b = FakeBroker()
    Robot(b)
    with caplog.at_level(logging.INFO):
        b.push(f"/query/{DID}/u/m/eu/", json.dumps({"id": 5, "data": {"id": 5, "method": "local.other",
                                                                        "params": {"secret": "VALUE-77"}}}).encode())
    assert b.sent == [] and "VALUE-77" not in caplog.text


def test_publishes_for_another_did_are_ignored():
    b = FakeBroker()
    r = Robot(b)
    topic, payload = fixture("status_docked_charged.json")
    b.push(topic.replace(DID, "-1"), payload)
    assert r.cache == {} and r.last_seen is None


def test_body_of_both_envelopes():
    assert body_of({"id": 1, "result": [1]}) == {"id": 1, "result": [1]}
    assert body_of({"id": 1, "data": {"id": 1, "result": [2]}}) == {"id": 1, "result": [2]}
    assert body_of({"id": 1, "data": {"id": 1, "method": "x"}}) == {"id": 1, "method": "x"}
    assert body_of({"method": "properties_changed", "data": "not a dict"})["method"] == "properties_changed"


@pytest.mark.parametrize("name,expect", [
    ("recv_properties_top.json", {(2, 1): 1, (3, 1): 87}),
    ("recv_properties_wrapped.json", {(2, 1): 3, (3, 1): 55}),
])
def test_get_properties_reply_either_envelope(name, expect):
    async def go():
        b = FakeBroker()
        r = Robot(b)
        call = asyncio.create_task(r.get_properties(tables.POLL))
        await asyncio.sleep(0)
        topic, sent = b.sent[0]
        assert topic == f"/ctrl/{DID}/" and sent["method"] == "get_properties" and sent["from"] == "userIot"
        assert sent["did"] == int(DID) and all(i["did"] == DID for i in sent["params"])
        assert [(i["siid"], i["piid"]) for i in sent["params"]] == list(tables.POLL)
        b.push(*fixture(name, rid=sent["id"]))
        await call
        return r.cache
    cache = run(go())
    assert {k: cache[k] for k in expect} == expect


def test_settings_read_keeps_key_names_only():
    async def go():
        b = FakeBroker()
        r = Robot(b)
        call = asyncio.create_task(r.read_setting("DEV"))
        await asyncio.sleep(0)
        sent = b.sent[0][1]
        assert sent["method"] == "action" and sent["params"]["in"] == [{"m": "g", "t": "DEV"}]
        b.push(*fixture("recv_setting.json", rid=sent["id"]))
        return await call
    r, d = run(go())
    assert r == 0 and d == {"alpha": 1, "beta": "x"}


def test_poll_reads_everything_once_and_keeps_no_identifier(caplog):
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, poll_delay=0, poll_interval=60)
        r._on_state(True)
        await settle(3000)
        r._on_state(False)
        return r, [m for _, m in b.sent]
    with caplog.at_level(logging.INFO):
        r, sent = run(go())
    keys = [m["params"]["in"][0]["t"] for m in sent if m["method"] == "action"]
    assert keys[:3] == ["DEV", "CFG", "MAPL"] and keys.count("MAPD") > 1 and keys[-1] == "MPOS"
    assert r.firmware == "9.9.9_0001"
    assert {k: r.settings[k] for k in ("WRP", "FDP", "DND")} == {"WRP": [1, 6, 1], "FDP": 1, "DND": [1, 1260, 420]}
    assert set(r.settings) == set(settings.KEPT) and "VER" not in r.settings
    assert r.settings["TIME"] == "Zone/Placeholder" and r.settings["MSG_ALERT"] == [1, 1, 0, 1]
    assert r.preference["cutting_height_cm"] == 5.5 and r.preference["mowing_mode"] == "efficient"
    assert r.per_zone is True and set(r.zone_preferences) == {1, 2}
    assert r.consumables[0] == {"name": "blades", "used_min": 600, "life_pct": 90}
    assert r.totals == {"area_m2": 12345, "time_min": 4321, "count": 77, "since": 1700000000}
    assert r.rain_until == 0 and len(r.obstacles) == 1 and r.stop_points == [{"zone": 2, "progress": 42.5}]
    assert r.garden["zones"][1]["name"] == "Back lawn" and r.garden["dock"] == {"x": 6000, "y": -500, "a": 90.0}
    assert r.schedules[0]["name"] == "Summer"
    state = json.dumps(r.state())
    for secret in ("SERIAL-PLACEHOLDER", "placeholder\"", "Zone/Placeholder", "12000"):
        assert secret not in state and secret not in caplog.text
    assert "map read: {'zones': 2" in caplog.text


def test_map_is_read_again_only_when_its_hash_changes():
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        r = Robot(b)
        await r.read_map()
        first = sum(m["params"]["in"][0]["t"] == "MAPD" for _, m in b.sent if m["method"] == "action")
        await r.read_map()
        again = sum(m["params"]["in"][0]["t"] == "MAPD" for _, m in b.sent if m["method"] == "action")
        mower.document["map"][0]["name"] = "Renamed"
        mower.text = json.dumps(mower.document, separators=(",", ":"))
        mower.escaped = mower.text.replace('"', '\\"')
        await r.read_map()
        return first, again, r.garden
    first, again, garden = run(go())
    assert first > 1 and again == first and garden["zones"][0]["name"] == "Renamed"


def test_a_map_that_fails_its_hash_is_not_kept(caplog):
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        mower.text = mower.text.replace("Front", "Frant")  # the md5 now names another document
        r = Robot(b)
        await r.read_map()
        return r.garden
    assert run(go()) is None


def test_position_while_docked_is_the_dock_and_live_pose_wins_elsewhere():
    from mower_local import entities
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b)
        await r.read_map()
        await r.get_properties(tables.POLL)
        docked = entities.position(r)
        r.cache[tables.STATUS] = 1
        x = 300
        p = [x & 0xFF, x >> 8, 0x00, 0x10, 0x00, 0]  # x 300 cm, y 256 cm, heading 0
        b.push(f"/status/{DID}/u/m/eu/", json.dumps({"method": "properties_changed", "params": [
            {"siid": 1, "piid": 4, "value": [0xCE, *p, *[0] * 15, 1, 1, 0x88, 0x13, 0, 0, 0, 0, 0, 0, 0xCE]}]}).encode())
        return docked, entities.position(r), entities.states(r), entities.current_zone(r)
    docked, live, states, zone = run(go())
    assert docked == {"x": 6000, "y": -500, "a": 90.0, "source": "dock"}
    assert live == {"x": 3000, "y": 2560, "a": 0.0, "source": "live"}
    assert states["position"] == "3000,2560" and states["progress"] == "50.0" and states["mowed_area"] == "0.0"
    assert zone == (1, "Front lawn") and states["current_zone"] == "Front lawn"


def test_error_reply_and_offline():
    async def go():
        b = FakeBroker()
        r = Robot(b)
        call = asyncio.create_task(r.call("get_properties", [{"siid": 2, "piid": 1}]))
        await asyncio.sleep(0)
        b.push(f"/recv/{DID}/u/m/eu/", json.dumps({"id": b.sent[0][1]["id"], "error": {"code": -1}}).encode())
        with pytest.raises(RobotError):
            await call
        b.robot_online = False
        with pytest.raises(RobotOffline):
            await r.call("get_properties", [{"siid": 2, "piid": 1}])
    run(go())


def test_state_hides_raw_heartbeat_and_serial():
    b = FakeBroker()
    r = Robot(b)
    b.push(*fixture("status_docked_charged.json"))
    state = r.state()
    assert state["properties"]["1.1"] == {"type": "list", "length": 20}
    assert "SERIAL" not in json.dumps(state) and "1.5" not in state["properties"]


def test_read_schedules_remembers_v2_after_first_read():
    async def go():
        b = FakeBroker()
        FakeMower(b, schedule_v2=True)
        r = Robot(b)
        await r.read_map()
        await r.read_schedules()
        first = [p["params"]["in"][0]["t"] for _, p in b.sent if p.get("method") == "action"]
        b.sent.clear()
        await r.read_schedules()
        second = [p["params"]["in"][0]["t"] for _, p in b.sent if p.get("method") == "action"]
        return r.schedules, first, second
    schedules, first, second = run(go())
    assert schedules and "SCHDIV3" in first and "SCHDIV2" in first
    assert "SCHDIV3" not in second and "SCHDIV2" in second
