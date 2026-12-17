"""Home Assistant commands: payloads parse into fixed values or are refused; nothing is sent while an option is off."""
import json
import asyncio
import logging

import pytest
from helpers import DID, FakeBroker, FakeMower, settle

from mower_local import discovery
from mower_local.commands import Commands, Refused
from mower_local.robot import Robot

BASE = f"mower_local/{DID}"
T = discovery.COMMAND_TOPIC


def loaded(**options):
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, **options)
        await r.read_map()
        await r.read_info()
        return r, b
    return asyncio.run(go())


def test_parse():
    c = Commands(loaded()[0])
    assert c.parse(f"{BASE}/mower/start", b"") == ("command", "start", None)
    assert c.parse(f"{BASE}/command/find", b"PRESS") == ("command", "find", None)
    assert c.parse(T, b'{"action":"mow_zones","zones":[2]}') == ("command", "mow_zones", [2])
    assert c.parse(f"{BASE}/set/set_rain", b"OFF") == ("write", "WRP", {"value": 0, "time": 6, "sen": 1})
    assert c.parse(f"{BASE}/set/set_rain_delay", b"3.0") == ("write", "WRP", {"value": 1, "time": 3, "sen": 1})
    assert c.parse(f"{BASE}/set/set_frost", b"ON") == ("write", "FDP", {"value": 1})
    assert c.parse(f"{BASE}/set/set_voice_special_status", b"ON") == ("write", "VOICE", {"value": [1, 1, 1, 1]})
    assert c.parse(f"{BASE}/set/set_voice_regular", b"OFF") == ("write", "VOICE", {"value": [0, 1, 0, 1]})
    assert c.parse(f"{BASE}/set/set_dnd", b"OFF") == ("write", "DND", {"value": 0, "time": [1260, 420]})
    assert c.parse(f"{BASE}/set/set_dnd_window", b"21:00-07:00") == ("write", "DND", {"value": 1, "time": [1260, 420]})
    assert c.parse("mower_local/other/mower/start", b"") is None
    assert c.parse(f"{BASE}/battery/state", b"100") is None


@pytest.mark.parametrize("topic,payload", [
    (T, b"start"), (T, b"[]"), (T, b'{"action":"remap"}'), (T, b'{"action":"start","zones":[1]}'),
    (T, b'{"action":"mow_zones"}'), (T, b'{"action":"mow_zones","zones":[]}'), (T, b'{"action":"mow_zones","zones":[9]}'),
    (T, b'{"action":"mow_zones","zones":[1,1]}'), (T, b'{"action":"mow_zones","zones":["1"]}'),
    (T, b'{"action":"mow_zones","zones":[true]}'), (T, b"{" * 5000),
    (f"{BASE}/set/set_rain", b"on"), (f"{BASE}/set/set_rain_delay", b"1.5"), (f"{BASE}/set/set_rain_delay", b"nan"),
    (f"{BASE}/set/set_dnd_window", b"25:00-01:00"), (f"{BASE}/set/set_wifi", b"10"),
    (f"{BASE}/set/set_volume", b"loud"), (f"{BASE}/set/set_cutting_height", b"5.2"),
    (f"{BASE}/set/set_obstacle_height", b"12"), (f"{BASE}/set/set_navigation_path", b"fast"),
    (T, b'{"action":"write","key":"PRE","d":[]}'), (T, b'{"action":"set_preference","field":"colour","value":1}'),
    (T, b'{"action":"set_preference","field":"cutting_height","value":45,"zone":9}'),
    (T, b'{"action":"switch_map","map_id":0}'), (T, b'{"action":"clear_error"}'),
    (T, b'{"action":"mow_edges","edges":[[9,0]]}'), (T, b'{"action":"set_nogo","shape":"star","points":[]}'),
    (T, b'{"action":"set_nogo","shape":"line","points":[[0,0]]}'),
    (T, b'{"action":"set_nogo","shape":"circle","points":[[0,0]],"radius":5}'),
    (T, b'{"action":"delete_item","id":1,"type":"map"}'), (T, b'{"action":"delete_map","idx":0}'),
    (T, b'{"action":"restore_map","idx":0}'), (T, b'{"action":"rename_zone","zone":1,"name":""}'),
    (T, b'{"action":"merge_zones","zones":[1]}'), (T, b'{"action":"reset_consumable","name":"wheels"}'),
    (T, b'{"action":"mow_zones","zones":[1],"extra":1}'),
])
def test_refused(topic, payload):
    with pytest.raises(Refused):
        Commands(loaded()[0]).parse(topic, payload)


def test_the_last_zone_cannot_be_deleted():
    r = loaded()[0]
    c = Commands(r)
    assert c.parse(T, b'{"action":"delete_item","id":1,"type":"zone"}') == ("edit", 218, {"id": 1, "type": 0})
    r.garden = {**r.garden, "zones": r.garden["zones"][:1]}
    with pytest.raises(Refused, match="last zone"):
        c.parse(T, json.dumps({"action": "delete_item", "id": r.garden["zones"][0]["id"], "type": "zone"}).encode())


def test_zone_mowing_needs_a_map_and_writes_need_settings():
    c = Commands(Robot(FakeBroker()))
    with pytest.raises(Refused):
        c.parse(T, b'{"action":"mow_zones","zones":[1]}')
    with pytest.raises(Refused):
        c.parse(f"{BASE}/set/set_dnd", b"ON")


def test_with_options_off_a_command_is_logged_and_not_sent(caplog):
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b)
        c = Commands(r)
        c.handle(T, b'{"action":"start"}')
        c.handle(f"{BASE}/set/set_frost", b"OFF")
        c.handle(T, b'{"action":"nope"}')
        await settle()
        return b
    with caplog.at_level(logging.INFO):
        b = asyncio.run(go())
    assert b.sent == []
    assert "command start from Home Assistant" in caplog.text and "write FDP from Home Assistant" in caplog.text
    assert caplog.text.count("Denied") == 2 and "refused: unknown action" in caplog.text


def test_with_commands_on_the_answer_is_logged(caplog):
    async def go():
        b = FakeBroker()
        FakeMower(b)
        c = Commands(Robot(b, commands=True))
        c.handle(f"{BASE}/mower/dock", b"")
        await settle()
        return b
    with caplog.at_level(logging.INFO):
        b = asyncio.run(go())
    assert [m["params"]["aiid"] for _, m in b.sent] == [3]
    assert "command dock: mower answered" in caplog.text


def test_a_plan_written_back_from_its_attributes_is_the_same_plan():
    """What a dashboard does to add or delete one run: the Schedules sensor's tasks, sent back one day each."""
    from mower_local import settings
    frames = [(1, 1, 540, [1, 2]), (3, 2, 1439, [1, 0, 2, 1]), (4, 0, 600, []), (4, 0, 0, [])]
    blob = b"".join(settings.encode_task(*f) for f in frames)
    tasks = settings._tasks(blob)
    back = [{"days": [t["day"]], "start": t["start"], "mode": t["type"], **{k: t[k] for k in ("zones", "edges") if k in t}} for t in tasks]
    c = Commands(loaded(commands=True, settings_write=True, schedule_edit=True)[0])
    kind, name, arg = c.parse(T, json.dumps({"action": "set_schedule_tasks", "slot": 1, "tasks": back}).encode())
    assert (kind, name, arg["slot"]) == ("call", "set_schedule_tasks", 0) and arg["frames"] == frames
    assert b"".join(settings.encode_task(*f) for f in arg["frames"]) == blob
    assert settings._tasks(blob + b"\x00") is None and settings._tasks(blob[:-1]) is None and settings._tasks(b"") == []
