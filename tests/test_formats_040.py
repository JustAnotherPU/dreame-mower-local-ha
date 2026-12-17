"""0.4.0: battery thresholds, mow despite rain, language, schedule start time, anti-theft record. Fake mower only."""
import asyncio
import base64
import json

import pytest
from helpers import DID, FakeBroker, FakeMower, settle

from mower_local import discovery, entities, settings, tables
from mower_local.commands import Commands, Refused
from mower_local.guard import Denied
from mower_local.robot import Robot, RobotError
from mower_local.store import Store

BASE = f"mower_local/{DID}"
T = "mower_local/command"


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 10))


async def ready(**options):
    b = FakeBroker()
    mower = FakeMower(b)
    r = Robot(b, **options)
    await r.read_info()
    await r.read_map()
    await r._read_poll()
    await r.read_extras()
    return b, mower, r


def sets(b, key=None):
    out = []
    for _, m in b.sent:
        if m.get("method") == "action" and m["params"]["in"] and m["params"]["in"][0].get("m") == "s":
            if key is None or m["params"]["in"][0]["t"] == key:
                out.append(m["params"]["in"][0]["d"])
    return out


# ---- 1. battery thresholds ----------------------------------------------------------------------------------------

def test_power_thresholds_read_cfg_first_keep_the_window_and_read_back():
    async def go():
        b, mower, r = await ready(settings_write=True)
        mower.cfg["BAT"] = [15, 100, 1, 1, 1200, 300]  # changed in the app since the last read
        b.sent.clear()
        result = await r.set_power(recharge=20)
        order = [m["params"]["in"][0]["t"] for _, m in b.sent if m.get("method") == "action"]
        return result, order, sets(b, "BAT"), mower.cfg["BAT"], r.settings["BAT"]
    result, order, bat, mower_bat, read_back = run(go())
    assert order == ["CFG", "BAT", "CFG"]
    assert bat == [{"type": "power", "value": [20, 100, 1]}]
    assert mower_bat == read_back == [20, 100, 1, 1, 1200, 300]
    assert result == 0


@pytest.mark.parametrize("kw", [{"recharge": 4}, {"recharge": 51}, {"resume": 49}, {"resume": 101},
                                {"recharge": 50, "resume": 50}, {"resume_after": 2}, {"recharge": True}])
def test_power_thresholds_out_of_range_are_refused(kw):
    async def go():
        b, mower, r = await ready(settings_write=True)
        b.sent.clear()
        with pytest.raises(Denied):
            await r.set_power(**kw)
        return sets(b)
    assert run(go()) == []


def test_power_entities_and_their_topics():
    async def go():
        b, mower, r = await ready(settings_write=True)
        c = Commands(r)
        b.sent.clear()
        for topic, payload in ((f"{BASE}/set/set_recharge_at", b"25"), (f"{BASE}/set/set_resume_at", b"90"),
                               (f"{BASE}/set/set_resume_after_charging", b"OFF")):
            c.handle(topic, payload)
            await settle(400)
        return sets(b, "BAT"), entities.states(r)
    bat, st = run(go())
    assert bat == [{"type": "power", "value": [25, 95, 1]}, {"type": "power", "value": [25, 90, 1]},
                   {"type": "power", "value": [25, 90, 0]}]
    assert (st["set_recharge_at"], st["set_resume_at"], st["set_resume_after_charging"]) == ("25", "90", "OFF")


def test_guard_bounds_power_writes():
    from mower_local.guard import check_ctrl
    ok = {"siid": 2, "aiid": 50, "in": [{"m": "s", "t": "BAT", "d": {"type": "power", "value": [15, 100, 1]}}]}
    assert check_ctrl("action", ok, DID, settings_write=True)
    for value in ([4, 100, 1], [15, 101, 1], [15, 100, 2], [15, 100]):
        bad = {**ok, "in": [{"m": "s", "t": "BAT", "d": {"type": "power", "value": value}}]}
        with pytest.raises(Denied):
            check_ctrl("action", bad, DID, settings_write=True, commands=True, map_edit=True, schedule_edit=True)


# ---- 2. mow despite rain ------------------------------------------------------------------------------------------

def test_mow_despite_rain_clears_code_56_then_starts_only_during_a_rain_hold():
    async def go():
        b, mower, r = await ready(commands=True)
        st_dry = entities.states(r)["rain_hold"]
        b.sent.clear()
        with pytest.raises(Denied):
            await r.mow_despite_rain()
        dry = len(b.sent)
        r.rain_until = int(r._clock()) + 3600
        st_wet = entities.states(r)["rain_hold"]
        await r.mow_despite_rain()
        sent = [m["params"] for _, m in b.sent if m.get("method") == "action"]
        return st_dry, st_wet, dry, sent
    st_dry, st_wet, dry, sent = run(go())
    assert (st_dry, st_wet, dry) == ("OFF", "ON", 0)
    assert sent[0]["in"] == [{"m": "a", "p": 2, "o": 11, "d": {"fault": 56}}]
    assert (sent[1]["siid"], sent[1]["aiid"], sent[1]["in"]) == (5, 1, [])


