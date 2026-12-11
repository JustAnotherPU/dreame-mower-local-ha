"""0.3 features against the fake mower: device codes and events, work log, trail, map edit sessions, store."""
import asyncio
import json

from helpers import DID, FakeBroker, FakeMower, settle

from mower_local import codes, entities, mapdata, pose, tables
from mower_local.robot import Robot
from mower_local.store import Store

HB = [206, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100, 33, 255, 0, 0, 128, 171, 127, 206]


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 10))


def test_codes_from_the_heartbeat_bitmask():
    v = list(HB)
    v[1], v[8], v[10] = 0b10, 0b1, 0x80  # code 1 (tilted), code 56 (rain), code 79 (always set, ignored)
    assert codes.active(v) == [1, 56]
    assert codes.worst([56, 28, 1]) == 1 and codes.worst([56, 28]) == 28 and codes.worst([]) is None
    assert codes.describe(999) == {"code": 999, "name": "code 999", "level": "warning"}
    assert codes.active(HB[:-1]) is None


def test_code_changes_become_notices_and_the_error_sensors_follow():
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        r = Robot(b)
        await r._read_poll()
        first = (list(r.notices), entities.states(r)["problem"], entities.states(r)["error"])
        mower.props[(1, 1)] = HB[:2] + [0b100] + HB[3:]  # code 10 set
        await r._read_poll()
        raised = r.notices.pop()
        mower.props[(1, 1)] = HB
        await r._read_poll()
        cleared = r.notices.pop()
        b.push(f"/status/{DID}/u/m/eu/", json.dumps({"method": "properties_changed", "params": [
            {"siid": 2, "piid": 2, "value": 48}]}).encode())
        return first, raised, cleared, r.notices.pop(), r.last_code
    first, raised, cleared, announced, last = run(go())
    assert first == ([], "none", "0")
    assert raised == {"event_type": "error", "code": 10, "name": "charging fault", "level": "error", "source": "heartbeat"}
    assert cleared["event_type"] == "cleared" and cleared["code"] == 10
    assert announced["event_type"] == "info" and announced["name"] == "task finished" and last == 48


def test_a_pair_left_out_of_the_reply_is_recorded():
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        del mower.props[(2, 2)]
        orig = mower._answer

        def answer(msg):  # leave 2:2 out, as the A1 Pro does
            if msg["method"] == "get_properties":
                msg = {**msg, "params": [i for i in msg["params"] if (i["siid"], i["piid"]) != (2, 2)]}
            orig(msg)
        mower._answer = answer
        r = Robot(b)
        await r._read_poll()
        return r.unanswered
    assert run(go()) == {"2.2": "absent"}


def test_mission_event_goes_to_the_work_log(tmp_path):
    store = Store(tmp_path)
    b = FakeBroker()
    r = Robot(b, clock=lambda: 1765400000)
    r.on_mission = store.add_mission
    b.push(f"/status/{DID}/u/m/eu/", json.dumps({"method": "event_occured", "params": {
        "siid": 4, "eiid": 1, "arguments": [{"piid": 1, "value": 102}, {"piid": 2, "value": 45},
                                             {"piid": 3, "value": 12050}, {"piid": 7, "value": 1},
                                             {"piid": 8, "value": 1765397000}, {"piid": 9, "value": "path/x"},
                                             {"piid": 11, "value": 1}]}}).encode())
    entry = {"mode": "zones", "duration_min": 45, "result": "finished", "start": 1765397000, "scheduled": 1,
             "area_m2": 120.5, "at": 1765400000}
    assert list(r.worklog) == [entry] and store.worklog() == [entry]
    state = entities.states(r)
    assert state["last_mission"] == "finished"
    assert entities.attributes(r)["last_mission"]["history"] == [entry]
    assert "path/x" not in json.dumps(store.worklog())


