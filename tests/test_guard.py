"""Deny by default. With both options off the code can only read; with them on it can also send exactly the commands
and writes on the allowlist, and nothing else. The first tests enumerate what the code really emits (a fake mower
answers every read, then every command and write entry point is driven); the rest probe the guard directly."""
import ast
import asyncio
import inspect
import json
from pathlib import Path

import pytest
from helpers import DID, FakeBroker, FakeMower, settle

from mower_local import discovery, guard, settings, tables
from mower_local.commands import Commands
from mower_local.config import Config
from mower_local.guard import Denied, check_ctrl, check_result
from mower_local.robot import Robot

PKG = Path(guard.__file__).parent
BASE = f"mower_local/{DID}"
ON = {"commands": True, "settings_write": True}


def kind(envelope):
    """A short name for one /ctrl/ envelope: what it does, not its ids."""
    if envelope["method"] == "get_properties":
        return "read:properties"
    p = envelope["params"]
    if (p["siid"], p["aiid"]) != (2, 50):
        return f"action:{p['siid']}:{p['aiid']}"
    item = p["in"][0]
    return {"g": f"read:{item.get('t')}", "s": f"write:{item.get('t')}", "a": f"task:{item.get('o')}"}[item["m"]]


def j(**msg):
    return discovery.COMMAND_TOPIC, json.dumps(msg).encode()


# Every command, write and edit entry point the HA side has: (topic, payload).
COMMAND_POINTS = [
    (f"{BASE}/mower/start", b""), (f"{BASE}/mower/pause", b""), (f"{BASE}/mower/dock", b""),
    (f"{BASE}/command/stop", b"PRESS"), (f"{BASE}/command/find", b"PRESS"), (f"{BASE}/command/resume", b"PRESS"),
    (f"{BASE}/command/stop_returning", b"PRESS"), (f"{BASE}/command/clear_error", b"PRESS"),
    (f"{BASE}/command/mow_despite_rain", b"PRESS"),  # refused: the fake's rain hold is over
    j(action="start"), j(action="pause"), j(action="dock"), j(action="stop"), j(action="find"), j(action="resume"),
    j(action="stop_returning"), j(action="mow_zones", zones=[2, 1]), j(action="mow_edges", edges=[[1, 0], [2, 1]]),
    j(action="mow_spots", spots=[3]), j(action="go_to_point", points=[1]), j(action="switch_map", map_id=1),
    j(action="clear_error", code=56), (f"{BASE}/command/make_3d_map", b"PRESS"), j(action="make_3d_map", map_id=1),
    (f"{BASE}/command/relocate", b"PRESS"), j(action="relocate"),
]
WRITE_POINTS = [(f"{BASE}/set/{k}", v) for k, v in (
    ("set_rain", b"OFF"), ("set_rain_delay", b"12"), ("set_frost", b"OFF"), ("set_dnd", b"OFF"),
    ("set_dnd_window", b"22:00-06:30"), ("set_lift_alarm", b"OFF"), ("set_child_lock", b"ON"),
    ("set_path_avoidance", b"OFF"), ("set_navigation_path", b"varied"), ("set_auto_recharge", b"OFF"),
    ("set_ai_obstacle_photos", b"ON"),
    ("set_low_speed", b"ON"), ("set_low_speed_window", b"21:00-06:00"), ("set_lights", b"ON"), ("set_volume", b"30"), ("set_voice_errors", b"OFF"),
    ("set_charging_window", b"ON"), ("set_charging_window_time", b"23:00-05:00"), ("set_continue_from_stop", b"OFF"),
    ("set_schedule_1", b"OFF"), ("set_schedule_2", b"ON"), ("set_cutting_height", b"6.5"),
    ("set_mowing_mode", b"standard"), ("set_direction", b"chequerboard"), ("set_direction_angle", b"45"),
    ("set_edge_mowing", b"OFF"), ("set_obstacle_avoidance", b"ON"), ("set_obstacle_height", b"10"),
    ("set_obstacle_distance", b"15"), ("set_edge_obstacle_avoidance", b"OFF"), ("set_safe_edge", b"ON"),
    ("set_turning", b"lawn care"), ("reset_blades", b"PRESS"), ("reset_brush", b"PRESS"),
    ("reset_maintenance", b"PRESS"), ("set_recharge_at", b"20"), ("set_resume_at", b"90"),
    ("set_resume_after_charging", b"OFF"), ("set_text_language", b"French"), ("set_voice_language", b"English"),
    ("set_messages_task", b"ON"), ("sync_clock", b"PRESS"))] + [
    j(action="write", key="VOICE", d={"value": [1, 0, 1, 1]}), j(action="write", key="PREP", d={"idx": 0, "value": 0}),
    j(action="set_preference", field="cutting_height", value=40, zone=2), j(action="set_schedule", slot=1, on=True),
    j(action="reset_consumable", name="blades"), j(action="set_power", recharge=25, resume=95, resume_after=1),
    j(action="set_schedule_start", slot=1, task=2, start="10:30"), j(action="set_time_zone", tz="Europe/Paris"),
]
EDIT_POINTS = [
    j(action="rename_map", name="Back garden"), j(action="set_nogo", shape="rectangle", points=[[0, 0], [1000, 0],
                                                                                                 [1000, 900], [0, 900]]),
    j(action="set_nogo", shape="line", points=[[0, 0], [500, 500]]),
    j(action="set_nogo", shape="circle", points=[[2000, 2000]], radius=750),
    j(action="set_spot_area", points=[[0, 0], [10, 0], [10, 10], [0, 10]]), j(action="delete_item", id=7, type="nogo"),
    j(action="rename_zone", zone=1, name="Front"), j(action="split_zone", zone=2, start=[0, 0], end=[100, 100]),
    j(action="merge_zones", zones=[1, 2]), j(action="set_maintenance_point", point=[500, 500], heading=90),
    j(action="set_ignore_area", points=[[0, 0], [10, 0], [10, 10], [0, 10]]),
]
ENTRY_POINTS = COMMAND_POINTS + WRITE_POINTS + EDIT_POINTS
READS = {"read:properties"} | {f"read:{k}" for k in ("DEV", "CFG", "MAPL", "MAPI", "MAPD", "DOCK", "MPOS", "PRE",
                                                       "SCHDIV3", "SCHDDV3", "CMS", "MIHIS", "RPET", "OBS", "PREI",
                                                       "RGBPSTA", "NET")}
