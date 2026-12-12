"""Frames the vendor app was recorded sending over relay mode (11 Dec), pinned against what the add-on builds.

Each expected frame is written out by hand from the recorded shape, with synthetic values (no DID, no garden data),
and the add-on is driven through its real Home Assistant entry points. If one of these fails, the add-on no longer
sends what the app sends. Only rows with no other exact pin are here; see docs/FEATURES.md (class 2).
"""
import asyncio
import json

from helpers import FakeBroker, FakeMower, settle, DID

from mower_local import discovery
from mower_local.commands import Commands
from mower_local.robot import Robot

BASE = f"mower_local/{DID}"


def drive(topic, payload, **options):
    """The 2:50 items the add-on sent for one Home Assistant message, after the reads it needs first."""
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, **options)
        await r.read_info()
        await r.read_map()
        await r._read_poll()
        b.sent.clear()
        Commands(r).handle(topic, payload)
        await settle(2000)
        out = []
        for _, m in b.sent:
            p = m["params"]
            if m["method"] == "action" and (p["siid"], p["aiid"]) == (2, 50) and p["in"][0]["m"] in ("s", "a"):
                assert len(p["in"]) == 1
                out.append(p["in"][0])
        return out
    return asyncio.run(asyncio.wait_for(go(), 10))


def test_rename_map_is_the_apps_210_outside_edit_mode():
    # recorded: {"m": "a", "o": 210, "p": 0, "d": {"name": <name>, "idx": <map>}}, no 204/201 around it
    sent = drive(discovery.COMMAND_TOPIC, json.dumps({"action": "rename_map", "name": "Map1"}).encode(),
                 map_edit=True)
    assert sent == [{"m": "a", "o": 210, "p": 0, "d": {"name": "Map1", "idx": 0}}]


def test_rename_zone_is_the_apps_219_between_204_and_201():
    # recorded: 204 with p 0, then {"m": "a", "o": 219, "p": 0, "d": {"name", "region"}}, then 201 with p 1
    sent = drive(discovery.COMMAND_TOPIC, json.dumps({"action": "rename_zone", "zone": 1, "name": "Zone1"}).encode(),
                 map_edit=True)
    assert sent == [{"m": "a", "o": 204, "p": 0},
                    {"m": "a", "o": 219, "p": 0, "d": {"name": "Zone1", "region": 1}},
                    {"m": "a", "o": 201, "p": 1}]


def test_charging_window_times_are_the_apps_bat_charging_write():
    # recorded: {"m": "s", "t": "BAT", "d": {"type": "charging", "value": [on, start, end]}}, minutes after midnight;
    # the fake mower's window is off, so the add-on keeps it off and moves only the times
    sent = drive(f"{BASE}/set/set_charging_window_time", b"23:00-05:00", settings_write=True)
    assert sent == [{"m": "s", "t": "BAT", "d": {"type": "charging", "value": [0, 1380, 300]}}]


def test_message_switches_are_the_apps_msg_alert_write():
    # recorded 12 Dec: {"m": "s", "t": "MSG_ALERT", "d": {"value": [1, 1, 0, 1]}} with Task messages turned off, the
    # whole record [anomaly, error, task, consumables]; the fake mower's record is [1, 1, 0, 1]
    sent = drive(f"{BASE}/set/set_messages_task", b"ON", settings_write=True)
    assert sent == [{"m": "s", "t": "MSG_ALERT", "d": {"value": [1, 1, 1, 1]}}]
    sent = drive(f"{BASE}/set/set_messages_anomaly", b"OFF", settings_write=True)
    assert sent == [{"m": "s", "t": "MSG_ALERT", "d": {"value": [0, 1, 0, 1]}}]


def test_time_sync_is_the_apps_time_write_with_this_hosts_clock():
    # recorded 12 Dec: {"m": "s", "t": "TIME", "d": {"time": <unix s>, "tz": "Europe/Paris"}}; the mower answers
    # with its own clock. The button keeps the mower's zone, the JSON action takes a zone; time is never the caller's
    sent = drive(f"{BASE}/set/sync_clock", b"PRESS", settings_write=True, clock=lambda: 1_797_073_246.7)
    assert sent == [{"m": "s", "t": "TIME", "d": {"tz": "Zone/Placeholder", "time": 1_797_073_246}}]
    sent = drive(discovery.COMMAND_TOPIC, json.dumps({"action": "set_time_zone", "tz": "Europe/Paris"}).encode(),
                 settings_write=True, clock=lambda: 1_797_073_246.0)
    assert sent == [{"m": "s", "t": "TIME", "d": {"tz": "Europe/Paris", "time": 1_797_073_246}}]
    for bad in ({"action": "set_time_zone", "tz": "../x"}, {"action": "write", "key": "TIME",
                                                           "d": {"tz": "Europe/Paris", "time": 1}}):
        assert drive(discovery.COMMAND_TOPIC, json.dumps(bad).encode(), settings_write=True) == []
