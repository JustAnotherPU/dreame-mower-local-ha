"""The add-on's Bluetooth link server, against a fake integration over a real loopback socket."""
import asyncio
import json

import pytest

from mower_local import ble
from mower_local.ble_link import BleLink, LinkDown
from mower_local.guard import Denied

TOKEN = "example-token-123"


async def _pair(opened=("ble",), token=TOKEN):
    link = BleLink(TOKEN, lambda: "-123456789", opened)
    await link.start(0)
    port = link.server.sockets[0].getsockname()[1]
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(json.dumps({"hello": token, "version": 1}).encode() + b"\n")
    return link, r, w


async def _line(r):
    return json.loads(await asyncio.wait_for(r.readline(), 2))


def test_a_wrong_token_is_closed_and_a_right_one_welcomed():
    async def go():
        link, r, w = await _pair(token="wrong")
        assert await asyncio.wait_for(r.readline(), 2) == b""
        link2, r2, w2 = await _pair()
        assert await _line(r2) == {"welcome": "-123456789"}
        for x in (w, w2):
            x.close()
        link.server.close()
        link2.server.close()
    asyncio.run(go())


def test_a_read_connects_writes_the_frame_and_returns_the_reply():
    async def go():
        link, r, w = await _pair()
        await _line(r)
        task = asyncio.create_task(link.request({"m": "g", "t": "DEV"}))
        assert await _line(r) == {"connect": True}
        w.write(json.dumps({"link": "up", "mtu": 247}).encode() + b"\n")
        op = await _line(r)
        assert op["write"] == 3 and op["response"] is True
        raw = bytes.fromhex(op["data"])
        body = json.loads(ble.unframe(raw))
        assert body == {"m": "g", "t": "DEV", "q": 0}
        # the mower answers with a lone 0x00, the add-on reads the characteristic, the value is the reply
        w.write(json.dumps({"notify": 3, "data": "00"}).encode() + b"\n")
        rd = await _line(r)
        assert rd["read"] == 3
        reply = json.dumps({"m": "r", "q": 0, "r": 0, "d": {"fw": "x"}}).encode()
        w.write(json.dumps({"read": 3, "data": reply.hex()}).encode() + b"\n")
        assert await asyncio.wait_for(task, 3) == (0, {"fw": "x"})
        w.close()
        link.server.close()
    asyncio.run(go())


def test_denied_items_never_reach_the_socket_and_link_down_fails_the_request():
    async def go():
        link, r, w = await _pair()
        await _line(r)
        with pytest.raises(Denied):
            await link.request({"m": "a", "p": 0, "o": 14, "d": {"type": "switch", "ssid": "ExampleNet"}})
        task = asyncio.create_task(link.request({"m": "g", "t": "CFG"}))
        assert await _line(r) == {"connect": True}
        w.write(json.dumps({"link": "down", "why": "out of range"}).encode() + b"\n")
        w.write(json.dumps({"link": "up", "mtu": 64}).encode() + b"\n")
        await _line(r)  # the write
        w.write(json.dumps({"link": "down", "why": "lost"}).encode() + b"\n")
        with pytest.raises(LinkDown):
            await asyncio.wait_for(task, 3)
        w.close()
        link.server.close()
    asyncio.run(go())


def test_bad_lines_and_values_are_ignored():
    async def go():
        link, r, w = await _pair()
        await _line(r)
        link._wanted = True  # as after a request
        w.write(b"not json\n" + json.dumps({"notify": 3, "data": "zz"}).encode() + b"\n")
        w.write(json.dumps({"link": "up", "mtu": 64}).encode() + b"\n")
        await asyncio.sleep(0.1)
        assert link.up
        w.close()
        link.server.close()
    asyncio.run(go())


def test_joystick_needs_the_link_up_and_the_dead_man_stops_the_mower():
    async def go():
        link, r, w = await _pair(opened=("ble", "remote_control", "commands"))
        await _line(r)
        joy = {"m": "r", "d": [45, 0, 0, 0, 0]}
        with pytest.raises(LinkDown):
            await link.request(joy)  # not up: refused, no connect
        w.write(json.dumps({"link": "up", "mtu": 64}).encode() + b"\n")  # unsolicited: ignored
        await asyncio.sleep(0.05)
        assert not link.up
        t = asyncio.create_task(link.request({"m": "g", "t": "CFG"}))
        assert await _line(r) == {"connect": True}
        w.write(json.dumps({"link": "up", "mtu": 64}).encode() + b"\n")
        await _line(r)
        t.cancel()
        await link.request(joy)
        first = json.loads(ble.unframe(bytes.fromhex((await _line(r))["data"])))
        zero = json.loads(ble.unframe(bytes.fromhex((await asyncio.wait_for(_line(r), 1))["data"])))
        assert first == joy and zero == {"m": "r", "d": [0, 0, 0, 0, 0]}
        w.close()
        link.server.close()
    asyncio.run(go())


def test_an_over_long_line_closes_the_integration_cleanly():
    async def go():
        link, r, w = await _pair()
        await _line(r)
        w.write(b"x" * 20000 + b"\n")
        assert await asyncio.wait_for(r.read(), 2) == b""
        link.server.close()
    asyncio.run(go())


def test_without_notifications_the_add_on_reads_after_the_write():
    async def go():
        link, r, w = await _pair()
        await _line(r)
        task = asyncio.create_task(link.request({"m": "g", "t": "CFG"}))
        assert await _line(r) == {"connect": True}
        w.write(json.dumps({"link": "up", "mtu": 64, "notify": [1]}).encode() + b"\n")
        op = await _line(r)
        q = json.loads(ble.unframe(bytes.fromhex(op["data"])))["q"]
        rd = await _line(r)
        assert rd["read"] == op["write"]
        reply = ble.frame(json.dumps({"m": "r", "q": q, "r": 0, "d": {"VOL": 5}}).encode())
        w.write(json.dumps({"read": rd["read"], "data": reply.hex()}).encode() + b"\n")
        assert await asyncio.wait_for(task, 3) == (0, {"VOL": 5})
        w.close()
        link.server.close()
    asyncio.run(go())