COMMANDS = {"action:5:1", "action:5:4", "action:5:3", "action:5:2", "read:OBJ"} | {
    f"task:{o}" for o in (5, 9, 10, 11, 13, 19, 101, 102, 103, 109, 200)}
WRITES = {f"write:{k}" for k in ("WRP", "FDP", "DND", "LOW", "CLS", "PATH", "PROT", "STUN", "VOL", "VOICE", "LIT",
                                 "ATA", "BP", "BAT", "CMS", "PRE", "PREP", "SCHDSV3", "LANG", "AOP", "MSG_ALERT",
                                 "TIME")}
SCHEDULE_EDITS = {"write:SCHDIV3", "write:SCHDDV3"}
EDITS = {f"task:{o}" for o in (204, 201, 210, 222, 214, 215, 218, 219, 220, 221, 224, 234)}
EVERYTHING = {"commands": True, "settings_write": True, "map_edit": True, "schedule_edit": True}


def everything_emitted(schedule_v2=False, status=13, **options):
    """Run a poll against the fake mower, then drive every entry point. Returns the /ctrl/ envelopes sent."""
    async def go():
        b = FakeBroker()
        FakeMower(b, schedule_v2=schedule_v2, status=status)
        r = Robot(b, poll_delay=0, poll_interval=60, **options)
        r.on_schedule_backup = lambda index, text: None
        r._on_state(True)
        await settle(4000)
        assert r.garden is not None and r.settings and r.schedules is not None
        cmds = Commands(r)
        for topic, payload in ENTRY_POINTS:
            cmds.handle(topic, payload)
            await settle()
        await settle(20000)
        r._on_state(False)
        return [m for t, m in b.sent if t.startswith("/ctrl/")]
    return asyncio.run(asyncio.wait_for(go(), 20))


def test_options_off_the_code_only_reads():
    sent = everything_emitted()
    assert {kind(m) for m in sent} == READS  # every read path ran, and nothing else left


def test_while_a_task_runs_the_trail_is_the_only_other_read():
    sent = everything_emitted(status=1)
    assert {kind(m) for m in sent} == READS - {"read:MPOS"} | {"read:MITRC"}  # 1:4 pushes carry the position
    pages = [m["params"]["in"][0]["d"] for m in sent if kind(m) == "read:MITRC"]
    assert pages[:3] == [{"idx": 0, "size": 60}, {"idx": 60, "size": 60}, {"idx": 120, "size": 60}]


def test_older_schedule_keys_are_the_only_other_reads():
    v2 = (READS - {"read:SCHDDV3"}) | {"read:SCHDIV2", "read:SCHDDV2"}  # no V3 info, so no V3 chunk is asked
    assert {kind(m) for m in everything_emitted(schedule_v2=True)} == v2


