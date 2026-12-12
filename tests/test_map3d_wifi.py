"""3D map (OBJ, task 10, 2:54 progress) and the Wi-Fi network list (NET), against the fake mower. Formats from the
vendor app, not yet seen on this mower; every name, SSID and address here is synthetic."""
import asyncio
import json
import logging

import pytest
from helpers import DID, FakeBroker, FakeMower, settle

from mower_local import discovery, entities, guard, relay, tables, uploads
from mower_local import robot as robot_mod
from mower_local.commands import Commands
from mower_local.config import Config
from mower_local.guard import Denied, check_ctrl
from mower_local.robot import Robot

BASE = f"mower_local/{DID}"
EVERYTHING = {"commands": True, "settings_write": True, "map_edit": True, "schedule_edit": True}
OBJ_READ = {"m": "g", "t": "OBJ", "d": {"type": "3dmap"}}
NET_READ = {"m": "g", "t": "NET"}


def items(b):
    """The first in item of every 2:50 request, and get_properties params, in order."""
    out = []
    for t, m in b.sent:
        if t.startswith("/ctrl/"):
            out.append(m["params"] if m["method"] == "get_properties" else m["params"]["in"][0])
    return out


async def started(**options):
    b = FakeBroker()
    mower = FakeMower(b)
    r = Robot(b, poll_delay=0, poll_interval=3600, **options)
    r._on_state(True)
    await settle(4000)
    assert r.garden is not None
    b.sent.clear()
    return b, mower, r


async def until(cond, seconds=5):
    for _ in range(int(seconds / 0.01)):
        if cond():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condition not reached")


def push(b, siid, piid, value):
    b.push(f"/status/{DID}/uid-placeholder-77/m/eu/", json.dumps(
        {"method": "properties_changed", "params": [{"siid": siid, "piid": piid, "value": value}]}).encode())


# ---------------------------------------------------------------- 3D map

def test_make_3d_map_sends_obj_then_task_10_and_follows_pushes_to_100():
    async def go(index):
        b, mower, r = await started(commands=True)
        result = await r.make_3d_map(index)
        await until(lambda: r.map3d["state"] == "done" and items(b).count(OBJ_READ) == 2)
        r._on_state(False)
        return result, items(b), dict(r.map3d)
    result, sent, job = asyncio.run(asyncio.wait_for(go(None), 10))
    assert result == (0, None)
    assert sent == [OBJ_READ, {"m": "a", "p": 0, "o": 10, "d": {"idx": 0}}, OBJ_READ]  # the current map
    assert job == {"state": "done", "progress": 100, "exists": True, "file": None}
    _, sent, _ = asyncio.run(asyncio.wait_for(go(1), 10))
    assert sent[1] == {"m": "a", "p": 0, "o": 10, "d": {"idx": 1}}


def test_without_a_push_2_54_is_read_and_a_99_20_push_ends_the_job(monkeypatch):
    monkeypatch.setattr(robot_mod, "MAP3D_POLL", 0.05)
    async def go():
        b, mower, r = await started(commands=True)
        mower.map3d_progress, mower.props[(2, 54)] = (), 40
        await r.make_3d_map()
        await until(lambda: r.map3d["progress"] == 40)
        polls = [x for x in items(b) if x == [{"did": DID, "siid": 2, "piid": 54}]]
        push(b, 99, 20, {"anything": "the value is not looked at"})
        await until(lambda: r.map3d["state"] == "done" and items(b).count(OBJ_READ) == 2)
        r._on_state(False)
        return polls, r.map3d
    polls, job = asyncio.run(asyncio.wait_for(go(), 10))
    assert polls and job["state"] == "done" and job["progress"] == 100


