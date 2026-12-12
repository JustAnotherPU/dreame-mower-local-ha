"""The companion integration's pure part (relay_core), without Home Assistant: validation of add-on lines, the joystick
tracking, the one frame it may write, the advert match and the hello/welcome handshake. The HA parts only compile."""
import asyncio
import json
import py_compile
import sys
from pathlib import Path

import pytest

from mower_local import ble

PKG = Path(__file__).resolve().parent.parent / "custom_components" / "mower_local_ble"
sys.path.insert(0, str(PKG))  # the package dir itself: importing the package would import homeassistant
import relay_core as rc  # noqa: E402

DID = "-123456789"  # synthetic, as in conftest


def w(n=3, data="c0000100c0", response=False, op=1, **extra):
    return json.dumps({"write": n, "data": data, "response": response, "op": op, **extra})


def test_every_file_compiles(tmp_path):
    files = sorted(PKG.rglob("*.py"))
    assert {f.name for f in files} == {"__init__.py", "config_flow.py", "relay_core.py"}
    for f in files:
        py_compile.compile(str(f), doraise=True, cfile=str(tmp_path / (f.name + "c")))


def test_relay_core_has_no_home_assistant_import():
    assert "homeassistant" not in PKG.joinpath("relay_core.py").read_text()


def test_uuids_match_the_add_on():
    assert [rc.char_uuid(n) for n in rc.CHARS] == [ble.characteristic(n) for n in range(1, 9)]
    assert rc.ADVERT_UUID == ble.ADVERT_SERVICE
    assert rc.KEEPALIVE == ble.KEEPALIVE


def test_zero_frame_is_computed_from_its_body():
    assert rc.ZERO_BODY == b'{"m":"r","d":[0,0,0,0,0]}'
    assert len(rc.ZERO_BODY) == 25  # so the length field is 00 19 (the brief's "00 1A" miscounts)
    assert rc.ZERO_FRAME == b"\xc0\x00\x19" + rc.ZERO_BODY + b"\xc0"
    assert rc.ZERO_FRAME == ble.frame(rc.ZERO_BODY)
    assert json.loads(ble.unframe(rc.ZERO_FRAME)) == {"m": "r", "d": [0, 0, 0, 0, 0]}


def test_valid_lines():
    assert rc.parse('{"connect": true}') == ("connect", True)
    assert rc.parse(b'{"connect": false}\n') == ("connect", False)
    assert rc.parse(w(n=8, data="C0ff", response=True, op="a1")) == ("write", 8, b"\xc0\xff", True, "a1")
    assert rc.parse(w(n=1, data="00" * 600)) == ("write", 1, b"\x00" * 600, False, 1)
    assert rc.parse('{"read": 5, "op": 7}') == ("read", 5, 7)


@pytest.mark.parametrize("raw", [
    "not json", "[1]", '"x"', "{}", '{"welcome": "x"}', '{"hello": "t", "version": 1}',
    '{"connect": 1}', '{"connect": "true"}', '{"connect": true, "x": 1}',
    w(n=0), w(n=9), w(n=True), w(n="3"), w(n=3.0), w(extra=1),
    w(data=""), w(data="c"), w(data="zz"), w(data="c0 00"), w(data="0x00"), w(data=None), w(data="00" * 601),
    w(response=1), w(response="false"), w(op=None), w(op=[1]), w(op=True),
    '{"read": 9, "op": 1}', '{"read": 3}', '{"read": 3, "op": 1, "data": "00"}',
    '{"notify": 1, "data": "00"}', '{"link": "up", "mtu": 23}',
])
def test_rejected_lines(raw):
    kind, reason = rc.parse(raw)
    assert kind is None and reason


def test_joystick_tracking():
    joy = rc.joystick_after(None, 4, ble.frame(b'{"m":"r","d":[80,0,0,0,1]}'))
    assert joy == 4
    assert rc.joystick_after(joy, 1, rc.KEEPALIVE) == 4  # keep-alive beside the stick
    assert rc.joystick_after(joy, 4, b'0,0,1]}\xc0') == 4  # continuation chunk
    assert rc.joystick_after(joy, 4, b"\xc0") == 4  # the frame's closing C0 alone in the last chunk
    assert rc.joystick_after(joy, 3, ble.request({"m": "s", "t": 3}, 1)) is None  # task 3 ends remote control
    assert rc.joystick_after(None, 3, ble.request({"m": "g", "t": 1}, 2)) is None
    assert rc.joystick_after(None, 2, b'"m":"r"') is None  # not a frame start


def test_chunks_fit_a_write_without_response():
    assert rc.chunks(rc.ZERO_FRAME, 23) == [rc.ZERO_FRAME[:20], rc.ZERO_FRAME[20:]]
    assert rc.chunks(rc.ZERO_FRAME, 0) == [rc.ZERO_FRAME[:20], rc.ZERO_FRAME[20:]]
    assert rc.chunks(rc.ZERO_FRAME, 247) == [rc.ZERO_FRAME]


def test_advert_match():
    uuid = rc.ADVERT_UUID
    assert rc.advert_matches({uuid: b"dreamebt-123456789-tail"}, DID)
    assert rc.advert_matches({uuid: bytearray(b"dreamebt-123456789-")}, DID)
    assert not rc.advert_matches({uuid: b"dreamebt-1234567890-tail"}, DID)  # longer DID with the same prefix
    assert not rc.advert_matches({uuid: b"dreamebt-12345678-tail"}, DID)
    assert not rc.advert_matches({"0000fe99-0000-1000-8000-00805f9b34fb": b"dreamebt-123456789-"}, DID)
    assert not rc.advert_matches({uuid: "dreamebt-123456789-"}, DID)
    assert not rc.advert_matches(None, DID)


def test_line_is_one_compact_json_object():
    assert rc.line({"notify": 2, "data": "c0"}) == b'{"notify":2,"data":"c0"}\n'


def run_handshake(answer, token="tok", timeout=2):
    """Handshake against a throwaway local server; answer(line) -> bytes to send back, or None to close."""
    seen = []

    async def main():
        async def serve(reader, writer):
            got = await reader.readline()
            seen.append(json.loads(got))
            reply = answer(seen[-1])
            if reply is None:
                writer.close()
            elif reply:
                writer.write(reply)
                await writer.drain()
            else:
                await asyncio.sleep(timeout + 1)  # say nothing

        server = await asyncio.start_server(serve, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        try:
            _, writer, did = await rc.handshake("127.0.0.1", port, token, timeout=timeout)
            writer.close()
            return did
        finally:
            server.close()

    return asyncio.run(main()), seen


def test_handshake_welcome():
    did, seen = run_handshake(lambda m: b'{"welcome": "-123456789"}\n')
    assert did == DID and seen == [{"hello": "tok", "version": 1}]


def test_handshake_numeric_did_becomes_text():
    assert run_handshake(lambda m: b'{"welcome": 42}\n')[0] == "42"


def test_handshake_wrong_token_closes():
    with pytest.raises(PermissionError):
        run_handshake(lambda m: None)


def test_handshake_no_welcome():
    with pytest.raises(PermissionError):
        run_handshake(lambda m: b'{"connect": true}\n')


def test_handshake_silence_times_out():
    with pytest.raises(TimeoutError):
        run_handshake(lambda m: b"", timeout=0.2)


def test_handshake_nobody_listening():
    async def main():
        server = await asyncio.start_server(lambda r, w: None, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        server.close()
        await server.wait_closed()
        await rc.handshake("127.0.0.1", port, "tok", timeout=1)

    with pytest.raises(OSError):
        asyncio.run(main())
