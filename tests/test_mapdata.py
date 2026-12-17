"""Garden JSON from a made-up map document; positions from 1:4, MPOS and DOCK; settings and schedules."""
import json

from helpers import FIXTURES, SCHEDULE, schedule_blob

from mower_local import mapdata, pose, settings

DOC = json.loads((FIXTURES / "garden_document.json").read_text())
DOCK = {"dock": {"x": 600, "y": -50, "yaw": 900, "near_x": 1, "path_connect": 1}}


def test_garden_shape_units_and_frame():
    g = mapdata.garden(DOC, 0, pose.from_dock(DOCK))
    assert set(g) == {"units", "boundary", "zones", "nogo", "paths", "spots", "points", "edges", "dock", "map_id"}
    assert g["units"] == "mm" and g["map_id"] == 1
    assert [(z["id"], z["name"], z["area_m2"]) for z in g["zones"]] == [(1, "Front lawn", 96.0), (2, "Back lawn", 126.0)]
    assert g["zones"][0]["poly"] == [[0, 0], [12000, 0], [12000, 8000], [0, 8000]]
    assert [p["poly"] for p in g["paths"]] == [[[6000, 8000], [6000, 10000]]]
    assert g["nogo"][0]["poly"][0] == [2000, 2000] and len(g["nogo"][1]["poly"]) == 2  # an area and a line
    assert g["dock"] == {"x": 6000, "y": -500, "a": 90.0}
    assert sorted(map(tuple, g["boundary"])) == sorted([(0, 0), (12000, 0), (15000, 10000), (15000, 16000),
                                                        (6000, 22000), (0, 22000)])
    json.dumps(g)


def test_area_from_the_document_agrees_with_the_outline():
    g = mapdata.garden(DOC, 0)
    for z in g["zones"]:
        assert abs(mapdata.shoelace_m2(z["poly"]) - z["area_m2"]) < 0.01


def test_one_zone_is_its_own_boundary_and_names_default():
    doc = {"map": [{"id": 3, "type": 0, "name": "", "data": [[0, 0], [100, 0], [0, 100]]}]}
    g = mapdata.garden(doc, 2)
    assert g["boundary"] == g["zones"][0]["poly"] and g["zones"][0]["name"] == "Zone 3"
    assert g["zones"][0]["area_m2"] == 0.5 and g["map_id"] == 3 and g["dock"] is None


def test_empty_and_odd_documents_give_empty_lists():
    for doc in ({}, {"map": "x"}, {"map": [None, {"id": "1"}, {"id": 1, "type": 0, "data": [[0, 0]]}]}, None):
        g = mapdata.garden(doc, 0)
        assert (g["zones"], g["nogo"], g["paths"], g["boundary"]) == ([], [], [], [])


def test_map_slots_and_summary():
    assert mapdata.current_slot([[0, 1, 1, 1, 0], [1, 0, 0, 0, 0]]) == (0, [0])
    assert mapdata.current_slot([[0, 0, 1], [1, 1, 1]]) == (1, [0, 1])
    assert mapdata.current_slot(None) == (None, [])
    s = mapdata.summary(mapdata.garden(DOC, 0))
    assert s == {"zones": 2, "zone_points": 10, "paths": 1, "nogo": 2, "spots": 0, "points": 0, "boundary_points": 6, "dock": False,
                 "size_m": [15.0, 22.0]}


def test_pose_1_4_full_frame():
    # x = -1234 cm, y = 5678 cm packed as 20-bit values, heading 64/255 of a turn; task: zone 2, 37.5 %, areas
    x, y = (-1234) & 0xFFFFF, 5678
    p = [x & 0xFF, x >> 8 & 0xFF, (x >> 16) | (y & 0x0F) << 4, y >> 4 & 0xFF, y >> 12 & 0xFF, 64]
    task = [2, 7, 3750 & 0xFF, 3750 >> 8, 0x10, 0x27, 0, 0x88, 0x13, 0]  # 100.00 m2 zone, 50.00 m2 mowed
    position, progress = pose.decode([0xCE, *p, *[0] * 15, *task, 0xCE])
    assert position == {"x": -12340, "y": 56780, "a": 90.4}
    assert progress == {"zone": 2, "task_id": 7, "progress": 37.5, "zone_area_m2": 100.0, "mowed_m2": 50.0}
    assert pose.decode([0xCE, *p, 0xCE]) == (position, None)
    assert pose.decode([*task, 0xCE]) == (None, progress)
    for bad in ([], [0xCE] * 3, "x", [0xCE, *p, 0], [0xCE, 300, *p[1:], 0xCE]):
        assert pose.decode(bad) == (None, None)


def test_mpos_and_dock():
    assert pose.from_mpos({"x": 0, "y": 0, "yaw": 0}) is None  # what the docked mower answers
    assert pose.from_mpos({"x": 10, "y": -20, "yaw": 255}) == {"x": 100, "y": -200, "a": 360.0}
    assert pose.from_mpos({"x": "1"}) is None and pose.from_dock({}) is None