def test_a_stale_100_read_does_not_end_a_new_job_and_the_job_times_out(monkeypatch):
    monkeypatch.setattr(robot_mod, "MAP3D_POLL", 0.02)
    monkeypatch.setattr(robot_mod, "MAP3D_TIMEOUT", 0.3)
    async def go():
        b, mower, r = await started(commands=True)
        mower.map3d_progress, mower.props[(2, 54)] = (), 100  # left from an earlier job
        await r.make_3d_map()
        await until(lambda: r.map3d["state"] != "running")
        reads = sum(x == [{"did": DID, "siid": 2, "piid": 54}] for x in items(b))
        state = (r.map3d["state"], r.map3d["progress"])  # the stale 100 is not shown either
        await r.make_3d_map()  # a new job may start after a timeout
        r._on_state(False)  # the mower reconnects: the job is no longer followed
        await settle()
        return state, reads, r.map3d["state"]
    state, reads, after = asyncio.run(asyncio.wait_for(go(), 10))
    assert state == ("timeout", 0) and reads >= 3 and after == "interrupted"


def test_a_pushed_100_ends_the_job_and_a_second_press_meanwhile_is_refused():
    async def go():
        b, mower, r = await started(commands=True)
        mower.map3d_progress = ()
        await r.make_3d_map()
        with pytest.raises(Denied):
            await r.make_3d_map()
        push(b, 2, 54, 100)
        await until(lambda: r.map3d["state"] == "done")
        r._on_state(False)
        return [x.get("o") for x in items(b) if isinstance(x, dict)]
    assert asyncio.run(asyncio.wait_for(go(), 10)).count(10) == 1


def test_without_commands_nothing_is_sent_not_even_the_obj_read():
    async def go(**options):
        b, mower, r = await started(**options)
        with pytest.raises(Denied):
            await r.make_3d_map()
        r._on_state(False)
        return items(b), r.map3d["state"]
    for options in ({}, {"settings_write": True, "map_edit": True, "schedule_edit": True}):
        assert asyncio.run(asyncio.wait_for(go(**options), 10)) == ([], None)


def test_the_guard_opens_task_10_with_commands_only():
    task = {"m": "a", "p": 0, "o": 10, "d": {"idx": 0}}
    params = {"siid": 2, "aiid": 50, "in": [task]}
    assert check_ctrl("action", params, DID, commands=True)["in"] == [task]
    for options in ({}, {"settings_write": True, "map_edit": True, "schedule_edit": True}):
        with pytest.raises(Denied):
            check_ctrl("action", params, DID, **options)
    for bad in ({"idx": tables.MAP_SLOTS}, {"idx": -1}, {}, {"idx": 0, "x": 1}, None):
        item = {"m": "a", "p": 0, "o": 10} if bad is None else {"m": "a", "p": 0, "o": 10, "d": bad}
        with pytest.raises(Denied):
            check_ctrl("action", {"siid": 2, "aiid": 50, "in": [item]}, DID, **EVERYTHING)
    with pytest.raises(Denied):  # p as listed only
        check_ctrl("action", {"siid": 2, "aiid": 50, "in": [{**task, "p": 1}]}, DID, **EVERYTHING)


def test_the_obj_and_net_reads_are_exact():
    assert check_ctrl("action", {"siid": 2, "aiid": 50, "in": [OBJ_READ]}, DID)["in"] == [OBJ_READ]
    assert check_ctrl("action", {"siid": 2, "aiid": 50, "in": [NET_READ]}, DID)["in"] == [NET_READ]
    for bad in ({"m": "g", "t": "OBJ"}, {"m": "g", "t": "OBJ", "d": {"type": "map"}},
                {"m": "g", "t": "OBJ", "d": {"type": "3dmap", "idx": 0}}, {"m": "g", "t": "NET", "d": {}},
                {"m": "g", "t": "NET", "d": {"ssid": "ExampleNet"}}):
        with pytest.raises(Denied):
            check_ctrl("action", {"siid": 2, "aiid": 50, "in": [bad]}, DID, **EVERYTHING)
    assert check_ctrl("get_properties", [{"siid": 2, "piid": 54}], DID) == [{"did": DID, "siid": 2, "piid": 54}]