def test_all_options_on_the_code_sends_exactly_the_allowlist():
    sent = everything_emitted(**EVERYTHING)
    got = {kind(m) for m in sent}
    assert got - {"read:SCHDIV3"} >= READS - {"read:SCHDIV3"}
    every = READS | COMMANDS | WRITES | EDITS | SCHEDULE_EDITS
    assert got == every, got ^ every
    tasks = {}
    for m in sent:
        if kind(m).startswith("task:"):
            tasks.setdefault(kind(m), []).append(m["params"]["in"][0])
    assert tasks["task:102"] == [{"m": "a", "p": 0, "o": 102, "d": {"region": [2, 1]}}]
    assert {"m": "a", "p": 1, "o": 9} in tasks["task:9"] and tasks["task:13"][0]["p"] == 2
    assert tasks["task:11"] == [{"m": "a", "p": 2, "o": 11, "d": {"fault": 56}}]  # the button: no code was active
    assert tasks["task:200"] == [{"m": "a", "p": 0, "o": 200, "d": {"idx": 0}}]
    assert tasks["task:10"][0] == {"m": "a", "p": 0, "o": 10, "d": {"idx": 0}}  # the button: the current map
    assert {"m": "a", "p": 0, "o": 215, "d": {"id": -1, "type": 3, "points": [[2.0, 2.0]], "radius": 0.75}} \
        in tasks["task:215"]
    assert len(tasks["task:204"]) + len(tasks["task:222"]) == len(tasks["task:201"]) == 10  # each edit in its own session
    assert tasks["task:222"] == [{"m": "a", "p": 0, "o": 222, "d": {"type": "clean_point"}}]  # the maintenance point
    writes = [m["params"]["in"][0] for m in sent if kind(m).startswith("write:")]
    assert {"m": "s", "t": "WRP", "d": {"value": 0, "time": 6, "sen": 1}} in writes
    assert {"m": "s", "t": "DND", "d": {"value": 1, "time": [1320, 390]}} in writes
    assert {"m": "s", "t": "ATA", "d": {"value": [0, 0, 0]}} in writes
    assert {"m": "s", "t": "CMS", "d": {"value": [0, 3000, 3600, -1]}} in writes
    assert {"m": "s", "t": "SCHDSV3", "d": {"i": 0, "v": 7, "s": [0, 1]}} in writes
    assert {"m": "s", "t": "MSG_ALERT", "d": {"value": [1, 1, 1, 1]}} in writes
    assert sorted(w["d"]["tz"] for w in writes if w["t"] == "TIME") == ["Europe/Paris", "Zone/Placeholder"]
    assert tasks["task:19"] == [{"m": "a", "p": 0, "o": 19}] * 2  # the button and the JSON action
    assert {"m": "s", "t": "BAT", "d": {"type": "power", "value": [20, 90, 0]}} in writes
    assert {"m": "s", "t": "BAT", "d": {"type": "power", "value": [25, 95, 1]}} in writes
    assert [w["d"] for w in writes if w["t"] == "LANG"] == [{"type": "text", "value": 3}, {"type": "voice", "value": 0}]
    assert all(len(w["d"]["d"].encode()) <= 50 for w in writes if w["t"] == "SCHDDV3")
    pre = [w["d"] for w in writes if w["t"] == "PRE"]
    assert [0, 0, 0, 1, 65] == pre[0][:5] and [0, 0, 2, 1, 40] == pre[-1][:5]
    assert all(m["params"]["in"] == [] for m in sent if kind(m).startswith("action:"))


def test_each_option_alone_opens_only_its_part():
    assert {kind(m) for m in everything_emitted(commands=True)} == READS | COMMANDS
    assert {kind(m) for m in everything_emitted(settings_write=True)} == READS | WRITES
    assert {kind(m) for m in everything_emitted(schedule_edit=True)} == READS  # needs settings_write as well
    assert {kind(m) for m in everything_emitted(settings_write=True, schedule_edit=True)} == \
        READS | WRITES | SCHEDULE_EDITS
    assert {kind(m) for m in everything_emitted(map_edit=True)} == READS | EDITS


def test_options_off_no_subscription_and_no_command_entity():
    cfg = Config()
    assert discovery.subscriptions(cfg, DID) == []
    configs = discovery.configs(cfg, DID)
    for payload in configs.values():
        if payload is not None:
            assert not any("command" in k for k in payload), payload["unique_id"]
    gated = [k for k, e in discovery.ENTITIES.items() if e[2] is not None or "needs" in e[3]]
    assert sum(p is None for p in configs.values()) == len(gated) > 30  # buttons, controls, unreported keys: removed


# ---------------------------------------------------------------- the guard itself

def test_poll_pairs_are_existing_pairs():
    assert set(tables.POLL) <= tables.EXISTING and tables.KEPT <= tables.EXISTING
    assert tables.SERIAL not in tables.KEPT


def test_every_existing_pair_reads_and_is_rebuilt():
    for s, p in sorted(tables.EXISTING):
        assert check_ctrl("get_properties", [{"siid": s, "piid": p}], DID) == [{"did": DID, "siid": s, "piid": p}]


def _settings(item, **options):
    return check_ctrl("action", {"siid": 2, "aiid": 50, "in": [item]}, DID, **options)


