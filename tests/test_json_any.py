"""The JSON task and read actions: any allowlisted opcode or read key, the answer on the Device code event."""
import asyncio
import json

from helpers import FakeBroker, FakeMower, settle

from mower_local import discovery
from mower_local.commands import Commands, Refused
from mower_local.robot import Robot

import pytest


def run(payload, **options):
    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, **options)
        await r.read_info()
        b.sent.clear()
        Commands(r).handle(discovery.COMMAND_TOPIC, json.dumps(payload).encode())
        await settle(2000)
        items = [m["params"]["in"][0] for _, m in b.sent if m["method"] == "action" and m["params"]["in"]]
        return items, [n for n in r.notices if n["event_type"] == "reply"]
    return asyncio.run(asyncio.wait_for(go(), 10))


def test_a_task_goes_out_as_listed_and_its_answer_is_an_event():
    sent, replies = run({"action": "task", "o": 6}, commands=True)
    assert sent == [{"m": "a", "p": 1, "o": 6}]
    assert replies and replies[0]["task"] == 6 and "r" in replies[0]


def test_a_family_task_needs_its_family():
    assert run({"action": "task", "o": 207, "d": {"idx": 1}}, commands=True, settings_write=True)[0] == []
    sent, _ = run({"action": "task", "o": 207, "d": {"idx": 1}}, map_manage=True)
    assert sent == [{"m": "a", "p": 0, "o": 207, "d": {"idx": 1}}]


def test_a_read_answers_on_the_event_and_private_reads_drop_their_data():
    sent, replies = run({"action": "read", "key": "CFG"}, commands=True)
    assert sent == [{"m": "g", "t": "CFG"}] and "d" not in replies[0]  # CFG holds VER, REC: shape only
    assert replies[0]["shape"]["type"] == "object"
    _, replies = run({"action": "read", "key": "DEV"}, commands=True)
    assert replies[0]["read"] == "DEV" and "d" not in replies[0]  # serial and MAC stay in the add-on


def test_dedicated_flows_and_unknown_keys_are_refused():
    c = Commands(Robot(FakeBroker()))
    for bad in ({"action": "task", "o": 215}, {"action": "task", "o": 10}, {"action": "task", "o": 204},
                {"action": "task", "o": 8}, {"action": "task", "o": "6"}, {"action": "task", "o": 6, "via": "wifi"}, {"action": "read", "key": "XYZ"},
                {"action": "task", "o": 6, "p": 1}):
        with pytest.raises(Refused):
            c.parse(discovery.COMMAND_TOPIC, json.dumps(bad).encode())


def test_bluetooth_only_tasks_and_via_ble_need_the_link():
    sent, replies = run({"action": "task", "o": 203}, map_manage=True)
    assert sent == [] and replies == []  # no link: nothing over MQTT either
    sent, _ = run({"action": "read", "key": "CFG", "via": "ble"}, commands=True)
    assert sent == []


def test_via_ble_goes_through_the_link_with_the_bluetooth_guard():
    class FakeLink:
        def __init__(self):
            self.items = []

        async def request(self, item):
            from mower_local.guard import check_ble
            self.items.append(check_ble(item, {"ble", "map_manage", "commands", "remote_control"}))
            return None if item["m"] == "r" else (0, {"ok": 1})

    async def go():
        b = FakeBroker()
        FakeMower(b)
        r = Robot(b, map_manage=True, commands=True)
        r.ble = FakeLink()
        c = Commands(r)
        for msg in ({"action": "task", "o": 203}, {"action": "read", "key": "CFG", "via": "ble"},
                    {"action": "joystick", "v": 45, "w": -10}, {"action": "joystick", "v": 0, "w": 0}):
            c.handle(discovery.COMMAND_TOPIC, json.dumps(msg).encode())
            await settle(500)
        return r.ble.items, b.sent
    items, mqtt = asyncio.run(asyncio.wait_for(go(), 10))
    assert items == [{"m": "a", "p": 0, "o": 203}, {"m": "g", "t": "CFG"},
                     {"m": "r", "d": [45, 0, 246, 255, 0]}, {"m": "r", "d": [0, 0, 0, 0, 0]}]
    assert not any(m["method"] == "action" and m["params"]["in"] for _, m in mqtt)