def test_trail_pages_and_garden_extras():
    async def go():
        b = FakeBroker()
        mower = FakeMower(b, status=1)
        mower.trail[60] = ((1 << 19) - 1, (1 << 19) - 1)  # a break between two lanes
        r = Robot(b)
        await r.read_map()
        await r.read_extras()
        await r._read_poll()
        await r.read_trail()
        return r
    r = run(go())
    assert len(r.trail) == 130 and r.trail[60] is None and r.trail[1] == [100, 50]
    extras = entities.card_extras(r)
    assert [len(s["poly"]) for s in extras["trail"]] == [60, 69]
    assert extras["obstacles"] == [{"id": 1, "type": 0, "poly": [[1000, 1000], [1200, 1000], [1200, 1300]]}]
    assert set(extras) == {"trail", "obstacles", "zone_status", "position", "wifi_map"}
    assert pose.trail("not base64!") is None and mapdata.segments([None, [0, 0], None, [1, 1], [2, 2]]) == [
        {"poly": [[1, 1], [2, 2]]}]


def test_map_edit_session_order_and_refusal_while_mowing():
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, map_edit=True)
        await r.read_map()
        await r._read_poll()
        b.sent.clear()
        result, ack = await r.edit_map(219, {"region": 1, "name": "Front"})
        order = [m["params"]["in"][0].get("o", m["params"]["in"][0].get("t")) for _, m in b.sent]
        r.cache[tables.STATUS] = 1
        try:
            await r.edit_map(219, {"region": 1, "name": "Front"})
            refused = False
        except Exception as e:
            refused = type(e).__name__
        return order, result, ack, refused
    order, result, ack, refused = run(go())
    assert order[:3] == [204, 219, 201] and order[3] == "MAPL"  # the map is read again after the edit
    assert result == (0, None) and ack == {"o": 219, "status": True, "error": 0}
    assert refused == "Denied"


def test_map_copies_are_kept_per_slot(tmp_path):
    store = Store(tmp_path)
    for i in range(7):
        store.keep_map(0, f"{i:x}" * 32, b"{}")
    store.keep_map(0, "../../etc", b"{}")
    assert len(store.map_copies()) == 5 and all(n.startswith("map1-") for n in store.map_copies())


def test_map_is_copied_when_read():
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b)
        got = []
        r.on_map = lambda i, h, t: got.append((i, len(h), json.loads(t)["map"][0]["name"]))
        await r.read_map()
        await r.read_map()  # same hash: not copied again
        return got
    assert run(go()) == [(0, 32, "Front lawn")]


def test_info_codes_are_not_errors():
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        r = Robot(b)
        v = list(HB)
        v[7] = 0b10  # code 49: task started (info)
        mower.props[(1, 1)] = v
        await r._read_poll()
        info = (entities.states(r)["error"], entities.states(r)["problem"], r.notices.pop()["event_type"])
        v[2] = 0b100  # and code 10: charging fault (error)
        await r._read_poll()
        return info, entities.states(r)["error"], entities.states(r)["problem"]
    info, err, problem = run(go())
    assert info == ("0", "none", "info") and (err, problem) == ("10", "charging fault")
    assert codes.is_info(49) and not codes.is_info(43)


def test_alerts_cold_low_drop_and_offline():
    t = [1000.0]

    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        r = Robot(b, clock=lambda: t[0])
        await r._read_poll()
        quiet = dict(r.alerts)
        v = list(HB)
        v[6] = 0b1000  # code 43: too cold to charge
        mower.props[(1, 1)] = v
        await r._read_poll()
        cold = r.alerts["charge_paused_cold"]
        mower.props[(1, 1)] = HB
        await r._read_poll()  # the code is gone
        mower.props[(2, 1)], mower.props[(3, 1)] = 1, 99  # mowing, off the dock
        await r._read_poll()
        t[0] += 77
        mower.props[(3, 1)] = 4
        await r._read_poll()
        mid = dict(r.alerts)
        r._on_state(False)
        events = [n for n in r.notices if n["event_type"] == "alert"]
        return quiet, cold, mid, r.alerts["offline_away"], events, entities.states(r)
    quiet, cold, mid, away, events, st = run(go())
    assert not any(quiet.values()) and cold
    assert mid == {"charge_paused_cold": False, "battery_low": True, "battery_dropping": True, "offline_away": False}
    assert away and st["offline_away"] == "ON" and st["battery_dropping"] == "ON"
    assert [e["alert"] for e in events] == ["charge_paused_cold", "battery_low", "battery_dropping", "offline_away"]
    assert next(e for e in events if e["alert"] == "battery_dropping")["lost"] == 95