def _denied(method, params, **options):
    with pytest.raises(Denied):
        check_ctrl(method, params, DID, **options)


def _denied_item(item, **options):
    _denied("action", {"siid": 2, "aiid": 50, "in": [item]}, **options)


@pytest.mark.parametrize("key", [k for k, v in tables.READS.items() if v is None])
def test_reads_without_data(key):
    assert _settings({"m": "g", "t": key})["in"] == [{"m": "g", "t": key}]
    _denied_item({"m": "g", "t": key, "d": {}})


def test_reads_with_data_are_bounded():
    assert _settings({"m": "g", "t": "MAPI", "d": {"idx": 0}})["in"][0]["d"] == {"idx": 0}
    assert _settings({"m": "g", "t": "MAPD", "d": {"start": 4000, "size": 400}})["in"][0]["d"]["size"] == 400
    assert _settings({"m": "g", "t": "SCHDDV3", "d": {"s": 0, "l": 35, "v": 65535}})
    for bad in ({"m": "g", "t": "MAPI"}, {"m": "g", "t": "MAPI", "d": {"idx": 99}}, {"m": "g", "t": "MAPI", "d": {}},
                {"m": "g", "t": "MAPD", "d": {"start": 0, "size": 401}},
                {"m": "g", "t": "MAPD", "d": {"start": -1, "size": 4}},
                {"m": "g", "t": "MAPI", "d": {"idx": 0, "x": 1}}, {"m": "g", "t": "MAPI", "d": {"idx": True}},
                {"m": "g", "t": "PRE", "d": {"idx": 0}}, {"m": "g", "t": "SCHDDV3", "d": {"s": 0, "l": 101, "v": 1}}):
        _denied_item(bad, **ON)


@pytest.mark.parametrize("key", ["OBJ", "SCHDI", "SCHDC", "MAPO", "MITRC", "OBS", "PATHD", "WRP", "dev", "", None])
def test_other_read_keys_are_denied(key):
    _denied_item({"m": "g", "t": key}, **ON)


# OTA, and the Bluetooth-only opcodes: never over MQTT, whatever the options (ble.py carries those, when built)
NEVER = [0, 1, 2, 8, 14, 202, 203, 211, 212, 213, 226, 227, 228, 229, 230, 232, 255, 9999]
ALL_OPTIONS = {o: True for o in tables.OPTIONS}


@pytest.mark.parametrize("o", NEVER)
def test_other_task_opcodes_are_denied_with_every_option_on(o):
    assert o not in tables.TASKS
    for p in (0, 1, 2):
        _denied_item({"m": "a", "p": p, "o": o}, **ALL_OPTIONS)
        _denied_item({"m": "a", "p": p, "o": o, "d": {"idx": 0}}, **ALL_OPTIONS)


@pytest.mark.parametrize("o", [o for o, (_, option, _s) in tables.TASKS.items() if option in tables.FAMILIES])
def test_a_family_opcode_opens_only_with_its_own_option(o):
    p, option, spec = tables.TASKS[o]
    item = {"m": "a", "p": p, "o": o}
    if spec is not None:  # the first shape the spec accepts, built by hand per family below
        item["d"] = FAMILY_SAMPLES[o]
    _denied_item(item, **EVERYTHING)  # the four older options never open a family opcode
    _denied_item(item, **{f: True for f in tables.FAMILIES if f != option}, commands=True, settings_write=True)
    assert _settings(item, **{option: True})["in"] == [item]


FAMILY_SAMPLES = {205: {"idx": 0}, 207: {"idx": 1}, 208: {"idx": 0}, 209: {"idx": 0}, 110: {"region": [1, 2]},
                  225: {"id": 2}, 254: {"type": 0}, 17: {"id": 7}, 107: {"point": [1, 2]},
                  108: {"edge": [[1, 0]]}, 111: {"point": [3, 2]}, 112: {"edge": [4, 1]},
                  223: {"id": -1, "points": [1.25, -2.5, 0.5]}, 400: {"on": True}}


def test_family_writes_need_settings_write_and_their_family():
    for key, family in tables.WRITE_FAMILY.items():
        d = {"PIN": {"type": "forget"}, "LOCN": {"pos": [4.35, 50.85]}, "REC": {"value": 1, "sen": 1,
             "mode": [1, 1, 0, 0], "report": [1, 0]}, "CRUISED": {"idx": 0, "value": [-1, 3, 1, 2]},
             "AIOBS": {"id": 5, "type": "ignore"}, "CHECK": {"mode": -1}, "DBG": {"value": True},
             "ARM": {"value": 0}}[key]
        item = {"m": "s", "t": key, "d": d}
        _denied_item(item, **EVERYTHING)
        _denied_item(item, **{family: True})  # settings_write as well
        assert _settings(item, settings_write=True, **{family: True})["in"] == [item]
    for bad in ({"type": "auth", "value": 0}, {"type": "auth", "value": 10000}, {"type": "auth", "value": "1234"},
                {"type": "auth"}, {"type": "forget", "value": 1}, {"type": "reset"}):
        _denied_item({"m": "s", "t": "PIN", "d": bad}, settings_write=True, security=True)