@pytest.mark.parametrize("o", [14, 2])
def test_wifi_change_and_remote_control_are_always_refused_over_mqtt(o):
    assert o not in tables.TASKS
    EVERYTHING = {opt: True for opt in tables.OPTIONS}
    for p in (0, 1, 2, 3):
        for d in (None, {}, {"idx": 0}, {"ssid": "ExampleNet"}, {"v": 0, "w": 0}, [0, 0]):
            item = {"m": "a", "p": p, "o": o} if d is None else {"m": "a", "p": p, "o": o, "d": d}
            with pytest.raises(Denied):
                check_ctrl("action", {"siid": 2, "aiid": 50, "in": [item]}, DID, **EVERYTHING)


def test_the_button_and_the_json_command_reach_make_3d_map():
    b = FakeBroker()
    c = Commands(Robot(b))
    assert c.parse(f"{BASE}/command/make_3d_map", b"PRESS") == ("command", "make_3d_map", None)
    assert c.parse(discovery.COMMAND_TOPIC, b'{"action": "make_3d_map"}') == ("command", "make_3d_map", None)
    assert c.parse(discovery.COMMAND_TOPIC, b'{"action": "make_3d_map", "map_id": 2}') == ("command", "make_3d_map", 1)
    for bad in (b'{"action": "make_3d_map", "map_id": 9}', b'{"action": "make_3d_map", "idx": 0}'):
        with pytest.raises(ValueError):
            c.parse(discovery.COMMAND_TOPIC, bad)
    cfg = discovery.configs(Config(commands=True), DID)
    button = cfg[f"homeassistant/button/mower_local_{DID}_make_3d_map_local/config"]
    assert button["name"] == "Make 3D map" and f"{BASE}/command/make_3d_map" in discovery.subscriptions(
        Config(commands=True), DID)
    assert discovery.configs(Config(), DID)[f"homeassistant/button/mower_local_{DID}_make_3d_map_local/config"] is None


def test_progress_sensor_and_the_file_received_after_the_job():
    b = FakeBroker()
    r = Robot(b, clock=lambda: 1765400000.5)
    assert entities.states(r)["map3d_progress"] == "None"
    r.note_upload("pcd", 5_000_000, 1765400100)  # no job yet
    assert r.map3d["file"] is None
    r.map3d, r._map3d_started = {"state": "running", "progress": 0, "exists": False, "file": None}, 1765400000.5
    push(b, 2, 54, 37)
    r.note_upload("0623.txt", 120, 1765400050)  # the log the mower sends at connect: not the 3D map
    assert entities.states(r)["map3d_progress"] == "37" and r.map3d["file"] is None
    r.note_upload("pcd", 5_000_000, 1765400100)
    attr = entities.attributes(r)["map3d_progress"]
    assert attr == {"state": "running", "on_mower": False, "file_received": True,
                    "file": {"suffix": "pcd", "bytes": 5_000_000, "at": 1765400100}}
    push(b, 99, 20, 1)
    assert entities.states(r)["map3d_progress"] == "100" and r.map3d["state"] == "done"
    r.map3d = {"state": "failed", "progress": 0, "exists": False, "file": None}  # task 10 refused: no job
    r.note_upload("pcd", 5_000_000, 1765400200)
    assert r.map3d["file"] is None


def test_a_large_point_cloud_upload_is_accepted_and_refusals_log_the_suffix_only(tmp_path, caplog):
    assert uploads.MAX_UPLOAD >= 64 << 20
    for suffix in ("pcd", "pcd.gz", "4676.bin"):
        reply = uploads.presign_reply(suffix, "http://10.0.0.5:19977", DID, 1765400000)
        assert guard.check_result(reply) == reply and tables.PRESIGN_OBJ.fullmatch(reply["result"][suffix]["obj_name"])
    caplog.set_level(logging.DEBUG)
    b = FakeBroker()
    r = Robot(b, clock=lambda: 1765400000)
    r.upload_base = lambda: "http://10.0.0.5:19977"
    b.push(f"/query/{DID}/uid-placeholder-77/m/eu/", json.dumps(
        {"id": 5, "method": "_sync.gen_presigned_url", "params": {"suffix": f"pcd_{DID}"}}).encode())
    assert "'pcd??#'" in caplog.text and not b.sent  # shown with odd characters and the DID masked, not answered

    from types import SimpleNamespace as NS
    async def chunks(limit):
        yield b"x"
    up = uploads.Uploads(tmp_path)
    path = f"/{uploads.PREFIX}/ali_dreame/../{DID}_120000.pcd"
    assert asyncio.run(up.handle(NS(method="PUT", path=path, peer="10.0.0.9", chunks=chunks)))[0] == 400
    assert "object name rejected (.pcd)" in caplog.text
    assert f"{DID}_" not in caplog.text and "ali_dreame" not in caplog.text