def test_cold_from_status_or_charging_state():
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        r = Robot(b)
        mower.props[(3, 2)] = 16
        await r._read_poll()
        return r.alerts["charge_paused_cold"], entities.states(r)["mower"]
    cold, _ = run(go())
    assert cold


def test_stop_pause_and_dock_never_wait_behind_other_work():
    from mower_local.commands import Commands
    BASE = f"mower_local/{DID}"

    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, commands=True, settings_write=True)
        await r._read_poll()
        c = Commands(r)
        await c._lock.acquire()  # a map edit or a preference write is under way
        b.sent.clear()
        for t in (f"{BASE}/command/stop", f"{BASE}/mower/pause", f"{BASE}/mower/dock", f"{BASE}/command/find"):
            c.handle(t, b"PRESS")
        await settle(200)
        sent = [(m["params"].get("siid"), m["params"].get("aiid")) for _, m in b.sent if m.get("method") == "action"]
        c._lock.release()
        await settle(200)
        after = [m for _, m in b.sent if m.get("method") == "action"]
        return sent, len(after)
    sent, total = run(go())
    assert sorted(sent) == [(5, 2), (5, 3), (5, 4)]  # find waited for the lock
    assert total == 4


def test_polling_survives_any_step_error_and_logs_it_once(caplog):
    import logging

    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, poll_delay=0, poll_interval=0.01)

        async def broken():
            raise ValueError("bad map point")
        r.read_info = broken
        r._on_state(True)
        await asyncio.sleep(0.3)
        polls = r.cache.get(tables.BATTERY)
        r._on_state(False)
        return polls
    with caplog.at_level(logging.WARNING):
        assert run(go()) is not None  # the poll went on
    assert caplog.text.count("poll step broken failed: ValueError") == 1


def test_a_dead_poll_marks_the_mower_unavailable():
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, poll_delay=0, poll_interval=0.01)

        def boom(now):
            raise SystemError("broken step list")
        r._poll_steps = boom
        r._on_state(True)
        await asyncio.sleep(0.1)
        return r.online, r.polling_stopped
    online, stopped = run(go())
    assert stopped and not online


def test_map_chunks_are_bounded_and_must_move_forward():
    async def go(answer):
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b)

        async def read_setting(key, d=None):
            if key == "MAPI":
                return 0, {"hash": "0" * 32, "size": 1000}
            return answer(d)
        r.read_setting = read_setting
        return await r.read_document("MAPI", {"idx": 0}, "MAPD", ("start", "size"), 400)
    huge = lambda d: (0, {"data": "x" * 5000, "size": 400})  # noqa: E731
    stuck = lambda d: (0, {"data": "x", "size": d["size"]})  # short text, full size (quote quirk): moves on  # noqa: E731
    calls = []
    counted = lambda d: (calls.append(d) or (0, {"data": "x", "size": 1}))  # noqa: E731
    ok = lambda d: (0, {"data": "y" * min(400, 1000 - d["start"]), "size": min(400, 1000 - d["start"])})  # noqa: E731
    assert run(go(huge)) is None
    assert run(go(counted)) is None and len(calls) <= 12
    assert run(go(stuck)) is not None  # size 400 moves on, the text may be shorter (quote quirk)
    assert run(go(ok))[0] == b"y" * 1000