def test_rain_codes_also_count_as_a_hold():
    async def go():
        b, mower, r = await ready(commands=True)
        r.active_codes = [57]
        return entities.states(r)["rain_hold"]
    assert run(go()) == "ON"


def test_mow_despite_rain_needs_commands():
    async def go():
        b, mower, r = await ready()
        r.rain_until = int(r._clock()) + 3600
        b.sent.clear()
        with pytest.raises(Denied):
            await r.mow_despite_rain()
        return [m for _, m in b.sent if m.get("method") == "action"]
    assert run(go()) == []


# ---- 3. language --------------------------------------------------------------------------------------------------

def test_language_text_and_voice_are_separate_writes_read_back():
    async def go():
        b, mower, r = await ready(settings_write=True)
        c = Commands(r)
        b.sent.clear()
        c.handle(f"{BASE}/set/set_text_language", b"French")
        await settle(400)
        c.handle(f"{BASE}/set/set_voice_language", b"English")
        await settle(400)
        with pytest.raises(Refused):
            c.parse(f"{BASE}/set/set_voice_language", b"Klingon")
        return sets(b, "LANG"), mower.cfg["LANG"], r.settings["LANG"], entities.states(r)
    lang, mower_lang, read_back, st = run(go())
    assert lang == [{"type": "text", "value": 3}, {"type": "voice", "value": 0}]
    assert mower_lang == read_back == [3, 0]
    assert (st["set_text_language"], st["set_voice_language"]) == ("French", "English")


# ---- 4. schedule start time ---------------------------------------------------------------------------------------

def test_schedule_start_time_backs_up_writes_one_row_in_50_byte_chunks_and_re_reads(tmp_path):
    store = Store(tmp_path)

    async def go():
        b, mower, r = await ready(settings_write=True, schedule_edit=True)
        r.on_schedule_backup = store.keep_schedule
        before = json.loads(mower.schedule)
        b.sent.clear()
        result = await r.set_schedule_start(slot=0, task=1, minutes=630)
        after = json.loads(mower.schedule)
        return before, after, sets(b), result, r.schedules
    before, after, writes, result, plans = run(go())
    info, chunks, switch = writes[0], writes[1:-1], writes[-1]
    row = json.loads("".join(c["d"] for c in chunks))
    assert info["i"] == 0 and info["l"] == len(json.dumps(row, separators=(",", ":")).encode())
    assert all(c["l"] <= 50 and c["v"] == info["v"] for c in chunks) and info["v"] > 10 ** 12
    assert row[:3] == before["d"][0][:3]
    old, new = base64.b64decode(before["d"][0][3]), base64.b64decode(row[3])
    assert len(old) == len(new) and [i for i in range(len(old)) if old[i] != new[i]] != []
    assert plans[0]["tasks"][1]["start"] == "10:30" and plans[0]["tasks"][0] == {
        "day": plans[0]["tasks"][0]["day"], "type": "zones", "start": "09:00", "zones": [1, 2]}
    assert switch == {"i": 0, "v": info["v"], "s": [1, 0]}  # the flags as they were, the new version
    assert after["d"][1] == before["d"][1] and result == 0
    copies = list((tmp_path / "schedules").glob("*.json"))
    assert len(copies) == 1 and json.loads(copies[0].read_text()) == before


def test_schedule_start_time_refusals():
    async def go():
        b, mower, r = await ready(settings_write=True, schedule_edit=True)
        out = []
        for kw in ({"slot": 1, "task": 0, "minutes": 600},  # an empty plan: nothing to change
                   {"slot": 0, "task": 0, "minutes": 600},  # a zone task: only all-area tasks are changed
                   {"slot": 0, "task": 5, "minutes": 600},
                   {"slot": 0, "task": 1, "minutes": 1440}):
            b.sent.clear()
            try:
                await r.set_schedule_start(**kw)
                out.append("sent")
            except (Denied, Refused):
                out.append(sets(b))
        r.cache[tables.STATUS] = 3  # paused: the app refuses edits too
        try:
            await r.set_schedule_start(slot=0, task=1, minutes=600)
            out.append("sent")
        except Denied:
            out.append("paused")
        return out
    assert run(go()) == [[], [], [], [], "paused"]


