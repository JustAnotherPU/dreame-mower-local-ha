"""1:1 heartbeat, mower layout: battery at byte 11, main state in byte 12, task status in byte 13."""
from helpers import FakeBroker, fixture

from mower_local import entities, heartbeat, tables
from mower_local.robot import Robot

RECORDED = [206, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100, 193, 255, 0, 0, 128, 171, 127, 206]  # docked, 3:1 = 100


def docked():
    b = FakeBroker()
    r = Robot(b)
    b.push(*fixture("status_docked_charged.json"))
    return r


def test_scrubbed_fixture_decodes_to_docked_charged_battery_100():
    r = docked()
    assert entities.activity(r.cache) == "docked"
    assert entities.status_name(r.cache) == "charged"
    s = entities.states(r)
    assert (s["mower"], s["status"], s["battery"], s["charging"], s["error"]) == ("docked", "charged", "100", "2", "0")


def test_serial_is_dropped_at_the_cache():
    assert tables.SERIAL not in docked().cache
    assert tables.SERIAL not in tables.EXISTING and tables.SERIAL not in tables.KEPT


def test_recorded_heartbeat_fits_the_mower_layout():
    hb = heartbeat.decode(RECORDED)
    assert hb == heartbeat.Heartbeat(battery=100, charging=False, main_state=0, task="idle", location="idle",
                                     docking="in_station", wifi_dbm=-85, lte=127)
    assert heartbeat.consistent(hb, 100) and not heartbeat.consistent(hb, 99)
    s = entities.states(docked())
    assert s["task"] == "idle" and s["remaining_minutes"] == entities.UNKNOWN  # no remaining-time field


def test_mowing_heartbeat_task_status():
    value = list(RECORDED)
    value[11], value[12], value[13], value[14] = 0x80 | 87, 0x35, 33 + 2, 0x07  # charging bit, main 4, mowing
    hb = heartbeat.decode(value)
    assert (hb.battery, hb.charging, hb.main_state, hb.task, hb.location, hb.docking) == (
        87, True, 4, "mowing", "located", "out_of_station")
    value[13] = 33 + 9
    assert heartbeat.decode(value).task is None  # outside the table: unknown, not guessed


def test_heartbeat_disagreeing_with_the_battery_is_not_shown():
    r = docked()
    r.cache[tables.BATTERY] = 55
    assert r.heartbeat() is None and entities.states(r)["task"] == entities.UNKNOWN
    assert not heartbeat.consistent(heartbeat.decode([206] + [0] * 18 + [206]), 0)  # 0 == 0 proves nothing


def test_bad_heartbeats_are_refused():
    for bad in (None, "x", RECORDED[:-1], [300] + RECORDED[1:], [0] + RECORDED[1:], [True] * 20):
        assert heartbeat.decode(bad) is None


def test_status_tables():
    assert {k: tables.ACTIVITY[k] for k in (1, 2, 3, 4, 5, 6, 13, 14)} == {
        1: "mowing", 2: "idle", 3: "paused", 4: "error", 5: "returning", 6: "docked", 13: "docked", 14: "none"}
    assert set(tables.ACTIVITY.values()) <= {"mowing", "paused", "idle", "docked", "returning", "error", "none"}
    assert entities.status_name({tables.STATUS: 99}) == "code_99"
    assert entities.activity({tables.STATUS: 99}) == entities.activity({}) == "none"


def test_wifi_signal_sensor_from_the_heartbeat():
    r = docked()
    s = entities.states(r)
    assert s["wifi_signal"] == "-85" and entities.attributes(r)["task"]["wifi_dbm"] == -85  # attribute kept
    r.cache[tables.BATTERY] = 55  # heartbeat not trusted: no value shown
    assert entities.states(r)["wifi_signal"] == entities.UNKNOWN
    value = list(RECORDED)
    value[17] = 0  # no signed reading in that byte
    assert heartbeat.decode(value).wifi_dbm is None


def test_pin_and_camera_bits_of_byte_14():
    v = list(RECORDED)
    v[14] = v[14] | 0x20
    hb = heartbeat.decode(v)
    assert hb.pin_locked and not hb.camera_on and hb.location == heartbeat.decode(RECORDED).location
    v[14] = v[14] | 0x80
    assert heartbeat.decode(v).camera_on


def fresh(firmware, hb_firmware=None, battery=None):
    """A relay-mode robot just after a restart: the heartbeat passed by, 3:1 did not (nothing is read)."""
    r = Robot(FakeBroker(), relay=True)
    r.firmware, r.hb_firmware = firmware, hb_firmware
    r.cache[tables.HEARTBEAT] = list(RECORDED)
    if battery is not None:
        r.cache[tables.BATTERY] = battery
    return r


def test_no_3_1_after_a_restart_trusts_the_heartbeat_on_a_proved_firmware():
    s = entities.states(fresh("4.3.6_0623"))
    assert (s["battery"], s["task"], s["wifi_signal"]) == ("100", "idle", "-85")
    assert tables.BATTERY not in fresh("4.3.6_0623").cache  # read from byte 11, never written as 3:1


def test_no_3_1_on_an_unproved_firmware_shows_nothing():
    s = entities.states(fresh("9.9.9_0000"))
    assert (s["battery"], s["task"]) == (entities.UNKNOWN, entities.UNKNOWN)
    assert entities.states(fresh(None))["battery"] == entities.UNKNOWN


def test_agreement_with_3_1_proves_a_new_firmware_and_is_kept():
    r, kept = fresh("9.9.9_0000", battery=100), []
    r.remember_hb_firmware = kept.append
    assert r.heartbeat() is not None and kept == ["9.9.9_0000"] and r.hb_firmware == "9.9.9_0000"
    r.heartbeat()
    assert kept == ["9.9.9_0000"]  # kept once
    assert entities.states(fresh("9.9.9_0000", hb_firmware="9.9.9_0000"))["battery"] == "100"  # after a restart


def test_a_disagreeing_3_1_still_wins_on_a_proved_firmware():
    r = fresh("4.3.6_0623", battery=55)
    assert r.heartbeat() is None and r.battery() == 55
    s = entities.states(r)
    assert (s["battery"], s["task"]) == ("55", entities.UNKNOWN)


def test_store_keeps_the_heartbeat_firmware(tmp_path):
    from mower_local.store import Store
    st = Store(tmp_path)
    assert st.heartbeat_firmware() is None
    st.remember_heartbeat_firmware("4.3.6_0623")
    assert Store(tmp_path).heartbeat_firmware() == "4.3.6_0623" and st.last_firmware() is None
    st.remember_heartbeat_firmware("bad\nvalue")
    assert st.heartbeat_firmware() == "4.3.6_0623"


def test_no_2_1_after_a_restart_a_heartbeat_in_station_says_docked():
    r = fresh("4.3.6_0623")
    assert entities.states(r)["mower"] == "docked" and entities.states(r)["status"] == entities.UNKNOWN
    away = fresh("4.3.6_0623")
    away.cache[tables.HEARTBEAT][14] = 0x07  # located, out of the station
    assert entities.states(away)["mower"] == "none"
    assert entities.states(fresh("9.9.9_0000"))["mower"] == "none"  # heartbeat not trusted
    r.cache[tables.STATUS] = 1  # a pushed 2:1 always wins
    assert entities.states(r)["mower"] == "mowing"