def test_map_delete_backup_and_restore_open_only_with_map_manage():
    for o in (205, 206, 207, 208, 209):
        assert tables.TASKS[o][1] == "map_manage"
    src = "".join(f.read_text() for f in PKG.rglob("*.py"))
    for o in ("207", "208", "209"):
        assert f"o:{o}" not in src.replace(" ", "") and f'"o": {o}' not in src


@pytest.mark.parametrize("key", ["SCHDS", "MAPL", "MAPI", "MAPD", "OTA", "DEV", "CFG", "LANG", "PIN", "ARM", "CHECK",
                                 "AIOBS", "WINFO", "REC", "TIME", "wrp"])
def test_writes_of_other_keys_are_denied_with_every_option_on(key):
    _denied_item({"m": "s", "t": key, "d": {"value": 1}}, **EVERYTHING)


def test_records_are_checked_slot_by_slot():
    ok = [0, 0, 0, 1, 55, 2, 90, 1, 1, 1, 0, 1, 1, 10, 15, 0, 1, 2, 0, 1]
    assert _settings({"m": "s", "t": "PRE", "d": ok}, settings_write=True)["in"][0]["d"] == ok
    assert _settings({"m": "s", "t": "PRE", "d": ok[:16]}, settings_write=True)
    for slot, bad in ((4, 52), (4, 105), (13, 12), (14, 5), (6, 180), (0, 8), (3, 2), (19, 2)):
        _denied_item({"m": "s", "t": "PRE", "d": ok[:slot] + [bad] + ok[slot + 1:]}, **EVERYTHING)
    _denied_item({"m": "s", "t": "PRE", "d": ok[:15]}, **EVERYTHING)
    _denied_item({"m": "s", "t": "PRE", "d": {"value": ok}}, **EVERYTHING)
    assert _settings({"m": "s", "t": "CMS", "d": {"value": [0, 3000, 3600, -1]}}, settings_write=True)
    _denied_item({"m": "s", "t": "CMS", "d": {"value": [0, 1]}}, **EVERYTHING)
    assert _settings({"m": "s", "t": "ATA", "d": {"value": [1, 0, 0]}}, settings_write=True)
    _denied_item({"m": "s", "t": "ATA", "d": {"value": [2, 0, 0]}}, **EVERYTHING)
    assert _settings({"m": "s", "t": "BP", "d": {"on": False, "day": 3}}, settings_write=True)
    _denied_item({"m": "s", "t": "BP", "d": {"on": 0, "day": 3}}, **EVERYTHING)
    _denied_item({"m": "s", "t": "BAT", "d": {"type": "power", "value": [1, 0, 60]}}, **EVERYTHING)
    assert _settings({"m": "s", "t": "LIT", "d": {"value": 1, "time": [0, 1440], "light": [1, 0, 1, 1]}},
                     settings_write=True)
    _denied_item({"m": "s", "t": "VOL", "d": {"value": 101}}, **EVERYTHING)


def test_map_edits_need_their_own_option_and_exact_shapes():
    rect = {"m": "a", "p": 0, "o": 215, "d": {"id": -1, "type": 2, "points": [[0, 0], [1, 0], [1, 1], [0, 1]],
                                              "radius": 0}}
    _denied_item(rect, commands=True, settings_write=True)
    assert _settings(rect, map_edit=True)["in"] == [rect]
    for bad in ({"id": -1, "type": 2, "points": [[0, 0], [1, 0], [1, 1]]},
                {"id": -1, "type": 3, "points": [[0, 0]]},
                {"id": -1, "type": 1, "points": [[0, 0], [1, 0]], "radius": 1},
                {"id": -1, "type": 2, "points": [[0, 0], [1, 0], [1, 1], [0, 1]]},  # the app always sends radius
                {"id": -1, "type": 3, "points": [[0, 0]], "radius": 0.2},
                {"id": -1, "type": 4, "points": [[0, 0], [1, 0]]},
                {"id": -1, "type": 1, "points": [[0, 0], [float("nan"), 0]], "radius": 0},
                {"id": -1, "type": 1, "points": [[0, 0], [5000, 0]], "radius": 0}):
        _denied_item({**rect, "d": bad}, **EVERYTHING)
    _denied_item({"m": "a", "p": 0, "o": 218, "d": {"id": 3, "type": 2}}, **EVERYTHING)
    _denied_item({"m": "a", "p": 0, "o": 219, "d": {"region": 1, "name": "x" * 25}}, **EVERYTHING)
    _denied_item({"m": "a", "p": 0, "o": 219, "d": {"region": 1, "name": "a\nb"}}, **EVERYTHING)
    _denied_item({"m": "a", "p": 0, "o": 221, "d": {"ids": [1, 1]}}, **EVERYTHING)
    _denied_item({"m": "a", "p": 0, "o": 201}, **EVERYTHING)  # leaving edit mode goes with p 1
    _denied_item({"m": "a", "p": 0, "o": 200, "d": {"idx": 0}}, map_edit=True)  # switching map is a command


