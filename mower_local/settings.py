"""Settings the add-on shows: picked out of CFG, the PRE record and the schedule document. Pure functions.

CFG (keys measured on the A1 Pro, shapes from the cloud integration): a dict of keys. Only these are kept, every
other key (serial-like ids, ...) is dropped here:
  WRP [on, hours to wait after rain, sensitivity]     rain protection
  FDP 0 or 1                                           frost protection (back to the station at low temperature)
  DND, LOW [on, start, end], minutes after midnight   do not disturb, low speed at night; a window ending before it
                                                       starts runs over midnight
  BAT [recharge %, resume %, resume after charging, charging window on, start, end]
  ATA [lift alarm, off-map alarm, location report(, PIN)]
  BP [on, days]                                        continue from the stop point
  LIT [window on, start, end, standby, working, charging, error(, fill)]   lights
  VOICE [regular, work status, special, errors]        voice prompts
  LANG [text language, voice language]                 indexes into LANGUAGES
  VOL 0-100, CLS child lock, PATH obstacle avoidance on paths, PROT navigation path (0 direct, 1 varied),
  STUN back to the station after an hour idle, AOP obstacle photos (no camera on the A1 Pro)
  MSG_ALERT [anomaly, error, task, consumables]        which messages the app is sent (relay 12 Dec)
  TIME an IANA time zone name, "Europe/Paris"         the mower's time zone
PRE read of a map (region 0, the map-wide record), a list of ints: [version, map index, region, efficiency
  (0 standard, 1 efficient), cutting height in mm, direction mode, direction angle, ...].
Schedule document (SCHDIV3 then SCHDDV3): {"d": [[slot, enabled, name(, base64 tasks)], ...], "v": version}. A task
  in the blob: 0xAA, length, week day << 4 | type, start minutes (low byte, then low nibble of the next byte), one
  byte, the zone ids, 0xED. Week day 0 is Sunday; type 0 all area, 1 zones, 2 edges, 3 patrol.
"""
import base64
import binascii

from .tables import TIME_ZONE, VOICE_CODES

KEPT = ("WRP", "FDP", "DND", "LOW", "BAT", "ATA", "BP", "LIT", "VOICE", "LANG", "VOL", "CLS", "PATH", "PROT",
        "STUN", "AOP", "MSG_ALERT", "TIME", "DLS", "WRF")
LISTS = {"DND": 3, "LOW": 3, "BAT": 6, "ATA": 3, "BP": 2, "LIT": 7, "VOICE": 4, "LANG": 2, "MSG_ALERT": 4}  # least length
MESSAGE_TYPES = ("anomaly", "error", "task", "consumables")  # MSG_ALERT slots, in the app's order

LANGUAGES = ("English", "Chinese", "German", "French", "Italian", "Spanish", "Portuguese", "Norwegian", "Swedish",
             "Danish", "Finnish", "Dutch", "Turkish", "Polish", "Russian", "Lithuanian")
VOICE_BUILT_IN = (0, 1)  # English and Chinese ship on the mower: the app writes LANG without a download
VOICE_HOST = "https://static.tsingting.tech"


def voice_folder(model):
    """The vendor host's product folder: p2255 for Dreame, g2405 otherwise (the plugin's isDreame test); shortcut:
    the MOVA folder is the plugin's, untested on a MOVA mower."""
    return "p2255" if model.startswith("dreame.") else "g2405"


def voice_url(model, index):
    """The voice pack archive the vendor app has the mower fetch."""
    return f"{VOICE_HOST}/{voice_folder(model)}/audio_ogg/{VOICE_CODES[index]}.tar.gz"


DIRECTION = ("fixed", "criss-cross", "chequerboard")
TURNING = ("efficient", "lawn care")
CONSUMABLES = (("blades", 6000), ("brush", 30000), ("maintenance", 3600))  # name, full life in minutes
DAYS = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
TASK_TYPES = ("all_area", "zones", "edges", "patrol")
EFFICIENCY = ("standard", "efficient")


def _ints(v, n):
    return isinstance(v, list) and len(v) >= n and all(type(x) is int for x in v[:n])