def test_schedule_edit_needs_its_own_option():
    async def go():
        b, mower, r = await ready(settings_write=True)
        kept = []
        r.on_schedule_backup = lambda index, text: kept.append(text)
        before = mower.schedule
        b.sent.clear()
        with pytest.raises(Denied):
            await r.set_schedule_start(slot=0, task=1, minutes=630)
        return before == mower.schedule, len(b.sent), kept
    same, sent, kept = run(go())
    assert same and sent == 0 and kept == []  # refused before any read or backup


# ---- 5. anti-theft record -----------------------------------------------------------------------------------------

def test_anti_theft_reads_first_keeps_the_other_slots_and_reads_back():
    async def go():
        b, mower, r = await ready(settings_write=True)
        mower.cfg["ATA"] = [0, 1, 1]  # as if the app had set them
        b.sent.clear()
        await r.set_lift_alarm(True)
        order = [m["params"]["in"][0]["t"] for _, m in b.sent if m.get("method") == "action"]
        return order, sets(b, "ATA"), mower.cfg["ATA"], list(r.notices)
    order, ata, mower_ata, notices = run(go())
    assert order == ["CFG", "ATA", "CFG"]
    assert ata == [{"value": [1, 1, 1]}] and mower_ata == [1, 1, 1]  # a 4G mower's off-map and location slots stay
    assert not [n for n in notices if n.get("alert") == "write_mismatch"]


def test_anti_theft_read_back_mismatch_raises_an_alert():
    async def go():
        b, mower, r = await ready(settings_write=True)
        mower.ata_swaps = True
        await r.set_lift_alarm(False)
        return [n for n in r.notices if n.get("alert") == "write_mismatch"]
    found = run(go())
    assert found and found[0]["key"] == "ATA" and found[0]["event_type"] == "alert"


def test_lift_alarm_topic_goes_through_the_read_first_path():
    async def go():
        b, mower, r = await ready(settings_write=True)
        mower.cfg["ATA"] = [0, 0, 1, 0]
        c = Commands(r)
        b.sent.clear()
        c.handle(f"{BASE}/set/set_lift_alarm", b"ON")
        await settle(400)
        return sets(b, "ATA")
    assert run(go()) == [{"value": [1, 0, 1, 0]}]


# ---- not ported ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("item", [{"m": "s", "t": "PIN", "d": {"type": "auth", "value": 1234}},
                                  {"m": "s", "t": "ARM", "d": {"value": 1}},
                                  {"m": "s", "t": "LOCN", "d": {"pos": [4.0, 50.0]}}, {"m": "a", "p": 2, "o": 12}])
def test_pin_arm_lock_and_location_stay_closed_without_their_family(item):
    from mower_local.guard import check_ctrl
    with pytest.raises(Denied):
        check_ctrl("action", {"siid": 2, "aiid": 50, "in": [item]}, DID, commands=True, settings_write=True,
                   map_edit=True, schedule_edit=True)
    family = {"PIN": "security", "ARM": "maintenance", "LOCN": "map_manage"}.get(item.get("t"), "security")
    assert check_ctrl("action", {"siid": 2, "aiid": 50, "in": [item]}, DID, commands=True, settings_write=True,
                      **{family: True})["in"] == [item]


def test_schedule_rows_are_cut_on_character_boundaries():
    from mower_local.robot import _utf8_chunks
    data = ("é" * 40 + "x" + "漢" * 30).encode()
    pieces = list(_utf8_chunks(data, 50))
    assert b"".join(p for _, p in pieces) == data and all(len(p) <= 50 for _, p in pieces)
    assert [s for s, _ in pieces] == [sum(len(p) for _, p in pieces[:i]) for i in range(len(pieces))]
    for _, p in pieces:
        p.decode()  # each chunk is whole characters


def test_no_backup_no_schedule_edit(tmp_path):
    async def go():
        b, mower, r = await ready(settings_write=True, schedule_edit=True)
        before = mower.schedule

        def fail(index, text):
            raise OSError("disk full")
        r.on_schedule_backup = fail
        with pytest.raises(RobotError):
            await r.set_schedule_start(slot=0, task=1, minutes=630)
        r.on_schedule_backup = None
        with pytest.raises(Denied):
            await r.set_schedule_start(slot=0, task=1, minutes=630)
        return before == mower.schedule, sets(b)
    same, writes = run(go())
    assert same and writes == []


def test_raw_writes_cannot_skip_the_read_first_paths():
    async def go():
        b, mower, r = await ready(settings_write=True)
        c = Commands(r)
        out = []
        for msg in ({"action": "write", "key": "ATA", "d": {"value": [1, 0, 0]}},
                    {"action": "write", "key": "BAT", "d": {"type": "power", "value": [20, 90, 1]}},
                    {"action": "write", "key": "SCHDDV3", "d": {"s": 0, "l": 1, "d": "x", "v": 1}}):
            try:
                c.parse(T, json.dumps(msg).encode())
                out.append("accepted")
            except Refused:
                out.append("refused")
        return out
    assert run(go()) == ["refused"] * 3


