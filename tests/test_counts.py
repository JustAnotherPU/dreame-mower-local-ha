"""Consumables and totals without a poll: the vendor app's reads in relay mode, kept across restarts, missions counted."""
import json

from helpers import FakeBroker

from mower_local import entities, relay
from mower_local.robot import Robot
from mower_local.store import Store

CMS = [1879, 1879, 1879, 0]
MIHIS = {"area": 5000, "time": 2000, "count": 40, "start": 1700000000}


def call(rid, m, t, d=None):
    item = {"m": m, "t": t} if d is None else {"m": m, "t": t, "d": d}
    return {"id": rid, "method": "action", "params": {"did": "x", "siid": 2, "aiid": 50, "in": [item]}}


def answer(rid, d, r=0):
    return {"id": rid, "result": {"siid": 2, "aiid": 50, "code": 0, "out": [{"m": "r", "q": rid, "r": r, "d": d}]}}


def relay_robot(tmp_path):
    r = Robot(FakeBroker(), relay=True)
    st = Store(tmp_path)
    rec = relay.Recorder(tmp_path)
    rec.on_reply, r.on_counts = r.relay_reply, st.keep_counts
    return r, rec, st


def pass_by(rec, cmd, reply):
    rec.record("to_mower", "/ctrl/x/", json.dumps(cmd).encode())
    rec.record("from_mower", "/recv/x/", json.dumps(reply).encode())


def blades(r):
    return entities.states(r)["blades_life"]


def test_the_apps_cms_and_mihis_reads_fill_consumables_and_totals(tmp_path):
    r, rec, st = relay_robot(tmp_path)
    assert blades(r) == entities.UNKNOWN
    pass_by(rec, call(7, "g", "CMS"), answer(7, {"value": CMS}))
    pass_by(rec, call(8, "g", "MIHIS"), answer(8, MIHIS))
    assert blades(r) == "69" and r.totals["time_min"] == 2000  # 100 * (6000 - 1879) / 6000
    assert st.counts() == {"cms": CMS, "mihis": MIHIS, "added_min": 0}


def test_a_failed_or_other_read_changes_nothing(tmp_path):
    r, rec, st = relay_robot(tmp_path)
    pass_by(rec, call(7, "g", "CMS"), answer(7, {"value": CMS}, r=1))
    pass_by(rec, call(8, "g", "CFG"), answer(8, {"value": CMS}))
    pass_by(rec, call(9, "g", "CMS"), answer(9, {"value": "x"}))
    assert r.consumables is None and st.counts() is None


def test_a_reset_from_the_app_is_taken_as_written(tmp_path):
    r, rec, _ = relay_robot(tmp_path)
    pass_by(rec, call(7, "g", "CMS"), answer(7, {"value": CMS}))
    pass_by(rec, call(8, "s", "CMS", {"value": [0, 1879, 1879, 0]}), answer(8, None))
    assert blades(r) == "100"


def test_kept_across_a_restart_and_missions_counted_until_the_next_read(tmp_path):
    r, rec, st = relay_robot(tmp_path)
    pass_by(rec, call(7, "g", "CMS"), answer(7, {"value": CMS}))
    pass_by(rec, call(8, "g", "MIHIS"), answer(8, MIHIS))
    again = Robot(FakeBroker(), relay=True)
    again.restore_counts(st.counts())
    again.on_counts = st.keep_counts
    assert blades(again) == "69"
    again._count_mission({"duration_min": 121, "area_m2": 80.5})
    assert again.consumables[0]["used_min"] == 2000 and again.counts["cms"][3] == 0  # 4th slot left alone
    assert again.totals == {"area_m2": 5080.5, "time_min": 2121, "count": 41, "since": 1700000000}
    assert entities.attributes(again)["blades_life"]["counted_since_read_min"] == 121
    assert st.counts()["added_min"] == 121
    again._count_mission({"duration_min": 0})
    again._count_mission({"duration_min": "x"})
    assert again.counts["added_min"] == 121
    again._read_counts("cms", CMS)  # a real reading wins
    assert again.consumables[0]["used_min"] == 1879 and again.counts["added_min"] == 0


def test_nothing_counted_without_a_first_reading(tmp_path):
    r, _, st = relay_robot(tmp_path)
    r._count_mission({"duration_min": 60})
    assert r.consumables is None and st.counts() is None
    r.restore_counts({"cms": "bad", "mihis": {"area": 1}})
    assert r.consumables is None and r.totals is None


CFG = {"AOP": 0, "ATA": [0, 0, 0], "BAT": [15, 100, 1, 0, 1080, 480], "BP": [1, 3], "CLS": 1, "CMS": [1900, 1900, 1900, 0],
       "DLS": 0, "FDP": 1, "WRP": [1, 8, 0]}
PRE = [0, 0, 0, 1, 45, 1, 90, 1, 1, 1, 1, 1, 1, 20, 20, 7, 1, 2, 0, 0, 30]


def test_the_apps_cfg_pre_and_rain_reads_fill_settings_and_survive_a_restart(tmp_path):
    r, rec, st = relay_robot(tmp_path)
    s = entities.states(r)
    assert (s["child_lock"], s["cutting_height"], s["frost_protection"]) == (entities.UNKNOWN,) * 3
    pass_by(rec, call(7, "g", "CFG"), answer(7, CFG))
    pass_by(rec, call(8, "s", "PRE", PRE), answer(8, None))
    pass_by(rec, call(9, "g", "RPET"), answer(9, {"endTime": 0}))
    s = entities.states(r)
    assert (s["child_lock"], s["cutting_height"], s["frost_protection"], s["blades_life"]) == ("ON", "4.5", "ON", "68")
    assert r.rain_until == 0 and "CLS" in r.cfg_keys
    again = Robot(FakeBroker(), relay=True)
    again.restore_counts(st.counts())
    s = entities.states(again)
    assert (s["child_lock"], s["cutting_height"], s["blades_life"]) == ("ON", "4.5", "68")
    assert again.cfg_keys == r.cfg_keys and again.rain_until == 0


def test_a_zone_pre_or_a_failed_cfg_is_not_taken(tmp_path):
    r, rec, _ = relay_robot(tmp_path)
    pass_by(rec, call(7, "s", "PRE", [0, 3] + PRE[2:]), answer(7, None))
    pass_by(rec, call(8, "g", "CFG"), answer(8, CFG, r=1))
    assert r.preference == {} and r.settings == {}