def pick(cfg):
    """The kept keys of a CFG reply, values checked; anything else is dropped."""
    out = {}
    if not isinstance(cfg, dict):
        return out
    if _ints(cfg.get("WRP"), 2):
        w = cfg["WRP"]
        out["WRP"] = [w[0], w[1], w[2] if len(w) > 2 and type(w[2]) is int else 0]
    if type(cfg.get("FDP")) is int:
        out["FDP"] = cfg["FDP"]
    for key, n in LISTS.items():
        if _ints(cfg.get(key), n) and len(cfg[key]) <= 16:
            out[key] = list(cfg[key])  # kept whole: a write of ATA must carry the extra slots back
    for key in ("FDP", "VOL", "CLS", "PATH", "PROT", "STUN", "AOP", "DLS", "WRF"):
        if type(cfg.get(key)) in (int, bool):  # the A1 Pro sends PATH as a JSON bool
            out[key] = int(cfg[key])
    if isinstance(cfg.get("TIME"), str) and TIME_ZONE.fullmatch(cfg["TIME"]):
        out["TIME"] = cfg["TIME"]
    return out


def hhmm(minutes):
    return f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"


def parse_window(text):
    """[start, end] minutes from "HH:MM-HH:MM", or None."""
    if not isinstance(text, str) or len(text) > 16:
        return None
    try:
        parts = [[int(n) for n in t.strip().split(":")] for t in text.split("-")]
    except ValueError:
        return None
    if len(parts) != 2 or any(len(p) != 2 or not (0 <= p[0] < 24 and 0 <= p[1] < 60) for p in parts):
        return None
    return [parts[0][0] * 60 + parts[0][1], parts[1][0] * 60 + parts[1][1]]


def _name(names, i):
    return names[i] if 0 <= i < len(names) else f"code_{i}"


def preference(record):
    """The PRE record by name, or {}. Slots a short record lacks are left out."""
    if not _ints(record, 16) and not _ints(record, 5):
        return {}
    out = {"cutting_height_cm": record[4] / 10,
           "mowing_mode": "rush" if record[3] == 3 else _name(EFFICIENCY, record[3])}
    if _ints(record, 16):
        out.update({"direction": _name(DIRECTION, record[5]), "direction_angle": record[6],
                    "edge_mowing": bool(record[7]), "edge_obstacle_avoidance": bool(record[9]),
                    "edge_laps": record[11], "obstacle_avoidance": bool(record[12]),
                    "obstacle_height_cm": record[13], "obstacle_distance_cm": record[14]})
        out["edgemaster"] = bool(record[10])
        out["ai_obstacles"] = {k: bool(record[15] >> i & 1) for i, k in enumerate(("humans", "animals", "objects"))}
    if _ints(record, 17):
        out["safe_edge"] = bool(record[16])
    if _ints(record, 19):
        out["obstacle_sensitivity"] = _name(OBSTACLE_SENSITIVITY, record[17])
        out["trimmer"] = _name(TRIMMER, record[18])
    if _ints(record, 20):
        out["turning"] = _name(TURNING, record[19])
    return out


# PRE fields Home Assistant may change: name -> (slot, how a value is read from text)
PRE_FIELDS = {"cutting_height": 4, "mowing_mode": 3, "direction": 5, "direction_angle": 6, "edge_mowing": 7,
              "edge_obstacle_avoidance": 9, "obstacle_avoidance": 12, "obstacle_height": 13,
              "obstacle_distance": 14, "safe_edge": 16, "turning": 19, "edgemaster": 10, "ai_obstacles": 15,
              "obstacle_sensitivity": 17, "trimmer": 18}
OBSTACLE_SENSITIVITY = ("off", "low", "medium", "high")
TRIMMER = ("not installed", "close", "edge")
PRE_NAMES = {3: EFFICIENCY, 5: DIRECTION, 17: OBSTACLE_SENSITIVITY, 18: TRIMMER, 19: TURNING}
RAIN_SENSITIVITY = ("low", "medium", "high")
# PRE fields only some models have (capabilities.py)
PRE_CAPS = {"edgemaster": "cap:edgemaster", "ai_obstacles": "cap:ai_obstacles",
            "obstacle_sensitivity": "cap:obstacle_sensitivity", "trimmer": "cap:trimmer", "turning": "cap:steering"}