def test_allowed_writes_and_their_ranges():
    assert _settings({"m": "s", "t": "WRP", "d": {"value": 1, "time": 24, "sen": 2}}, settings_write=True)
    assert _settings({"m": "s", "t": "FDP", "d": {"value": 0}}, settings_write=True)
    assert _settings({"m": "s", "t": "DND", "d": {"value": 1, "time": [0, 1439]}}, settings_write=True)
    for bad in ({"value": 2, "time": 1, "sen": 0}, {"value": 1, "time": 25, "sen": 0}, {"value": 1, "time": 1},
                {"value": 1, "time": 1, "sen": 0, "x": 1}, {"value": True, "time": 1, "sen": 0}):
        _denied_item({"m": "s", "t": "WRP", "d": bad}, **ON)
    for bad in ({"value": 1, "time": [0, 1440]}, {"value": 1, "time": [0]}, {"value": 1, "time": "0-1"}):
        _denied_item({"m": "s", "t": "DND", "d": bad}, **ON)
    assert _settings({"m": "s", "t": "MSG_ALERT", "d": {"value": [1, 1, 0, 1]}}, settings_write=True)
    assert _settings({"m": "s", "t": "TIME", "d": {"tz": "Europe/Paris", "time": 1797073246}}, settings_write=True)
    for bad in ({"value": [1, 1, 1]}, {"value": [1, 1, 2, 1]}, {"value": [True, 1, 1, 1]}):
        _denied_item({"m": "s", "t": "MSG_ALERT", "d": bad}, **ON)
    for bad in ({"tz": "Europe/Paris"}, {"tz": "Europe/Paris", "time": 1}, {"tz": "a b", "time": 1797073246},
                {"tz": "../../x", "time": 1797073246}, {"tz": "Europe/Paris", "time": 1797073246.5}):
        _denied_item({"m": "s", "t": "TIME", "d": bad}, **ON)
    _denied_item({"m": "s", "t": "FDP", "d": {"value": 1}}, commands=True)  # the other option does not open it
    _denied_item({"m": "s", "t": "FDP", "d": {"value": 1}}, settings_write=1)  # only True turns it on


def test_commands_need_the_option_and_their_exact_shape():
    for aiid in (1, 2, 3, 4):
        _denied("action", {"siid": 5, "aiid": aiid, "in": []}, settings_write=True)
        assert check_ctrl("action", {"siid": 5, "aiid": aiid, "in": []}, DID, commands=True)["in"] == []
        _denied("action", {"siid": 5, "aiid": aiid, "in": [{"piid": 1, "value": 1}]}, **ON)
    zones = {"m": "a", "p": 0, "o": 102, "d": {"region": [1, 2]}}
    _denied_item(zones, settings_write=True)
    assert _settings(zones, commands=True)["in"] == [zones]
    for bad in ([], [0], [256], [1, 1], ["1"], list(range(1, 34)), [True]):
        _denied_item({**zones, "d": {"region": bad}}, **ON)
    _denied_item({**zones, "p": 1}, **ON)
    assert _settings({**zones, "d": {"region": [1], "need_bp": True}}, commands=True)
    _denied_item({**zones, "d": {"region": [1], "need_bp": 1}}, **ON)
    assert _settings({"m": "a", "p": 0, "o": 19}, commands=True)  # relocate, as the plugin builds it
    _denied_item({"m": "a", "p": 0, "o": 19}, settings_write=True)
    _denied_item({"m": "a", "p": 0, "o": 19, "d": {}}, **ON)
    _denied_item({"m": "a", "p": 0, "o": 9}, **ON)  # find goes with p 1
    _denied_item({"m": "a", "p": 1, "o": 9, "d": {}}, **ON)


def test_every_other_action_is_denied_even_with_both_options_on():
    for siid in range(0, 12):
        for aiid in range(0, 60):
            if (siid, aiid) not in [(2, 50), *tables.PLAIN_ACTIONS.values()]:
                _denied("action", {"siid": siid, "aiid": aiid, "in": []}, **ON)
                _denied("action", {"siid": siid, "aiid": aiid, "in": [{"m": "g", "t": "DEV"}]}, **ON)


@pytest.mark.parametrize("method", ["set_properties", "miIO.restore", "local.time", "dev_start", "vendor_lic",
                                    "get_properties ", "GET_PROPERTIES", "", None, 1])
