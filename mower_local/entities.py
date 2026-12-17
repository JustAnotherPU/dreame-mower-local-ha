"""Entity states and attributes from the Robot. Pure functions; discovery.py publishes them.

Every state is a string payload; "None" makes a Home Assistant MQTT sensor unknown, "none" does the same for the
lawn_mower activity. Nothing here invents a value: what the mower did not report stays unknown.
"""
import json

from . import capabilities, codes, mapdata, settings, tables

UNKNOWN = "None"
DOCKED = (6, 13)  # 2:1 charging, charged


def _int(cache, pair):
    v = cache.get(pair)
    return v if type(v) is int else None


def activity(cache):
    status = _int(cache, tables.STATUS)
    return tables.ACTIVITY.get(status, "none") if status is not None else "none"


def status_name(cache):
    status = _int(cache, tables.STATUS)
    return UNKNOWN if status is None else tables.STATUS_NAMES.get(status, f"code_{status}")


def _text(v):
    return UNKNOWN if v is None else str(v)


def _onoff(v):
    return UNKNOWN if v is None else ("ON" if v else "OFF")


def position(robot):
    """{x, y, a, source} in the map frame, or None. Docked, the station's position stands in (source "dock"): the
    mower answers MPOS with zeros there."""
    garden = robot.garden
    if _int(robot.cache, tables.STATUS) in DOCKED and garden and garden.get("dock"):
        return {**garden["dock"], "source": "dock"}
    p = robot.position
    return None if p is None else {k: p[k] for k in ("x", "y", "a", "source")}


def current_zone(robot):
    """(zone id, name) of the zone being mowed, or (None, None)."""
    zone = robot.progress["zone"] if robot.progress else None
    if zone is None:  # 2:56: {"status": [[zone id, code], ...]}, code 0 while that zone is mowed
        rows = robot.cache.get(tables.ZONE_STATUS)
        rows = rows.get("status") if isinstance(rows, dict) else None
        zone = next((r[0] for r in rows or () if isinstance(r, list) and len(r) == 2 and r[1] == 0
                     and type(r[0]) is int), None)
    if zone is None:
        return None, None
    names = {z["id"]: z["name"] for z in (robot.garden or {}).get("zones", ())}
    return zone, names.get(zone)


TRAIL_ATTR = 200  # trail points in the position sensor's attributes (the whole trail is on /api/garden)
HISTORY_ATTR = 20  # missions in the last-mission sensor's attributes
WEEK_ATTR = 2048  # bytes of the raw weekly statistics kept as attributes


def codes_now(robot):
    """Device codes set now: from the heartbeat when it is trusted, else None."""
    return robot.active_codes if robot.heartbeat() is not None else None


def zone_status(robot):
    """[{id, state}] from the 2:56 push: queued, mowing, done, paused (other codes by number)."""
    rows = robot.cache.get(tables.ZONE_STATUS)
    rows = rows.get("status") if isinstance(rows, dict) else None
    names = {-1: "queued", 0: "mowing", 2: "done", 4: "paused"}
    return [{"id": r[0], "state": names.get(r[1], f"code_{r[1]}")} for r in rows or ()
            if isinstance(r, list) and len(r) == 2 and all(type(v) is int for v in r)][:tables.MAX_ZONES]


def card_extras(robot):
    """Keys /api/garden adds to the garden JSON for the card; all in the garden's frame (mm, y up)."""
    return {"trail": mapdata.segments(robot.trail), "obstacles": robot.obstacles, "zone_status": zone_status(robot),
            "position": position(robot), "wifi_map": robot.wifi_map}


def _cfg(robot, key, i=None):
    v = robot.settings.get(key)
    if i is None:
        return v
    return v[i] if isinstance(v, list) and len(v) > i else None


def _life(robot, name):
    c = next((x for x in robot.consumables or () if x["name"] == name), None)
    return None if c is None else c["life_pct"]