def test_time_request_with_an_implausible_clock_is_not_answered(caplog):
    import logging
    for clock, answered in ((1765400000, True), (86400, False), (5000000000, False)):
        b = FakeBroker()
        r = Robot(b, clock=lambda c=clock: c)
        b.push(f"/query/{DID}/uid-placeholder-77/m/eu/", json.dumps(
            {"did": DID, "id": 7, "data": {"id": 7, "method": "local.query_time", "params": {}}}).encode())
        assert any(t.startswith("/result/") for t, _ in b.sent) is answered


def test_ai_obstacle_photos_sensor_and_switch():
    from mower_local import discovery
    from mower_local.commands import Commands
    from mower_local.config import Config

    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        r = Robot(b, settings_write=True)
        await r.read_info()
        before = entities.states(r)
        b.sent.clear()
        Commands(r).handle(f"mower_local/{DID}/set/set_ai_obstacle_photos", b"ON")
        await settle(400)
        writes = [m["params"]["in"][0] for _, m in b.sent if m["params"]["in"][0].get("m") == "s"]
        return before, writes, mower.writes

    before, writes, mower_writes = run(go())
    assert (before["ai_obstacle_photos"], before["set_ai_obstacle_photos"]) == ("OFF", "OFF")  # CFG AOP 0
    assert writes == [{"m": "s", "t": "AOP", "d": {"value": 1}}] and mower_writes == [("AOP", {"value": 1})]
    off = discovery.configs(Config(), DID)
    on = discovery.configs(Config(settings_write=True), DID)
    switch = f"homeassistant/switch/mower_local_{DID}_set_ai_obstacle_photos_local/config"
    sensor = f"homeassistant/binary_sensor/mower_local_{DID}_ai_obstacle_photos_local/config"
    assert off[switch] is None and off[sensor] is not None
    assert on[switch]["command_topic"] == "~/set/set_ai_obstacle_photos"


def test_each_finished_run_keeps_its_trail_and_battery_curve(tmp_path):
    from types import SimpleNamespace as NS
    from mower_local.__main__ import GardenRoute
    store = Store(tmp_path)

    async def go():
        b = FakeBroker()
        mower = FakeMower(b, status=1)
        r = Robot(b, clock=lambda: 1765400000)
        r.on_mission, r.on_run = store.add_mission, store.keep_run
        await r.read_map()
        await r._read_poll()
        await r.read_trail()
        b.push(f"/status/{DID}/u/m/eu/", json.dumps({"method": "event_occured", "params": {
            "siid": 4, "eiid": 1, "arguments": [{"piid": 1, "value": 102}, {"piid": 2, "value": 45},
                                                 {"piid": 7, "value": 1}]}}).encode())
        return r
    r = run(go())
    kept = store.run(1765400000)
    assert store.runs() == [1765400000] and kept["entry"]["result"] == "finished"
    assert kept["trail"] == r.trail and len(kept["trail"]) > 0 and kept["battery"][0][0] == 1765400000
    route = GardenRoute(r, store)
    listing = run(route._runs(None, NS(query=""), None))
    one = run(route._runs(None, NS(query="at=1765400000"), None))
    assert listing[0] == 200 and listing[1]["runs"][0]["trail_points"] == len(r.trail)
    assert one[0] == 200 and one[1]["trail"] == r.trail
    assert run(route._runs(None, NS(query="at=1"), None))[0] == 404
    assert run(route._runs(None, NS(query="at=x"), None))[0] == 404


def test_bluetooth_and_power_off_pushes():
    b = FakeBroker()
    r = Robot(b)
    assert entities.states(r)["bluetooth"] == entities.UNKNOWN
    for siid, piid, v in ((1, 53, True), (2, 57, 1)):
        b.push(f"/status/{DID}/u/m/eu/", json.dumps({"method": "properties_changed", "params": [
            {"did": DID, "siid": siid, "piid": piid, "value": v}]}).encode())
    assert entities.states(r)["bluetooth"] == "ON"
    assert {"event_type": "alert", "alert": "powered_off"} in r.notices