# ---------------------------------------------------------------- Wi-Fi networks

MARK = "MARKER-7f3a1c"  # must never leave read_wifi


def _net(as_text):
    d = {"current": "ExampleNet", "list": [
        {"ssid": "ExampleNet", "extra": MARK, "ip": "192.0.2.7", "rssi": -48, "other": MARK},
        {"ssid": "ExampleGuest", "extra": MARK + "2", "ip": "192.0.2.8", "rssi": -71},
        {"ssid": MARK + "\n"}, "not an object"], "other": MARK}
    return json.dumps(d) if as_text else d


@pytest.mark.parametrize("as_text", [False, True])
def test_wifi_list_keeps_only_ssid_and_signal(as_text, caplog):
    caplog.set_level(logging.DEBUG)
    async def go():
        b = FakeBroker()
        mower = FakeMower(b)
        mower.net = _net(as_text)
        r = Robot(b, poll_delay=0, poll_interval=3600)
        r._on_state(True)
        await settle(4000)
        out = {"sent": json.dumps(b.sent), "items": items(b),
               "states": discovery.states(DID, r), "configs": json.dumps(discovery.configs(Config(), DID)),
               "notices": json.dumps(list(r.notices)), "state": json.dumps(r.state(), default=str),
               "garden": json.dumps(entities.card_extras(r), default=str), "wifi": r.wifi}
        r._on_state(False)
        return out
    out = asyncio.run(asyncio.wait_for(go(), 10))
    assert NET_READ in out["items"]  # the exact frame: no "d"
    assert out["wifi"] == {"current": "ExampleNet", "networks": [{"ssid": "ExampleNet", "rssi": -48},
                                                                 {"ssid": "ExampleGuest", "rssi": -71}]}
    states = out["states"]
    assert states[f"{BASE}/wifi_network/state"] == b"ExampleNet"  # the positive control: the reply did arrive
    assert json.loads(states[f"{BASE}/wifi_network/attr"]) == {"networks": out["wifi"]["networks"]}
    published = b"".join(states.values()).decode()
    texts = [published, out["sent"], out["configs"], out["notices"], out["state"], out["garden"], json.dumps(out["wifi"]),
             caplog.text, *(rec.getMessage() for rec in caplog.records)]
    for text in texts:
        assert MARK not in text and "192.0.2." not in text


def test_the_relay_recording_masks_a_wifi_list_reply(tmp_path):
    rec = relay.Recorder(tmp_path, did=lambda: DID)
    rec.record("to_mower", f"/ctrl/{DID}/", json.dumps({"id": 9, "method": "action", "params": {
        "siid": 2, "aiid": 50, "in": [NET_READ]}}).encode())
    d = {"current": "ExampleNet", "list": [{"ssid": "ExampleNet", "secret": MARK, "ip": "192.0.2.7", "rssi": -48}]}
    for reply in (d, json.dumps(d)):
        rec.record("from_mower", f"/recv/{DID}/uid-placeholder-77/m/eu/", json.dumps(
            {"id": 9, "data": {"id": 9, "result": {"code": 0, "out": [{"r": 0, "d": reply}]}}}).encode())
    files = "".join(p.read_text() for p in (tmp_path / "relay").glob("*.jsonl"))
    assert files.count("<masked>") == 6  # three keys of each of the two replies, masked by name
    for text in (files, json.dumps(list(rec.recent))):
        assert MARK not in text and "192.0.2." not in text and "-48" in text