def test_other_methods_are_denied(method):
    _denied(method, [{"siid": 2, "piid": 1}], **ON)
    _denied(method, {"siid": 2, "aiid": 50, "in": [{"m": "g", "t": "DEV"}]}, **ON)


def test_unknown_and_malformed_pairs_are_denied():
    _denied("get_properties", [{"siid": 1, "piid": 5}])  # the serial
    for s in range(0, 120):
        for p in (0, 5, 49, 56, 68, 99, 109, 1000):
            if (s, p) not in tables.EXISTING:
                _denied("get_properties", [{"siid": s, "piid": p}])
    _denied("get_properties", [{"siid": 2, "piid": 1}, {"siid": 9, "piid": 9}])  # one bad pair spoils the batch
    _denied("get_properties", [{"siid": True, "piid": 1}])
    _denied("get_properties", [{"siid": 2, "piid": 1, "value": 3}])
    _denied("get_properties", [])
    _denied("get_properties", [{"siid": 2, "piid": 1}] * (guard.BLOCK + 1))


def test_settings_action_shape_is_strict():
    _denied("action", {"siid": 2, "aiid": 50, "in": [{"m": "g", "t": "DEV"}, {"m": "g", "t": "CFG"}]}, **ON)
    _denied("action", {"siid": 2, "aiid": 50, "in": []}, **ON)
    _denied("action", {"siid": 2, "aiid": 50, "in": [{"m": "g", "t": "DEV"}], "piid": 1}, **ON)
    _denied("action", {"siid": 2.0, "aiid": 50, "in": [{"m": "g", "t": "DEV"}]}, **ON)
    _denied_item({"m": "G", "t": "DEV"}, **ON)
    _denied_item({"m": ["g"], "t": "DEV"}, **ON)
    with pytest.raises(Denied):
        check_ctrl("get_properties", [{"siid": 2, "piid": 1}], "")


def test_result_answers():
    assert check_result({"method": "local.time", "params": 1765380000}) == {"method": "local.time",
                                                                           "params": 1765380000}
    for bad in ({}, {"result": "ok"}, {"method": "local.time", "params": "1"}, {"method": "local.time"},
                {"method": "local.time", "params": True}, {"method": "local.time", "params": 1, "x": 1},
                {"method": "dev_start", "params": 1}, {"result": {"r": 0}}, None, []):
        with pytest.raises(Denied):
            check_result(bad)


def test_options_default_off_and_the_guard_reads_no_config():
    sig = inspect.signature(check_ctrl).parameters
    assert sig["commands"].default is False and sig["settings_write"].default is False
    assert "cfg" not in Path(guard.__file__).read_text().split('"""', 2)[2]


def test_only_two_functions_publish_to_the_mower():
    """send_to_robot is called from robot._send_ctrl and robot._send_result and nowhere else in the package."""
    callers = set()
    for path in PKG.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for fn in ast.walk(tree):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for node in ast.walk(fn):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                            and node.func.attr == "send_to_robot":
                        callers.add((path.name, fn.name))
    assert callers == {("robot.py", "_send_ctrl"), ("robot.py", "_send_result")}
    robot_src = (PKG / "robot.py").read_text()
    assert "check_ctrl(method, params, did, commands=self.commands, settings_write=self.settings_write,\n" \
           "                          map_edit=self.map_edit, schedule_edit=self.schedule_edit, relay=self.relay, " \
           "**self.families)" in robot_src
    assert "check_result(body, relay=self.relay)" in robot_src


def test_a_maintenance_point_waits_for_point_mode_and_stops_when_refused():
    async def go(point_mode):
        b = FakeBroker()
        m = FakeMower(b)
        m.point_mode = point_mode
        r = Robot(b, poll_delay=0, poll_interval=60, map_edit=True)
        r._on_state(True)
        await settle(4000)
        Commands(r).handle(*j(action="set_maintenance_point", point=[500, 500], heading=-90))
        await settle(20000)
        r._on_state(False)
        return [m["params"]["in"][0] for t, m in b.sent if t.startswith("/ctrl/") and kind(m).startswith("task:")]
    sent = asyncio.run(asyncio.wait_for(go(True), 20))
    assert [x["o"] for x in sent] == [222, 224, 201] and sent[1]["d"]["points"] == [0.5, 0.5, 1.5]  # -90 deg = 270
    assert [x["o"] for x in asyncio.run(asyncio.wait_for(go(False), 20))] == [222, 201]  # refused: no point sent


def test_a_maintenance_point_is_deleted_inside_point_mode():
    async def go(item):
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, poll_delay=0, poll_interval=60, map_edit=True)
        r._on_state(True)
        await settle(4000)
        Commands(r).handle(*j(action="delete_item", **item))
        await settle(20000)
        r._on_state(False)
        return [m["params"]["in"][0]["o"] for t, m in b.sent if t.startswith("/ctrl/") and kind(m).startswith("task:")]
    assert asyncio.run(asyncio.wait_for(go({"id": 1, "type": "point"}), 20)) == [222, 218, 201]
    assert asyncio.run(asyncio.wait_for(go({"id": 1, "type": "spot"}), 20)) == [204, 218, 201]


