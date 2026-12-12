"""Bluetooth framing, against the shapes read from the vendor plugin (12 Dec)."""
import json

import pytest

from mower_local import ble


def test_uuids():
    assert ble.SERVICE == "00000004-164c-4b74-bd43-4372ea5dba32"
    assert ble.characteristic(3) == "00000003-164c-4b74-bd43-4372ea5dba32"
    with pytest.raises(ValueError):
        ble.characteristic(9)


def test_a_dev_read_is_framed_as_the_app_frames_it():
    raw = ble.request({"m": "g", "t": "DEV"}, 5)
    body = b'{"m":"g","t":"DEV","q":5}'
    assert raw == bytes([0xC0, 0, len(body)]) + body + bytes([0xC0])
    assert ble.unframe(raw) == body
    assert ble.KEEPALIVE == bytes([0xC0, 0, 1, 0, 0xC0])


def test_requests_refuse_a_caller_q_and_bad_numbers():
    for item, q in (({"m": "g", "t": "DEV", "q": 1}, 2), ({"m": "g"}, -1), ({"m": "g"}, 10000), ("x", 1)):
        with pytest.raises(ValueError):
            ble.request(item, q)


def test_unframe_checks_both_ends_and_the_length():
    good = ble.frame(b"abc")
    for bad in (good[:-1], b"\x00" + good[1:], good[:1] + b"\x00\x09" + good[3:], b"\xc0\xc0"):
        with pytest.raises(ValueError):
            ble.unframe(bad)


def test_chunks_join_back_and_respect_the_mtu():
    raw = ble.request({"m": "s", "t": "PRE", "d": list(range(40))}, 1)
    parts = ble.chunks(raw, 64)
    assert b"".join(parts) == raw and all(len(p) <= 64 for p in parts) and len(parts) > 1
    with pytest.raises(ValueError):
        ble.chunks(raw, 10)


def test_classify():
    assert ble.classify(b"\x00") == ("read", None)
    reply = json.dumps({"m": "r", "q": 5, "r": 0, "d": {"fw": "x"}}).encode()
    assert ble.classify(reply) == ("reply", {"m": "r", "q": 5, "r": 0, "d": {"fw": "x"}})
    assert ble.classify(ble.frame(reply))[0] == "reply"  # the app accepts framed replies too
    assert ble.classify(b'{"t":"TASK","d":{}}') == ("push", {"t": "TASK", "d": {}})
    beat = bytes([0xCE]) + bytes(18) + bytes([0xCE])
    assert ble.classify(beat) == ("binary", beat)
    for bad in (b"{not json", b"\xc0\x00\x05ab\xc0", b"{}x", b""):
        assert ble.classify(bad)[0] == "bad"


def test_advert_names_this_mower_only():
    did = "-123456789"
    assert ble.advert_matches({ble.ADVERT_SERVICE: b"dreamebt-123456789-AABBCC"}, did)
    assert not ble.advert_matches({ble.ADVERT_SERVICE: b"dreamebt-1234567890-AA"}, did)
    assert not ble.advert_matches({}, did) and not ble.advert_matches(None, did)


def test_sequence_numbers_wrap_and_skip_the_waiting_ones():
    s = ble.Sequencer()
    s.next = 9999
    assert s.take() == 9999 and s.take() == 0
    s.next = 9999
    assert s.take() == 1  # 9999 and 0 still wait
    assert s.answer({"m": "r", "q": 0, "r": 0}) and not s.answer({"m": "r", "q": 42})
    assert s.done(0) == {"m": "r", "q": 0, "r": 0} and s.done(9999) is None


from mower_local.guard import Denied, check_ble  # noqa: E402
from mower_local import tables  # noqa: E402


def _joy(v, w, cut=0):
    return {"m": "r", "d": [*v.to_bytes(2, "little", signed=True), *w.to_bytes(2, "little", signed=True), cut]}


def test_nothing_goes_over_bluetooth_without_the_ble_option_or_in_relay_mode():
    for opened in (set(), set(tables.OPTIONS) | {"wifi_setup", "remote_control"}):
        with pytest.raises(Denied):
            check_ble({"m": "g", "t": "DEV"}, opened)
    with pytest.raises(Denied):
        check_ble({"m": "g", "t": "DEV"}, {"ble"}, relay=True)
    assert check_ble({"m": "g", "t": "DEV"}, {"ble"}) == {"m": "g", "t": "DEV"}


def test_the_mqtt_rules_apply_over_bluetooth_too():
    with pytest.raises(Denied):
        check_ble({"m": "s", "t": "FDP", "d": {"value": 1}}, {"ble"})  # settings_write is still needed
    assert check_ble({"m": "s", "t": "FDP", "d": {"value": 1}}, {"ble", "settings_write"})["t"] == "FDP"
    with pytest.raises(Denied):
        check_ble({"m": "a", "p": 0, "o": 207, "d": {"idx": 0}}, {"ble", "commands"})


def test_bluetooth_only_tasks_need_their_option():
    add = {"m": "a", "p": 0, "o": 14, "d": {"type": "add", "ssid": "ExampleNet", "passwd": "example-pass"}}
    with pytest.raises(Denied):
        check_ble(add, {"ble"} | set(tables.OPTIONS))
    assert check_ble(add, {"ble", "wifi_setup"}) == add
    for bad in ({"type": "add", "ssid": "ExampleNet"}, {"type": "add", "ssid": "", "passwd": "example-pass"},
                {"type": "switch", "ssid": "ExampleNet", "passwd": "x" * 8}, {"type": "forget", "ssid": "x"}):
        with pytest.raises(Denied):
            check_ble({**add, "d": bad}, {"ble", "wifi_setup"})
    with pytest.raises(Denied):
        check_ble({"m": "a", "p": 0, "o": 203}, {"ble", "commands"})
    assert check_ble({"m": "a", "p": 0, "o": 203}, {"ble", "map_manage"})["o"] == 203


def test_remote_control_and_the_joystick_need_remote_control_and_commands():
    start = {"m": "a", "p": 0, "o": 2}
    for opened in ({"ble", "remote_control"}, {"ble", "commands"}):
        with pytest.raises(Denied):
            check_ble(start, opened)
        with pytest.raises(Denied):
            check_ble(_joy(45, 0), opened)
        with pytest.raises(Denied):
            check_ble({"m": "a", "p": 2, "o": 3}, opened | {"commands"} if "remote_control" not in opened else opened)
    on = {"ble", "remote_control", "commands"}
    assert check_ble(start, on) == start and check_ble(_joy(-80, 36, 1), on) == _joy(-80, 36, 1)
    for bad in (_joy(81, 0), _joy(0, -37), {"m": "r", "d": [0, 0, 0, 0, 2]}, {"m": "r", "d": [0, 0, 0, 0]},
                {"m": "r", "d": [0, 0, 0, 0, 0], "q": 1}, {"m": "r", "d": [256, 0, 0, 0, 0]}):
        with pytest.raises(Denied):
            check_ble(bad, on)


def test_mqtt_never_opens_a_bluetooth_only_task():
    from mower_local.guard import check_ctrl
    every = {o: True for o in tables.OPTIONS}
    for o, (p, _, spec) in tables.BLE_TASKS.items():
        assert o not in tables.TASKS
        with pytest.raises(Denied):
            check_ctrl("action", {"siid": 2, "aiid": 50, "in": [{"m": "a", "p": p, "o": o}]}, "-1", **every)
