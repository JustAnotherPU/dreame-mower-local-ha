import importlib.util
import json
from pathlib import Path

from helpers import FIXTURES

from mower_local import mapdata, pose

spec = importlib.util.spec_from_file_location("garden_card", Path(__file__).parents[1] / "tools" / "garden_card.py")
garden_card = importlib.util.module_from_spec(spec)
spec.loader.exec_module(garden_card)


def test_yaml_block_round_trips_through_json_flow_values():
    g = mapdata.garden(json.loads((FIXTURES / "garden_document.json").read_text()), 0,
                       pose.from_dock({"dock": {"x": 1, "y": 2, "yaw": 0}}))
    text = garden_card.card(g)
    lines = text.splitlines()
    assert lines[0] == "garden:" and '  units: "mm"' in lines and "    - id: 1" in lines
    assert '      name: "Back lawn"' in lines and "      poly: [[6000, 8000], [6000, 10000]]" in lines
    # every value is JSON, which is valid YAML flow syntax
    for line in lines[1:]:
        if not line.endswith(":"):
            json.loads(line.split(": ", 1)[1])


def test_empty_lists_and_bad_input():
    text = garden_card.card({"units": "mm", "map_id": 1, "dock": None, "boundary": [], "zones": [], "nogo": [],
                             "paths": []})
    assert "  nogo: []" in text and "  dock: null" in text
    try:
        garden_card.card({"zones": []})
    except ValueError:
        pass
    else:
        raise AssertionError("accepted a non-garden")