def states(robot):
    """{suffix: payload} for every entity in discovery.ENTITIES."""
    cache, hb, cfg, pref, prog = robot.cache, robot.heartbeat(), robot.settings, robot.preference, robot.progress
    pos = position(robot)
    zone, zone_name = current_zone(robot)
    rain, dnd = cfg.get("WRP"), cfg.get("DND")
    plans = robot.schedules
    now = codes_now(robot)
    worst = codes.worst([c for c in now if not codes.is_info(c)]) if now is not None else None  # info is no error
    announced = _int(cache, tables.ERROR)
    totals = robot.totals or {}
    last = robot.worklog[-1] if robot.worklog else None
    lives = [_life(robot, n) for n, _ in settings.CONSUMABLES]
    due = None if robot.consumables is None and now is None else (
        any(v == 0 for v in lives if v is not None) or any(c in (28, 29, 30) for c in now or ()))
    plan_on = {p["slot"]: p["enabled"] for p in plans or ()}
    return {
        # no 2:1 yet (relay mode after a restart: it waits for a push): a trusted heartbeat still says "in station"
        "mower": "docked" if _int(cache, tables.STATUS) is None and hb is not None and hb.docking == "in_station"
        else activity(cache),
        "battery": _text(robot.battery()),
        "status": status_name(cache),
        "error": _text(worst if now is not None and worst is not None else (
            0 if now is not None or (announced is not None and codes.is_info(announced)) else announced)),
        "problem": UNKNOWN if now is None else ("none" if worst is None else codes.describe(worst)["name"]),
        "charging": _text(_int(cache, tables.CHARGING)),
        "task": _text(hb and hb.task),
        "wifi_signal": _text(hb and hb.wifi_dbm),
        "remaining_minutes": UNKNOWN,  # no field for it in this mower's heartbeat (heartbeat.py)
        "firmware": _text(robot.firmware),
        "online": "ON" if robot.online else "OFF",
        "bluetooth": _onoff(cache.get(tables.BLUETOOTH)) if type(cache.get(tables.BLUETOOTH)) is bool else UNKNOWN,
        "position": UNKNOWN if pos is None else f"{pos['x']},{pos['y']}",
        "progress": _text(prog and prog["progress"]),
        "mowed_area": _text(prog and prog["mowed_m2"]),
        "current_zone": _text(zone_name or zone),
        "rain_protection": _onoff(rain and rain[0]),
        "frost_protection": _onoff(cfg.get("FDP")),
        "do_not_disturb": _onoff(dnd and dnd[0]),
        "cutting_height": _text(pref.get("cutting_height_cm")),
        "mowing_mode": _text(pref.get("mowing_mode")),
        "direction": _text(pref.get("direction")),
        "edge_mowing": _onoff(pref.get("edge_mowing")),
        "obstacle_avoidance": _onoff(pref.get("obstacle_avoidance")),
        "turning": _text(pref.get("turning")),
        "preference_mode": UNKNOWN if robot.per_zone is None else ("per zone" if robot.per_zone else "map-wide"),
        "schedules": UNKNOWN if plans is None else str(sum(p["enabled"] for p in plans)),
        "map_items": UNKNOWN if robot.garden is None else str(sum(len(robot.garden.get(k) or ())
                                                                  for k in ("nogo", "spots", "points"))),
        "blades_life": _text(lives[0]),
        "brush_life": _text(lives[1]),
        "maintenance_life": _text(lives[2]),
        "maintenance_due": _onoff(due),
        **{name: _onoff(on) for name, on in robot.alerts.items()},
        "total_area": _text(totals.get("area_m2")),
        "total_time": _text(None if totals.get("time_min") is None else round(totals["time_min"] / 60, 1)),
        "total_missions": _text(totals.get("count")),
        "last_mission": _text(last and last.get("result")),
        "weekly": _text(None),
        "lift_alarm": _onoff(_cfg(robot, "ATA", 0)),
        "child_lock": _onoff(_cfg(robot, "CLS")),
        "path_avoidance": _onoff(_cfg(robot, "PATH")),
        "navigation_path": UNKNOWN if _cfg(robot, "PROT") is None else ("varied" if _cfg(robot, "PROT") else "direct"),
        "auto_recharge": _onoff(_cfg(robot, "STUN")),
        "ai_obstacle_photos": _onoff(_cfg(robot, "AOP")),
        "night_low_speed": _onoff(_cfg(robot, "LOW", 0)),
        "lights": _onoff(_cfg(robot, "LIT", 0)),
        "volume": _text(_cfg(robot, "VOL")),
        "voice_prompts": UNKNOWN if _cfg(robot, "VOICE") is None else str(sum(map(bool, _cfg(robot, "VOICE")))),
        "language": UNKNOWN if _cfg(robot, "LANG", 1) is None else _name(settings.LANGUAGES, _cfg(robot, "LANG", 1)),
        "charging_window": _onoff(_cfg(robot, "BAT", 3)),
        "rain_hold": _onoff(robot.rain_hold()),
        "pin_locked": _onoff(None if robot.heartbeat() is None else robot.heartbeat().pin_locked),
        "camera_on": _onoff(None if robot.heartbeat() is None else robot.heartbeat().camera_on),
        "relay_last_from_app": _relay_last(robot)["summary"],
        "continue_from_stop": _onoff(_cfg(robot, "BP", 0)),
        "map3d_progress": _text(robot.map3d["progress"]),
        "wifi_network": _text(robot.wifi and robot.wifi["current"]),
        "time_zone": _text(cfg.get("TIME")),
        "set_rain": _onoff(rain and rain[0]),
        "set_rain_delay": _text(rain and rain[1]),
        "set_frost": _onoff(cfg.get("FDP")),
        "set_dnd": _onoff(dnd and dnd[0]),
        "set_dnd_window": _window(dnd),
        "set_lift_alarm": _onoff(_cfg(robot, "ATA", 0)),
        "set_off_map_alarm": _onoff(_cfg(robot, "ATA", 1)),
        "set_location_report": _onoff(_cfg(robot, "ATA", 2)),
        "set_rain_sensitivity": UNKNOWN if _cfg(robot, "WRP", 2) is None
        else _name(settings.RAIN_SENSITIVITY, _cfg(robot, "WRP", 2)),
        "set_fill_light": _onoff(_cfg(robot, "LIT", 7)),
        "cellular_signal": _text(None if hb is None else capabilities.bars(hb.lte)),
        "set_child_lock": _onoff(_cfg(robot, "CLS")),
        "set_path_avoidance": _onoff(_cfg(robot, "PATH")),
        "set_navigation_path": UNKNOWN if _cfg(robot, "PROT") is None else ("varied" if _cfg(robot, "PROT")
                                                                            else "direct"),
        "set_auto_recharge": _onoff(_cfg(robot, "STUN")),
        "set_daylight_saving": _onoff(_cfg(robot, "DLS")),
        "set_weather_forecast": _onoff(_cfg(robot, "WRF")),
        "set_ai_obstacle_photos": _onoff(_cfg(robot, "AOP")),
        "set_low_speed": _onoff(_cfg(robot, "LOW", 0)),
        "set_low_speed_window": _window(_cfg(robot, "LOW")),
        "set_lights": _onoff(_cfg(robot, "LIT", 0)),
        "set_voice_regular": _onoff(_cfg(robot, "VOICE", 0)),
        "set_voice_work_status": _onoff(_cfg(robot, "VOICE", 1)),
        "set_voice_special_status": _onoff(_cfg(robot, "VOICE", 2)),
        "set_voice_errors": _onoff(_cfg(robot, "VOICE", 3)),
        "set_messages_anomaly": _onoff(_cfg(robot, "MSG_ALERT", 0)),
        "set_messages_error": _onoff(_cfg(robot, "MSG_ALERT", 1)),
        "set_messages_task": _onoff(_cfg(robot, "MSG_ALERT", 2)),
        "set_messages_consumables": _onoff(_cfg(robot, "MSG_ALERT", 3)),
        "set_volume": _text(_cfg(robot, "VOL")),
        "set_charging_window": _onoff(_cfg(robot, "BAT", 3)),
        "set_recharge_at": _text(_cfg(robot, "BAT", 0)),
        "set_resume_at": _text(_cfg(robot, "BAT", 1)),
        "set_resume_after_charging": _onoff(_cfg(robot, "BAT", 2)),
        "set_text_language": UNKNOWN if _cfg(robot, "LANG", 0) is None else _name(settings.LANGUAGES,
                                                                                    _cfg(robot, "LANG", 0)),
        "set_voice_language": UNKNOWN if _cfg(robot, "LANG", 1) is None else _name(settings.LANGUAGES,
                                                                                     _cfg(robot, "LANG", 1)),
        "set_charging_window_time": _window(None if _cfg(robot, "BAT") is None else [0] + _cfg(robot, "BAT")[4:6]),
        "set_continue_from_stop": _onoff(_cfg(robot, "BP", 0)),
        "set_schedule_1": _onoff(plan_on.get(0)),
        "set_schedule_2": _onoff(plan_on.get(1)),
        "set_cutting_height": _text(pref.get("cutting_height_cm")),
        "set_mowing_mode": _text(pref.get("mowing_mode")),
        "set_direction": _text(pref.get("direction")),
        "set_direction_angle": _text(pref.get("direction_angle")),
        "set_edge_mowing": _onoff(pref.get("edge_mowing")),
        "set_obstacle_avoidance": _onoff(pref.get("obstacle_avoidance")),
        "set_obstacle_height": _text(pref.get("obstacle_height_cm")),
        "set_obstacle_distance": _text(pref.get("obstacle_distance_cm")),
        "set_edge_obstacle_avoidance": _onoff(pref.get("edge_obstacle_avoidance")),
        "set_safe_edge": _onoff(pref.get("safe_edge")),
        "set_turning": _text(pref.get("turning")),
        "set_edgemaster": _onoff(pref.get("edgemaster")),
        "set_obstacle_sensitivity": _text(pref.get("obstacle_sensitivity")),
        "set_trimmer": _text(pref.get("trimmer")),
    }


