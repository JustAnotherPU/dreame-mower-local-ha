"""The map document the mower hands out (MAPL, MAPI, MAPD) and the "garden" JSON made from it.

Document (measured on the A1 Pro): {"map": [items], "trajectory": [...], "point": [...], "spot": [...],
"semantic": [...], "cut_relation": [...], "name": str, "total_area": m2}. A map item is
{"id", "type", "data": [[x, y], ...]} or {"id", "type", "description": {"type": shape, "points": [[x, y], ...]}},
in centimetres, y up. Item types: 0 zone ("area" in m2, "name"), 1 path between zones, 2 no-go area (shape 1 is a
line of two points, a virtual wall). Circles (shape 3) are not handled: their points are passed through as they are.

Garden: {"units": "mm", "boundary", "zones": [{"id", "name", "poly", "area_m2"}], "nogo": [{"id", "poly"}],
"paths": [{"id", "poly"}], "spots": [{"id", "poly"}], "points": [{"id", "type", "x", "y"}] (maintenance points), "edges": [[zone, index]] (edge mowing), "dock": {"x", "y", "a"} or null, "map_id"}. Same frame for everything: mm, y up, angles in
degrees. "boundary" is the zone's outline when the map has one zone, else the convex hull of every zone point.
"""
ZONE, PATH, NOGO = 0, 1, 2
SCALE = 10  # cm -> mm


def _points(item):
    desc = item.get("description")
    pts = desc.get("points") if isinstance(desc, dict) else item.get("data")
    if not isinstance(pts, list):
        return []
    out = []
    for p in pts:
        if isinstance(p, list) and len(p) >= 2 and all(type(v) in (int, float) for v in p[:2]):
            out.append([round(p[0] * SCALE), round(p[1] * SCALE)])
    return out


def _items(document, key):
    """The id'd items of one list of the map document ("spot", "point")."""
    items = document.get(key) if isinstance(document, dict) else None
    return [i for i in items if isinstance(i, dict) and type(i.get("id")) is int] if isinstance(items, list) else []


def shoelace_m2(poly):
    s = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]))
    return abs(s) / 2 / 1e6


def hull(points):
    """Convex hull, counter-clockwise (monotone chain)."""
    pts = sorted(set(map(tuple, points)))
    if len(pts) < 3:
        return [list(p) for p in pts]

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) \
                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return [list(p) for p in half(pts) + half(reversed(pts))]


def garden(document, map_index, dock=None):
    """The garden JSON of one map document; empty lists for what the map does not hold."""
    zones, nogo, paths = [], [], []
    items = document.get("map") if isinstance(document, dict) else None
    for item in items if isinstance(items, list) else ():
        if not isinstance(item, dict) or type(item.get("id")) is not int:
            continue
        poly = _points(item)
        if len(poly) < 2:
            continue
        kind = item.get("type", ZONE)
        if kind == ZONE and len(poly) >= 3:
            area = item.get("area")
            name = item.get("name")
            zones.append({"id": item["id"], "name": name if isinstance(name, str) and name else f"Zone {item['id']}",
                          "poly": poly, "area_m2": round(area if type(area) in (int, float) else shoelace_m2(poly), 2)})
        elif kind == PATH:
            paths.append({"id": item["id"], "poly": poly})
        elif kind == NOGO:
            nogo.append({"id": item["id"], "poly": poly})
    spots = [{"id": s["id"], "poly": _points(s)} for s in _items(document, "spot") if len(_points(s)) >= 3]
    points = [{"id": p["id"], "type": p.get("type"), "x": round(p["point"][0] * SCALE), "y": round(p["point"][1] * SCALE)}
              for p in _items(document, "point") if isinstance(p.get("point"), list) and len(p["point"]) >= 2
              and all(type(v) in (int, float) for v in p["point"][:2])]  # A1 Pro: {"id", "type", "point": [x, y] cm,
                                                                           # "time", "param"}
    edges = [list(t["id"]) for t in (document.get("trajectory") if isinstance(document, dict) else None) or ()
             if isinstance(t, dict) and isinstance(t.get("id"), list) and len(t["id"]) == 2
             and all(type(v) is int and 0 <= v <= 255 for v in t["id"])]  # what mow_edges (task 101) takes
    boundary = zones[0]["poly"] if len(zones) == 1 else hull([p for z in zones for p in z["poly"]])
    return {"units": "mm", "boundary": boundary, "zones": zones, "nogo": nogo, "paths": paths, "spots": spots, "points": points, "edges": edges, "dock": dock,
            "map_id": map_index + 1}


def current_slot(rows):
    """(index of the current map, indexes holding a map) from a MAPL reply: rows [index, current, holds a map, ...]."""
    held, current = [], None
    for row in rows if isinstance(rows, list) else ():
        if isinstance(row, list) and len(row) >= 3 and type(row[0]) is int and row[2]:
            held.append(row[0])
            if row[1]:
                current = row[0]
    return current, held


def shapes(document):
    """The shape of the document's lists, never a value: {key: [count, {field: type or [types of a nested list]}]},
    to learn other models' layouts from a log."""
    def t(v):
        return [t(x) for x in v[:2]] if isinstance(v, list) else type(v).__name__
    out = {}
    for k, v in (document.items() if isinstance(document, dict) else ()):
        if isinstance(v, list):
            first = v[0] if v else None
            out[k] = [len(v), {f: t(x) for f, x in first.items()} if isinstance(first, dict) else t(first)]
    return out


def summary(g):
    """Counts and bounding box size, for logs and reports: never a coordinate."""
    pts = [p for z in g["zones"] for p in z["poly"]] + [p for x in g["paths"] + g["nogo"] for p in x["poly"]]
    size = [round((max(v) - min(v)) / 1000, 1) for v in zip(*pts)] if pts else [0, 0]
    return {"zones": len(g["zones"]), "zone_points": sum(len(z["poly"]) for z in g["zones"]),
            "paths": len(g["paths"]), "nogo": len(g["nogo"]), "spots": len(g["spots"]), "points": len(g["points"]),
            "boundary_points": len(g["boundary"]),
            "dock": g["dock"] is not None, "size_m": size}


OBSTACLES_MAX = 500
TRAIL_MAX = 20000  # points kept for one task; older ones are dropped first


def obstacles(value):
    """[{id, type, poly}] in mm from an OBS reply, at most OBSTACLES_MAX; [] for anything else."""
    rows = value.get("obstacle") if isinstance(value, dict) else None
    out = []
    for o in rows if isinstance(rows, list) else ():
        if isinstance(o, dict) and type(o.get("id")) is int and isinstance(o.get("data"), list):
            poly = [[p[0] * SCALE, p[1] * SCALE] for p in o["data"]
                    if isinstance(p, list) and len(p) == 2 and all(type(v) is int for v in p)]
            if poly:
                out.append({"id": o["id"], "type": o.get("type") if type(o.get("type")) is int else None,
                            "poly": poly})
        if len(out) >= OBSTACLES_MAX:
            break
    return out


def segments(points):
    """[{"poly": [[x, y], ...]}] from trail points with None as breaks (single points are dropped)."""
    out, cur = [], []
    for p in points:
        if p is None:
            cur = []
        else:
            if not cur:
                out.append({"poly": cur})
            cur.append(p)
    return [s for s in out if len(s["poly"]) > 1]
