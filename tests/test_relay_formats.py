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