def _name(names, i):
    return names[i] if type(i) is int and 0 <= i < len(names) else f"code_{i}"


def _window(record):
    """"HH:MM-HH:MM" from [on, start, end], or unknown."""
    if not isinstance(record, list) or len(record) < 3:
        return UNKNOWN
    return f"{settings.hhmm(record[1])}-{settings.hhmm(record[2])}"


def _relay_last(robot):
    """Time and summary only: the full command and reply (a PIN, a map) stay on the /relay page and in the files."""
    last = robot.recorder.last() if robot.recorder is not None else None
    return {"at": last["at"], "summary": last["summary"]} if last else {"summary": "none"}


def attributes(robot):
    """{suffix: dict} for the entities that carry attributes."""
    pos, (zone, zone_name) = position(robot), current_zone(robot)
    rain, dnd, prog = robot.settings.get("WRP"), robot.settings.get("DND"), robot.progress
    hb = robot.heartbeat()
    now = codes_now(robot)
    trail = [p for p in robot.trail if p is not None][-TRAIL_ATTR:]
    week = robot.cache.get(tables.WEEK)
    week = week if isinstance(week, dict) and len(json.dumps(week)) <= WEEK_ATTR else {}
    bat, low, lit = robot.settings.get("BAT"), robot.settings.get("LOW"), robot.settings.get("LIT")
    return {
        "relay_last_from_app": _relay_last(robot),
        "position": {**(pos or {}), "trail": trail, "trail_points": len(robot.trail),
                     "obstacles": len(robot.obstacles)},
        "progress": {**({} if not prog else {"zone_area_m2": prog["zone_area_m2"], "task_id": prog["task_id"]}),
                     "zones": zone_status(robot), "stop_points": robot.stop_points or []},
        "current_zone": {} if zone is None else {"zone_id": zone, "name": zone_name},
        "problem": {"active": [codes.describe(c) for c in now or ()],
                    "last_announced": None if robot.last_code is None else codes.describe(robot.last_code)},
        "rain_protection": {} if not rain else {"delay_hours": rain[1], "sensitivity": rain[2],
                                                "hold_until": robot.rain_until or None},
        "do_not_disturb": {} if not dnd else {"start": settings.hhmm(dnd[1]), "end": settings.hhmm(dnd[2])},
        "schedules": {"plans": robot.schedules or [], "can_edit": robot.settings_write and robot.schedule_edit},
        "map_items": map_items(robot),
        "task": {} if hb is None else {"location": hb.location, "docking": hb.docking, "wifi_dbm": hb.wifi_dbm},
        "obstacle_avoidance": {k: robot.preference[k] for k in ("obstacle_height_cm", "obstacle_distance_cm",
                                                                "edge_obstacle_avoidance") if k in robot.preference},
        "direction": {"angle": robot.preference.get("direction_angle")},
        "preference_mode": {"zones": {str(k): v for k, v in robot.zone_preferences.items()}},
        "blades_life": _used(robot, "blades"), "brush_life": _used(robot, "brush"),
        "maintenance_life": _used(robot, "maintenance"),
        "total_area": {"since": (robot.totals or {}).get("since")},
        "last_mission": {**(robot.worklog[-1] if robot.worklog else {}),
                         "history": list(robot.worklog)[-HISTORY_ATTR:][::-1]},
        "weekly": week,
        "night_low_speed": {} if not low else {"start": settings.hhmm(low[1]), "end": settings.hhmm(low[2])},
        "lights": {} if not lit else {"start": settings.hhmm(lit[1] % 1440), "end": settings.hhmm(lit[2] % 1440),
                                      "standby": bool(lit[3]), "working": bool(lit[4]), "charging": bool(lit[5]),
                                      "error": bool(lit[6])},
        "voice_prompts": {} if not robot.settings.get("VOICE") else dict(zip(
            ("regular", "work_status", "special_status", "errors"), map(bool, robot.settings["VOICE"]))),
        "charging_window": {} if not bat else {"recharge_at_pct": bat[0], "resume_at_pct": bat[1],
                                               "resume_after_charging": bool(bat[2]), "start": settings.hhmm(bat[4]),
                                               "end": settings.hhmm(bat[5])},
        "continue_from_stop": {} if not robot.settings.get("BP") else {"days": robot.settings["BP"][1]},
        "wifi_signal": {} if not robot.wifi_map else {"coverage_map": robot.wifi_map},
        "map3d_progress": {"state": robot.map3d["state"], "on_mower": robot.map3d["exists"],
                           "file_received": robot.map3d["file"] is not None, "file": robot.map3d["file"]},
        "wifi_network": {"networks": robot.wifi["networks"] if robot.wifi else []},
    }


def map_items(robot):
    """What a dashboard needs to draw and edit the map's own items: no lawn outline and no path, which are long and
    which only a new mapping changes (GET /api/garden has them)."""
    g = robot.garden or {}
    return {"can_edit": robot.map_edit, "map_id": g.get("map_id"),
            "zones": [{"id": z["id"], "name": z["name"]} for z in g.get("zones") or ()],
            **{k: list(g.get(k) or ()) for k in ("nogo", "spots", "points", "edges")}}


def _used(robot, name):
    c = next((x for x in robot.consumables or () if x["name"] == name), None)
    return {} if c is None else {"used_hours": round(c["used_min"] / 60, 1),
                                 "counted_since_read_min": robot.counts.get("added_min", 0)}