def test_a_voice_pack_is_downloaded_to_100_before_the_language_is_written():
    async def go(text):
        b = FakeBroker()
        m = FakeMower(b)
        m.cfg["LANG"] = [2, 0]
        r = Robot(b, poll_delay=0, poll_interval=60, settings_write=True)
        r._on_state(True)
        await settle(4000)
        await r.set_language("voice", settings.LANGUAGES.index(text))
        r._on_state(False)
        return [m["params"]["in"][0] for t, m in b.sent if t.startswith("/ctrl/")
                and kind(m) in ("task:16", "write:LANG")], m.cfg["LANG"]
    sent, lang = asyncio.run(asyncio.wait_for(go("French"), 20))
    assert sent == [{"m": "a", "p": 0, "o": 16, "d": {"url": "https://static.tsingting.tech/p2255/audio_ogg/FR.tar.gz",
                                                     "type": 0}},
                    {"m": "s", "t": "LANG", "d": {"type": "voice", "value": 3}}] and lang == [2, 3]
    sent, lang = asyncio.run(asyncio.wait_for(go("English"), 20))
    assert [x.get("o", x.get("t")) for x in sent] == ["LANG"] and lang == [2, 0]  # built in: no download


def test_a_voice_pack_that_never_moves_fails_fast_and_a_local_copy_is_offered(tmp_path):
    from mower_local import robot as robot_mod, voice
    from mower_local.robot import RobotError
    async def go(progress, source=None):
        b = FakeBroker()
        m = FakeMower(b)
        m.cfg["LANG"], m.voice_progress = [2, 0], progress
        r = Robot(b, poll_delay=0, poll_interval=60, settings_write=True)
        r.voice_source = source
        r._on_state(True)
        await settle(4000)
        try:
            await r.set_language("voice", 3)
            out = "written"
        except RobotError as e:
            out = str(e)
        r._on_state(False)
        return out, m.cfg["LANG"], [m2["params"]["in"][0]["d"]["url"] for t, m2 in b.sent
                                    if t.startswith("/ctrl/") and kind(m2) == "task:16"]
    out, lang, _ = asyncio.run(asyncio.wait_for(go((0,) * robot_mod.VOICE_STALL), 20))
    assert "0 %" in out and lang == [2, 0]  # stalled: no LANG write
    packs = voice.VoicePacks(tmp_path, "10.0.0.5", 19974)
    packs.file("p2255", "FR").parent.mkdir(parents=True)
    packs.file("p2255", "FR").write_bytes(b"\x1f\x8b pack")
    out, lang, urls = asyncio.run(asyncio.wait_for(go((10, 100), packs.url), 20))
    assert out == "written" and lang == [2, 3] and urls == ["http://10.0.0.5:19974/p2255/audio_ogg/FR.tar.gz"]


def test_the_voice_server_serves_only_known_packs_to_the_lan(tmp_path):
    from types import SimpleNamespace as NS
    from mower_local import voice
    packs = voice.VoicePacks(tmp_path, "10.0.0.5", 19974)
    packs.file("p2255", "FR").parent.mkdir(parents=True)
    packs.file("p2255", "FR").write_bytes(b"\x1f\x8b pack")
    def get(path, peer="10.0.0.9", method="GET"):
        return asyncio.run(packs.handle(NS(path=path, peer=peer, method=method)))[0]
    assert get("/p2255/audio_ogg/FR.tar.gz") == 200
    assert get("/p2255/audio_ogg/FR.tar.gz", peer="8.8.8.8") == 403
    assert get("/p2255/audio_ogg/FR.tar.gz", method="POST") == 405
    for bad in ("/p2255/audio_ogg/DE.tar.gz", "/p2255/audio_ogg/../FR.tar.gz", "/x/audio_ogg/FR.tar.gz", "/"):
        assert get(bad) == 404, bad
    assert asyncio.run(voice.VoicePacks(tmp_path).url("dreame.mower.g2540d", 3)).startswith("https://static.")


def test_the_voice_url_names_the_address_the_mower_reached(tmp_path):
    from mower_local import voice
    reached = ["10.0.4.8"]
    packs = voice.VoicePacks(tmp_path, lambda: reached[0], 19977)
    packs.file("p2255", "FR").parent.mkdir(parents=True)
    packs.file("p2255", "FR").write_bytes(b"\x1f\x8b pack")
    assert asyncio.run(packs.url("dreame.mower.g2540d", 3)) == "http://10.0.4.8:19977/p2255/audio_ogg/FR.tar.gz"