# ---- 5. schedule tasks with days and zones ------------------------------------------------------------------------

def test_schedule_frames_match_the_vendor_encoder():
    assert settings.encode_task(1, 1, 480, [1, 2]) == bytes.fromhex("AA0911E0210001 02ED".replace(" ", ""))
    assert base64.b64encode(settings.encode_task(1, 0, 480)).decode() == "qgcQ4AEA7Q=="  # all area, Monday 08:00
    many = settings.encode_task(6, 2, 1439, list(range(20)))  # 10 edge pairs: count 20 needs the high byte
    assert many[4] == (20 & 0x0F) << 4 | 1439 >> 8 and many[5] == 1 and many[1] == len(many) == 27
    assert settings._tasks(settings.encode_task(3, 2, 615, [1, 0, 2, 1]))[0] == {
        "day": "wednesday", "type": "edges", "start": "10:15", "edges": [[1, 0], [2, 1]]}


def test_schedule_tasks_replace_a_plan_and_read_back(tmp_path):
    store = Store(tmp_path)

    async def go(tasks, slot=2):
        b, mower, r = await ready(settings_write=True, schedule_edit=True)
        r.on_schedule_backup = store.keep_schedule
        before = json.loads(mower.schedule)
        b.sent.clear()
        c = Commands(r)
        c.handle(discovery.COMMAND_TOPIC, json.dumps({"action": "set_schedule_tasks", "slot": slot,
                                                       "tasks": tasks}).encode())
        await settle(20000)
        return before, json.loads(mower.schedule), sets(b), r.schedules
    before, after, writes, plans = run(go([{"days": ["monday", "thursday"], "start": "08:00", "mode": "zones",
                                            "zones": [2, 1]}, {"days": ["saturday"], "start": "07:30"}]))
    assert [t for t in plans[1]["tasks"]] == [
        {"day": "monday", "type": "zones", "start": "08:00", "zones": [2, 1]},
        {"day": "thursday", "type": "zones", "start": "08:00", "zones": [2, 1]},
        {"day": "saturday", "type": "all_area", "start": "07:30"}]
    assert after["d"][0] == before["d"][0] and after["d"][1][:3] == before["d"][1][:3]
    assert writes[-1]["s"] == [int(bool(p[1])) for p in before["d"]]  # plan flags as they were
    _, after, _, plans = run(go([]))
    assert after["d"][1] == before["d"][1][:3] and plans[1]["tasks"] == []  # emptied: no blob, as the app
    for bad in ([{"days": ["moonday"], "start": "08:00"}], [{"days": ["monday"], "start": "25:00"}],
                [{"days": ["monday"], "start": "08:00", "mode": "zones", "zones": [99]}],
                [{"days": ["monday"], "start": "08:00", "zones": [1]}]):
        _, after, writes, _ = run(go(bad))
        assert after == before and writes == []


def test_schedule_tasks_follow_the_apps_two_a_day_rule_and_never_crash_the_handler():
    async def go(tasks):
        b, mower, r = await ready(settings_write=True, schedule_edit=True)
        c = Commands(r)
        before = mower.schedule
        c.handle(discovery.COMMAND_TOPIC, json.dumps({"action": "set_schedule_tasks", "slot": 2,
                                                       "tasks": tasks}).encode())  # never raises
        await settle(4000)
        return mower.schedule == before
    for bad in ([{"days": ["monday"], "start": h} for h in ("08:00", "10:00", "12:00")],
                [{"days": ["monday"], "start": "08:00"}, {"days": ["monday"], "start": "08:00"}],
                [{"days": [["monday"]], "start": "08:00"}], [{"days": ["monday"], "start": "08:00", "mode": []}]):
        assert run(go(bad)), bad


def test_a_plan_with_an_unreadable_frame_is_never_rewritten(tmp_path):
    store = Store(tmp_path)

    async def go():
        b, mower, r = await ready(settings_write=True, schedule_edit=True)
        r.on_schedule_backup = store.keep_schedule
        doc = json.loads(mower.schedule)
        row = doc["d"][0]
        doc["d"][0] = [*row[:3], base64.b64encode(base64.b64decode(row[3]) + b"\x01\x02").decode()]
        mower.schedule = json.dumps(doc, separators=(",", ":"))
        before = mower.schedule
        b.sent.clear()
        Commands(r).handle(discovery.COMMAND_TOPIC, b'{"action":"set_schedule_tasks","slot":1,"tasks":[]}')
        await settle(8000)
        return mower.schedule == before, sets(b)
    same, writes = run(go())
    assert same and writes == []
