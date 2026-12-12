"""Model gates (capabilities.py) and the entities and settings they open."""
import asyncio

import pytest

from helpers import FakeBroker, FakeMower, settle  # noqa: F401
from mower_local import capabilities, discovery, settings
from mower_local.commands import Commands, Refused
from mower_local.config import Config
from mower_local.robot import Robot


def test_model_and_build_parsing():
    assert capabilities.short("dreame.mower.g2540d") == "g2540" and capabilities.short("x") == ""
    assert capabilities.build("4.3.6_0623") == 623 and capabilities.build("4.3.6") is None
    assert capabilities.build(None) is None and capabilities.build("1_abc") is None


def test_flags_follow_the_plugin_gates():
    a1pro = capabilities.flags("dreame.mower.g2540d", "4.3.6_0623")
    assert a1pro == {"cap:steering"}  # build 623 > 600; no camera, no 4G, no rain sensitivity
    assert "cap:4g" in capabilities.flags("dreame.mower.g2540d", "4.3.6_0623", lte=True)  # a Link Module
    q = capabilities.flags("dreame.mower.q2501a", "1.0.0_0262")
    assert {"cap:camera", "cap:four_wd", "cap:4g", "cap:trimmer", "cap:rain_sensitivity",
            "cap:obstacle_sensitivity", "cap:edgemaster"} <= q
    assert "cap:rain_sensitivity" not in capabilities.flags("dreame.mower.q2501a", "1.0.0_0261")  # strictly greater
    two_eye = capabilities.flags("dreame.mower.g2566a", None)
    assert "cap:camera" in two_eye and "cap:edgemaster" not in two_eye
    assert "cap:fill_light" in capabilities.flags("dreame.mower.g2541b", None)


@pytest.mark.parametrize("raw, bars", [(127, None), (126, 0), (0, None), (5, None), (-30, 4), (-50, 3), (-58, 2), (-90, 1),
                                       (None, None)])
def test_signal_bars(raw, bars):
    assert capabilities.bars(raw) == bars


def test_entities_need_their_capability():
    cfg = Config(settings_write=True)
    keys = capabilities.flags("dreame.mower.g2540d", "4.3.6_0623")
    shown = {t.split("/")[2] for t, p in discovery.configs(cfg, "-1", None, keys).items() if p}
    for name in ("cellular_signal", "set_off_map_alarm", "set_rain_sensitivity", "set_edgemaster", "set_trimmer",
                 "set_fill_light", "set_obstacle_sensitivity"):
        assert f"mower_local_-1_{name}_local" not in shown
    keys = capabilities.flags("dreame.mower.q2501a", "1.0.0_0262")
    shown = {t.split("/")[2] for t, p in discovery.configs(cfg, "-1", None, keys).items() if p}
    for name in ("cellular_signal", "set_off_map_alarm", "set_location_report", "set_rain_sensitivity",
                 "set_edgemaster", "set_trimmer", "set_obstacle_sensitivity"):
        assert f"mower_local_-1_{name}_local" in shown


def test_preference_fields_a_model_lacks_are_refused():
    c = Commands(Robot(FakeBroker(), settings_write=True, model="dreame.mower.g2540d"))
    for field, value in (("edgemaster", True), ("trimmer", "edge"), ("mowing_mode", "rush"), ("cutting_height", 9.0)):
        with pytest.raises(Refused):
            c._set_preference(field, value)
    c = Commands(Robot(FakeBroker(), settings_write=True, model="dreame.mower.q2501a"))
    assert c._set_preference("trimmer", "edge")[0] == "preference"
    assert c._set_preference("mowing_mode", "rush")[0] == "preference"
    assert c._set_preference("cutting_height", 9.0)[0] == "preference"


def test_pre_names_and_slots():
    assert settings.pre_value("obstacle_sensitivity", "high") == (17, 3)
    assert settings.pre_value("trimmer", "close") == (18, 1)
    assert settings.pre_value("mowing_mode", "rush") == (3, 3)
    rec = [0, 0, 0, 3, 90, 0, 0, 1, 0, 1, 1, 2, 1, 10, 15, 5, 1, 2, 1, 0]
    p = settings.preference(rec)
    assert p["mowing_mode"] == "rush" and p["edgemaster"] and p["trimmer"] == "close"
    assert p["ai_obstacles"] == {"humans": True, "animals": False, "objects": True}
    assert p["obstacle_sensitivity"] == "medium"


def test_off_map_alarm_needs_a_4g_module_to_turn_on_but_always_turns_off():
    from test_formats_040 import ready
    from mower_local.guard import Denied

    async def go():
        b, mower, r = await ready(settings_write=True)
        mower.cfg["ATA"] = [0, 0, 1]  # stuck on, no module
        with pytest.raises(Denied):
            await r.set_anti_theft(1, True)
        await r.set_anti_theft(2, False)
        return mower.cfg["ATA"]
    assert asyncio.run(asyncio.wait_for(go(), 10)) == [0, 0, 0]


def test_a_4g_module_is_latched_once_seen():
    r = Robot(FakeBroker(), model="dreame.mower.g2540d")
    assert "cap:4g" not in r.keys()
    r.lte_seen = True
    assert "cap:4g" in r.keys()