def test_settings_pick_only_the_kept_keys():
    picked = settings.pick({"WRP": [1, 8], "FDP": 1, "DND": [0, 1200, 480], "TIME": "Europe/Paris", "BAT": [1],
                            "LANG": [2, 0], "MSG_ALERT": [1, 1], "VER": 3})
    assert picked == {"WRP": [1, 8, 0], "FDP": 1, "DND": [0, 1200, 480], "LANG": [2, 0], "TIME": "Europe/Paris"}
    for bad in ("../etc/passwd", "Europe/Paris;x", "", 3, "A" * 40):
        assert "TIME" not in settings.pick({"TIME": bad})
    assert settings.pick({"WRP": ["1", 8], "FDP": "1", "DND": [0], "PATH": True}) == {"PATH": 1}
    assert settings.pick(None) == {}


def test_windows_and_preference():
    assert settings.hhmm(1200) == "20:00" and settings.hhmm(390) == "06:30"
    assert settings.parse_window("22:00-06:30") == [1320, 390]
    for bad in ("24:00-01:00", "22:00", "aa:bb-cc:dd", "22:60-01:00", None, "1" * 20):
        assert settings.parse_window(bad) is None
    assert settings.preference([8, 0, 0, 1, 55, 0]) == {"cutting_height_cm": 5.5, "mowing_mode": "efficient"}
    assert settings.preference([8, 0]) == {} and settings.preference(None) == {}


def test_schedules():
    plans = settings.schedules(SCHEDULE)
    assert plans == [{"slot": 0, "enabled": True, "name": "Summer", "tasks": [
        {"day": "monday", "type": "zones", "start": "09:00", "zones": [1, 2]},
        {"day": "thursday", "type": "all_area", "start": "10:00"}]},
        {"slot": 1, "enabled": False, "name": "", "tasks": []}]
    assert settings.schedules({"d": [[0, 1, "x", "%%%"]]})[0]["tasks"] is None  # stored, not readable here
    assert settings.schedules({"x": 1}) is None
    assert schedule_blob() == ""


def test_spot_areas_points_and_item_ids_reach_the_garden():
    doc = {"map": [{"id": 1, "type": 0, "data": [[0, 0], [100, 0], [100, 100]]},
                   {"id": 7, "type": 2, "description": {"type": 2, "points": [[1, 1], [2, 1], [2, 2], [1, 2]]}}],
           "spot": [{"id": 3, "data": [[10, 10], [20, 10], [20, 20], [10, 20]]}, {"id": "x", "data": []}],
           "point": [{"id": 4, "type": 0, "point": [50, 60], "time": 1, "param": {}}, {"id": 5}]}
    g = mapdata.garden(doc, 0)
    assert g["nogo"] == [{"id": 7, "poly": [[10, 10], [20, 10], [20, 20], [10, 20]]}]
    assert g["spots"] == [{"id": 3, "poly": [[100, 100], [200, 100], [200, 200], [100, 200]]}]
    assert g["points"] == [{"id": 4, "type": 0, "x": 500, "y": 600}]


def test_shapes_name_fields_and_types_never_values():
    s = mapdata.shapes({"point": [{"id": 4, "data": [[50, 60, 0.5]]}], "name": "x", "spot": []})
    assert s == {"point": [1, {"id": "int", "data": [["int", "int"]]}], "spot": [0, "NoneType"]}


def test_edges_come_from_the_trajectory_list():
    doc = {"map": [], "trajectory": [{"id": [1, 0], "data": [[0, 0], [1, 0]]}, {"id": [1, 1]}, {"id": 3}, {"id": [1, "0"]}, None]}
    assert mapdata.garden(doc, 0)["edges"] == [[1, 0], [1, 1]]
    assert mapdata.garden({"map": [], "trajectory": None}, 0)["edges"] == []


def test_map_items_and_edit_flags_for_a_dashboard():
    from types import SimpleNamespace as NS
    from mower_local import entities
    off = NS(garden=None, map_edit=False)
    assert entities.map_items(off) == {"can_edit": False, "map_id": None, "zones": [], "nogo": [], "spots": [], "points": [],
                                       "edges": []}
    g = mapdata.garden({"map": [{"id": 1, "type": 0, "name": "Back", "data": [[0, 0], [100, 0], [100, 100]]},
                                {"id": 2, "type": 2, "data": [[0, 0], [50, 0]]}],
                        "trajectory": [{"id": [1, 0]}]}, 0)
    got = entities.map_items(NS(garden=g, map_edit=True))
    assert got["can_edit"] is True and got["zones"] == [{"id": 1, "name": "Back"}] and got["edges"] == [[1, 0]]
    assert got["nogo"] == [{"id": 2, "poly": [[0, 0], [500, 0]]}]