def pre_allowed(field, v, keys):
    """True when this model (keys: robot.keys()) has the PRE field and value: rush and heights over 7 cm need four
    wheel drive; named slots stay within their names (the guard lets the record's other values through as read)."""
    cap = PRE_CAPS.get(field) or ("cap:four_wd" if field == "mowing_mode" and v == 3
                                  or field == "cutting_height" and v > 70 else None)
    slot = PRE_FIELDS.get(field)
    if slot in (17, 18) and not 0 <= v < len(PRE_NAMES[slot]):
        return False
    return cap is None or cap in keys
# VOICE slots, one switch each, in the app's order
VOICE_PROMPTS = ("regular", "work_status", "special_status", "errors")


def pre_value(field, value):
    """The slot and int value for one PRE field from an int, a bool or a name, or None."""
    slot = PRE_FIELDS.get(field)
    if slot is None:
        return None
    if isinstance(value, str):
        if slot == 3 and value == "rush":  # four-wheel-drive models
            return 3, 3
        if slot in PRE_NAMES and value in PRE_NAMES[slot]:
            return slot, PRE_NAMES[slot].index(value)
        if value in ("ON", "OFF"):
            return slot, int(value == "ON")
        try:
            value = float(value)
        except ValueError:
            return None
    if type(value) is bool:
        return slot, int(value)
    if type(value) is float:
        if slot == 4:  # cutting height arrives in cm from Home Assistant
            value = value * 10
        if not value.is_integer():
            return None
        value = int(value)
    return (slot, value) if type(value) is int else None


def consumables(value):
    """[{name, used_min, life_pct}] from a CMS reply, or None."""
    v = value.get("value") if isinstance(value, dict) else None
    if not _ints(v, 3):
        return None
    return [{"name": name, "used_min": v[i], "life_pct": max(0, round(100 * (life - v[i]) / life))}
            for i, (name, life) in enumerate(CONSUMABLES)]


def totals(value):
    """{area_m2, time_min, count, since} from a MIHIS reply, or None."""
    if not isinstance(value, dict) or not all(type(value.get(k)) in (int, float) for k in ("area", "time", "count")):
        return None
    since = value.get("start")
    return {"area_m2": value["area"], "time_min": value["time"], "count": value["count"],
            "since": since if type(since) is int else None}


def encode_task(day, kind, start, elements=()):
    """One schedule frame, as the vendor plugin's encodeScheduleTask builds it: 0xAA, length, day << 4 | type, start
    low byte, element count low nibble << 4 | start >> 8, count >> 4, the elements (zone ids, or zone and side pairs
    for edges, where count is the number of bytes), 0xED. Day 0 is Sunday; start in minutes after midnight."""
    n = len(elements)
    body = [day << 4 | kind, start & 0xFF, (n & 0x0F) << 4 | start >> 8, n >> 4, *elements]
    return bytes([0xAA, len(body) + 3, *body, 0xED])


def _tasks(blob):
    out, i = [], 0
    while i + 7 <= len(blob) and blob[i] == 0xAA:
        n = blob[i + 1]
        if n < 7 or i + n > len(blob):
            break
        kind, day = blob[i + 2] & 0x0F, blob[i + 2] >> 4
        task = {"day": DAYS[day] if day < 7 else f"day_{day}",
                "type": TASK_TYPES[kind] if kind < len(TASK_TYPES) else f"type_{kind}",
                "start": hhmm(blob[i + 3] | (blob[i + 4] & 0x0F) << 8)}
        if kind == 1:
            task["zones"] = list(blob[i + 6:i + n - 1])
        elif kind == 2:
            e = blob[i + 6:i + n - 1]
            task["edges"] = [[e[j], e[j + 1]] for j in range(0, len(e) - 1, 2)]
        out.append(task)
        i += n
    return out if i == len(blob) else None  # a frame not readable here: a rewrite from the list would drop it


def schedules(document):
    """[{slot, enabled, name, tasks}] from a schedule document, or None when it is not one."""
    plans = document.get("d") if isinstance(document, dict) else None
    if not isinstance(plans, list):
        return None
    out = []
    for p in plans:
        if not (isinstance(p, list) and len(p) >= 3 and type(p[0]) is int):
            continue
        tasks = []
        if len(p) > 3 and isinstance(p[3], str) and p[3]:
            try:
                tasks = _tasks(base64.b64decode(p[3], validate=True))
            except (binascii.Error, ValueError):
                tasks = None  # stored but not readable here
        out.append({"slot": p[0], "enabled": bool(p[1]), "name": p[2] if isinstance(p[2], str) else "",
                    "tasks": tasks})
    return out
