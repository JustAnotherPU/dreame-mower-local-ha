"""Home Assistant to mower: commands and settings writes arriving on the MQTT topics discovery.py subscribes to.

The session subscribes only to the topics of the options that are on, but this module does not rely on that: every
command still goes through the Robot and so through the guard, which refuses commands while `commands` is off,
writes while `settings_write` is off and map edits while `map_edit` is off. Payloads are parsed into fixed values
here (an action name from a table, ids checked against the loaded map, numbers against a range, points from the
garden's millimetres to the metres map edits take); the only strings that reach the mower are map and zone names,
1 to 24 printable characters. Every command is logged, with its outcome. One command at a time.
"""
import contextlib
import asyncio
import inspect
import json
import logging

from . import codes, discovery, settings, tables
from .broker import RobotOffline
from .ble_link import LinkDown
from .guard import Denied, fits
from .robot import RobotError

log = logging.getLogger(__name__)

URGENT = ("stop", "pause", "dock")
PAYLOAD_MAX = 4096
ERRORS = (Denied, RobotOffline, RobotError, TimeoutError, LinkDown)
BUTTONS = ("start", "pause", "dock", "stop", "find", "resume", "stop_returning", "relocate")
JSON_COMMANDS = BUTTONS + ("mow_zones", "mow_edges", "mow_spots", "go_to_point", "switch_map", "clear_error",
                           "make_3d_map")
JSON_WRITES = ("write", "set_preference", "set_schedule", "reset_consumable", "set_power", "set_schedule_start",
               "set_schedule_tasks", "set_time_zone")
SCHEDULE_MODES = {"all_area": 0, "zones": 1, "edges": 2}
STALE_WAIT = 15.0  # s: a start or other non-urgent command that queued longer than this is dropped, not run late
JSON_ANY = ("task", "read", "joystick")  # any allowlisted opcode or read key, the answer as a reply event;
                                          # joystick frames over Bluetooth
DEDICATED = (10, 16, 201, 204, 222) + tables.EDIT_OPS  # tasks that only run inside their own flow
JSON_EDITS = ("rename_map", "set_nogo", "set_spot_area", "delete_item", "rename_zone", "split_zone", "merge_zones",
              "set_maintenance_point", "set_ignore_area")
ITEM_TYPES = {"zone": 0, "nogo": 0, "path": 0, "spot": 1, "point": 3, "ignore_area": 4}  # 218 delete types
NOGO_SHAPES = {"line": (1, 2), "rectangle": (2, 4), "circle": (3, 1)}  # shape -> (type, corners)
ON_OFF = {"ON": 1, "OFF": 0}


class Refused(ValueError):
    pass


def _ids(v, what, lo=1, hi=100000, n=(1, 32)):
    if not isinstance(v, list) or not n[0] <= len(v) <= n[1] or not all(type(x) is int and lo <= x <= hi for x in v) \
            or len(set(v)) != len(v):
        raise Refused(f"{what}: a list of distinct ids")
    return v


def _metres(point):
    """A [x, y] point in the garden frame (mm) as metres, rounded to 0.01."""
    if not (isinstance(point, list) and len(point) == 2 and all(type(v) in (int, float) for v in point)
            and all(abs(v) <= 2_000_000 for v in point)):
        raise Refused("points are [x, y] in millimetres")
    return [round(v / 1000, 2) for v in point]


def _onoff(text):
    if text not in ON_OFF:
        raise Refused("send ON or OFF")
    return ON_OFF[text]


class Commands:
    def __init__(self, robot):
        self.robot = robot
        self._lock = asyncio.Lock()
        self._tasks = set()

    def handle(self, topic, payload):
        """Entry point from the MQTT session: synchronous, never raises; the work runs in a task."""
        try:
            job = self.parse(topic, payload)
        except Refused as e:
            log.warning("command on %s refused: %s", topic, e)
            return
        except Exception as e:  # never let a malformed payload end the MQTT session
            log.warning("command on %s not understood: %s", topic, type(e).__name__)
            return
        if job is None:
            return
        task = asyncio.get_running_loop().create_task(self._run(*job))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def parse(self, topic, payload):
        """(kind, name, arg) for a command topic and payload, None for a topic that is not ours, or raise Refused."""
        if not isinstance(payload, bytes) or len(payload) > PAYLOAD_MAX:
            raise Refused("payload too large")
        did = self.robot.broker.did
        base = discovery.base_topic(did) if did is not None else None
        if topic == discovery.COMMAND_TOPIC:
            return self._json(payload)
        if base is None or not topic.startswith(base + "/"):
            return None
        rest = topic[len(base) + 1:]
        if rest in ("mower/start", "mower/pause", "mower/dock") or \
                rest.startswith("command/") and rest[8:] in BUTTONS:
            return "command", rest.split("/")[1], None
        if rest == "command/clear_error":
            return "clear_errors", None, None
        if rest == "command/mow_despite_rain":
            return "call", "mow_despite_rain", {}
        if rest == "command/make_3d_map":
            return "command", "make_3d_map", None  # the current map
        if rest.startswith("set/"):
            return self._set(rest[4:], payload.decode("utf-8", "replace").strip())
        return None

    # ------------------------------------------------------------ JSON on mower_local/command

    def _json(self, payload):
        try:
            msg = json.loads(payload)
        except (ValueError, RecursionError):
            raise Refused("not JSON") from None
        action = msg.get("action") if isinstance(msg, dict) else None
        if action not in JSON_COMMANDS + JSON_WRITES + JSON_EDITS + JSON_ANY:
            raise Refused("unknown action")
        args = {k: v for k, v in msg.items() if k != "action"}
        if action in BUTTONS:
            if args:
                raise Refused(f"{action} takes no other field")
            return "command", action, None
        return self._call(getattr(self, "_" + action), **args)

    def _call(self, fn, **kw):
        try:
            inspect.signature(fn).bind(**kw)
        except TypeError:
            raise Refused("unexpected fields") from None
        return fn(**kw)

    def _zone_ids(self):
        known = {z["id"] for z in (self.robot.garden or {}).get("zones", ())}
        if not known:
            raise Refused("no map read yet: zone ids cannot be checked")
        return known

    def _mow_zones(self, zones=None):
        zones = _ids(zones, "zones", hi=255)
        if not set(zones) <= self._zone_ids():
            raise Refused("zone id not on the current map")
        return "command", "mow_zones", zones

    def _mow_edges(self, edges=None):
        if not isinstance(edges, list) or not 1 <= len(edges) <= 64 or not all(
                isinstance(e, list) and len(e) == 2 and all(type(v) is int and 0 <= v <= 255 for v in e) for e in edges):
            raise Refused("edges: a list of [zone, contour] pairs")
        if not {e[0] for e in edges} <= self._zone_ids():
            raise Refused("zone id not on the current map")
        return "command", "mow_edges", edges

    def _mow_spots(self, spots=None):
        return "command", "mow_spots", _ids(spots, "spots")

    def _go_to_point(self, points=None):
        return "command", "go_to_point", _ids(points, "points", n=(1, 8))

    def _switch_map(self, map_id=None):
        if type(map_id) is not int or not 1 <= map_id <= 8:
            raise Refused("map_id: 1 to 8, as /api/garden numbers maps")
        return "command", "switch_map", map_id - 1

    def _make_3d_map(self, map_id=None):
        if map_id is not None and (type(map_id) is not int or not 1 <= map_id <= 8):
            raise Refused("map_id: 1 to 8, as /api/garden numbers maps, or leave it out for the current map")
        return "command", "make_3d_map", None if map_id is None else map_id - 1

    def _clear_error(self, code=None):
        if type(code) is not int or not 1 <= code <= 255:
            raise Refused("code: a device code number")
        return "command", "clear_error", code

    def _task(self, o=None, d=None, via=None):
        if type(o) is not int or o not in tables.TASKS and o not in tables.BLE_TASKS or o in DEDICATED:
            raise Refused("o: an allowlisted task opcode (map edits, the 3D map and voice packs have their own actions)")
        if via not in (None, "ble"):
            raise Refused('via: "ble" or leave it out')
        return "call", "json_task", {"o": o, "d": d, "via": via}  # the guard checks the option, p and d

    def _read(self, key=None, d=None, via=None):
        if not isinstance(key, str) or key not in tables.READS:
            raise Refused("key: an allowlisted read key")
        if via not in (None, "ble"):
            raise Refused('via: "ble" or leave it out')
        return "call", "json_read", {"key": key, "d": d, "via": via}

    def _joystick(self, v=None, w=None, cut=0):
        if not all(type(x) is int for x in (v, w)) or not -32768 <= v <= 32767 or not -32768 <= w <= 32767 \
                or cut not in (0, 1) or type(cut) is not int:
            raise Refused("v, w: whole numbers (the guard bounds them); cut: 0 or 1")
        return "command", "joystick", (v, w, cut)

    def _write(self, key=None, d=None):
        if not isinstance(key, str) or key in ("PRE", "CMS", "SCHDSV3", "ATA", "TIME") \
                or key in tables.SCHEDULE_WRITES or key == "BAT" and isinstance(d, dict) and d.get("type") == "power":
            raise Refused("key: a settings key (PRE, CMS, ATA, TIME, battery levels and schedules have their own "
                          "actions)")
        return "write", key, d  # the guard checks key and d against its allowlist

    def _set_time_zone(self, tz=None):
        if not isinstance(tz, str) or tables.TIME_ZONE.fullmatch(tz) is None:
            raise Refused("tz: an IANA time zone name such as Europe/Paris")
        return "call", "set_time_zone", {"tz": tz}

    def _set_preference(self, field=None, value=None, zone=0):
        if type(zone) is not int or zone != 0 and zone not in self._zone_ids():
            raise Refused("zone: 0 for the whole map, or a zone id on it")
        found = settings.pre_value(field, value)
        if found is None or not fits(found[1], tables.PRE_SLOTS[found[0]]):
            raise Refused(f"field: one of {', '.join(settings.PRE_FIELDS)}, with a valid value for it")
        self._model_allows(field, found[1])
        return "preference", field, (value, zone)

    def _model_allows(self, field, v):
        if not settings.pre_allowed(field, v, self.robot.keys()):
            raise Refused(f"{field}: this model has no such setting (or value)")

    def _model_has(self, cap):
        if cap not in self.robot.keys():
            raise Refused("this model has no such setting")

    def _set_schedule(self, slot=None, on=None):
        if type(slot) is not int or not 1 <= slot <= 8 or type(on) is not bool:
            raise Refused("slot (1, 2, ...) and on (true or false)")
        return "schedule", slot - 1, on

    def _set_power(self, recharge=None, resume=None, resume_after=None):
        return "call", "set_power", {"recharge": recharge, "resume": resume, "resume_after": resume_after}

    def _set_schedule_start(self, slot=None, task=None, start=None):
        minutes = settings.parse_window(f"{start}-00:00") if isinstance(start, str) else None
        if type(slot) is not int or not 1 <= slot <= 8 or type(task) is not int or not 1 <= task <= 64 \
                or minutes is None:
            raise Refused("slot (1, 2, ...), task (1, 2, ... in the order the Schedules sensor lists them) and start (HH:MM)")
        return "call", "set_schedule_start", {"slot": slot - 1, "task": task - 1, "minutes": minutes[0]}

    def _set_schedule_tasks(self, slot=None, tasks=None):
        if type(slot) is not int or not 1 <= slot <= 8 or not isinstance(tasks, list):
            raise Refused("slot (1, 2, ...) and tasks: a list, empty to clear the plan")
        frames = []
        for t in tasks:
            if not isinstance(t, dict) or set(t) - {"days", "start", "mode", "zones", "edges"}:
                raise Refused("each task: days, start, mode, and zones or edges")
            days, mode = t.get("days"), t.get("mode", "all_area")
            if not isinstance(days, list) or not all(isinstance(d, str) for d in days) or not isinstance(mode, str):
                raise Refused("days: a list of day names; mode: a string")
            window = settings.parse_window(f"{t.get('start')}-00:00") if isinstance(t.get("start"), str) else None
            if not isinstance(days, list) or not days or len(set(days)) != len(days) \
                    or not all(d in settings.DAYS for d in days) or window is None or mode not in SCHEDULE_MODES:
                raise Refused("days (sunday ... saturday), start (HH:MM), mode (all_area, zones or edges)")
            if mode == "zones":
                elements = _ids(t.get("zones"), "zones", hi=255, n=(1, 10))
            elif mode == "edges":
                edges = t.get("edges")
                if not isinstance(edges, list) or not 1 <= len(edges) <= 10 or not all(
                        isinstance(e, list) and len(e) == 2 and all(type(v) is int and 0 <= v <= 255 for v in e)
                        for e in edges) or len({tuple(e) for e in edges}) != len(edges):
                    raise Refused("edges: 1 to 10 distinct [zone, side] pairs")
                elements = [v for e in edges for v in e]
            elif "zones" in t or "edges" in t:
                raise Refused("zones and edges go with their mode")
            else:
                elements = []
            frames += [(settings.DAYS.index(d), SCHEDULE_MODES[mode], window[0], elements) for d in days]
        per_day = [(f[0], f[2]) for f in frames]
        if len(set(per_day)) != len(per_day) or any(sum(f[0] == d for f in frames) > 2 for d in range(7)):
            raise Refused("at most 2 tasks a day, at different start times (as the app)")
        return "call", "set_schedule_tasks", {"slot": slot - 1, "frames": frames}

    def _reset_consumable(self, name=None):
        if name not in [n for n, _ in settings.CONSUMABLES]:
            raise Refused("name: blades, brush or maintenance")
        return "reset", name, None

    def _rename_map(self, name=None):
        if not isinstance(name, str) or not 1 <= len(name) <= 24 or not name.isprintable():
            raise Refused("name: 1 to 24 printable characters")
        return "rename", None, name

    def _new_or_id(self, id):
        if id is not None and (type(id) is not int or not 1 <= id <= 100000):
            raise Refused("id: an existing item id, or leave it out for a new one")
        return -1 if id is None else id

    def _corners(self, points, n):
        if not isinstance(points, list) or len(points) != n:
            raise Refused(f"points: {n} [x, y] points in millimetres")
        return [_metres(p) for p in points]

    def _set_nogo(self, shape=None, points=None, id=None, radius=None):
        if shape not in NOGO_SHAPES:
            raise Refused("shape: line, rectangle or circle")
        kind, n = NOGO_SHAPES[shape]
        d = {"id": self._new_or_id(id), "type": kind, "points": self._corners(points, n), "radius": 0}
        if shape == "circle":
            if type(radius) not in (int, float) or not 500 <= radius <= 10000:
                raise Refused("radius: millimetres, 500 to 10000")
            d["radius"] = round(radius / 1000, 2)
        elif radius not in (None, 0):
            raise Refused("radius is for circles")
        return "edit", 215, d

    def _set_spot_area(self, points=None, id=None):
        return "edit", 214, {"id": self._new_or_id(id), "points": self._corners(points, 4)}

    def _set_ignore_area(self, points=None, id=None):
        return "edit", 234, {"id": self._new_or_id(id), "type": 0, "points": self._corners(points, 4)}

    def _set_maintenance_point(self, point=None, heading=0, id=None):
        if type(heading) not in (int, float) or not -180 <= heading <= 360:
            raise Refused("heading: degrees, -180 to 360")
        h = int(heading % 360 / 180 * 100) / 100  # 0..2 half turns, truncated as the app does
        return "edit", 224, {"id": self._new_or_id(id), "points": _metres(point) + [h]}

    def _delete_item(self, id=None, type=None):
        if type not in ITEM_TYPES or not isinstance(id, int) or isinstance(id, bool) or not 1 <= id <= 100000:
            raise Refused(f"id and type ({', '.join(ITEM_TYPES)})")
        if type == "zone" and id not in self._zone_ids():
            raise Refused("zone id not on the current map")
        if type == "zone" and len(self._zone_ids()) < 2:
            raise Refused("the last zone of a map cannot be deleted")
        return "edit", 218, {"id": id, "type": ITEM_TYPES[type]}

    def _rename_zone(self, zone=None, name=None):
        if zone not in self._zone_ids() or not isinstance(name, str) or not 1 <= len(name) <= 24 \
                or not name.isprintable():
            raise Refused("zone (an id on the map) and name (1 to 24 characters)")
        return "edit", 219, {"region": zone, "name": name}

    def _split_zone(self, zone=None, start=None, end=None):
        if zone not in self._zone_ids():
            raise Refused("zone id not on the current map")
        return "edit", 220, {"id": zone, "line_start": _metres(start), "line_end": _metres(end)}

    def _merge_zones(self, zones=None):
        zones = _ids(zones, "zones", hi=255, n=(2, 2))
        if not set(zones) <= self._zone_ids():
            raise Refused("zone id not on the current map")
        return "edit", 221, {"ids": zones}

    # ------------------------------------------------------------ Home Assistant entities (set/<suffix>)

    def _set(self, suffix, text):
        cfg = self.robot.settings

        def need(key, n=0):
            v = cfg.get(key)
            if v is None or isinstance(v, list) and len(v) < n:
                raise Refused("settings not read from the mower yet")
            return v
        if suffix in ("set_rain", "set_frost", "set_dnd"):
            on = _onoff(text)
            if suffix == "set_frost":
                return "write", "FDP", {"value": on}
            if suffix == "set_rain":
                w = need("WRP", 3)
                return "write", "WRP", {"value": on, "time": w[1], "sen": w[2]}
            return "write", "DND", {"value": on, "time": need("DND", 3)[1:3]}
        if suffix == "set_rain_delay":
            w, hours = need("WRP", 3), self._number(text)
            return "write", "WRP", {"value": w[0], "time": hours, "sen": w[2]}
        if suffix in ("set_dnd_window", "set_low_speed_window"):
            key = "DND" if suffix == "set_dnd_window" else "LOW"
            return "write", key, {"value": need(key, 3)[0], "time": self._window(text)}
        if suffix in ("set_child_lock", "set_path_avoidance", "set_auto_recharge", "set_ai_obstacle_photos",
                      "set_daylight_saving", "set_weather_forecast"):
            key = {"set_child_lock": "CLS", "set_path_avoidance": "PATH", "set_auto_recharge": "STUN",
                   "set_ai_obstacle_photos": "AOP", "set_daylight_saving": "DLS", "set_weather_forecast": "WRF"}[suffix]
            return "write", key, {"value": _onoff(text)}
        if suffix == "set_navigation_path":
            if text not in ("direct", "varied"):
                raise Refused("direct or varied")
            return "write", "PROT", {"value": int(text == "varied")}
        if suffix == "set_lift_alarm":
            return "call", "set_lift_alarm", {"on": bool(_onoff(text))}
        if suffix in ("set_off_map_alarm", "set_location_report"):
            return "call", "set_anti_theft", {"slot": 1 if suffix == "set_off_map_alarm" else 2,
                                              "on": bool(_onoff(text))}
        if suffix == "set_rain_sensitivity":
            self._model_has("cap:rain_sensitivity")
            if text not in settings.RAIN_SENSITIVITY:
                raise Refused("low, medium or high")
            w = need("WRP", 2)
            return "write", "WRP", {"value": w[0], "time": w[1], "sen": settings.RAIN_SENSITIVITY.index(text)}
        if suffix == "set_fill_light":
            self._model_has("cap:fill_light")
            lit = need("LIT", 8)
            return "write", "LIT", {"value": lit[0], "time": lit[1:3], "light": lit[3:7], "fill": _onoff(text)}
        if suffix in ("set_recharge_at", "set_resume_at", "set_resume_after_charging"):
            arg = {"set_recharge_at": "recharge", "set_resume_at": "resume",
                   "set_resume_after_charging": "resume_after"}[suffix]
            return "call", "set_power", {arg: _onoff(text) if arg == "resume_after" else self._number(text)}
        if suffix in ("set_text_language", "set_voice_language"):
            if text not in settings.LANGUAGES:
                raise Refused("one of the listed languages")
            return "call", "set_language", {"kind": suffix[4:-9], "index": settings.LANGUAGES.index(text)}
        if suffix == "set_low_speed":
            return "write", "LOW", {"value": _onoff(text), "time": need("LOW", 3)[1:3]}
        if suffix == "set_lights":
            lit = need("LIT", 7)
            d = {"value": _onoff(text), "time": lit[1:3], "light": lit[3:7]}
            if len(lit) > 7:
                d["fill"] = lit[7]
            return "write", "LIT", d
        if suffix.startswith("set_voice_") and suffix[10:] in settings.VOICE_PROMPTS:
            voice = list(need("VOICE", 4)[:4])
            voice[settings.VOICE_PROMPTS.index(suffix[10:])] = _onoff(text)
            return "write", "VOICE", {"value": voice}
        if suffix.startswith("set_messages_") and suffix[13:] in settings.MESSAGE_TYPES:
            alert = list(need("MSG_ALERT", 4)[:4])
            alert[settings.MESSAGE_TYPES.index(suffix[13:])] = _onoff(text)
            return "write", "MSG_ALERT", {"value": alert}
        if suffix == "sync_clock":
            return "call", "set_time_zone", {}
        if suffix == "set_volume":
            return "write", "VOL", {"value": self._number(text)}
        if suffix == "set_charging_window":
            bat = need("BAT", 6)
            return "write", "BAT", {"type": "charging", "value": [_onoff(text), bat[4], bat[5]]}
        if suffix == "set_charging_window_time":
            bat = need("BAT", 6)
            return "write", "BAT", {"type": "charging", "value": [bat[3], *self._window(text)]}
        if suffix == "set_continue_from_stop":
            bp = need("BP", 2)
            return "write", "BP", {"on": bool(_onoff(text)), "day": bp[1] if 1 <= bp[1] <= 7 else 1}
        if suffix in ("set_schedule_1", "set_schedule_2"):
            return "schedule", int(suffix[-1]) - 1, bool(_onoff(text))
        if suffix.startswith("reset_") and suffix[6:] in [n for n, _ in settings.CONSUMABLES]:
            return "reset", suffix[6:], None
        if suffix.startswith("set_") and suffix[4:] in settings.PRE_FIELDS:
            field = suffix[4:]
            value = text if field in ("mowing_mode", "direction", "turning", "obstacle_sensitivity", "trimmer") \
                or text in ON_OFF else self._number(
                text, whole=field != "cutting_height")
            if field in ("obstacle_height", "obstacle_distance"):
                value = int(value)
            found = settings.pre_value(field, value)
            if found is None or not fits(found[1], tables.PRE_SLOTS[found[0]]):
                raise Refused("value not valid for this setting")
            self._model_allows(field, found[1])
            return "preference", field, (value, 0)
        raise Refused("unknown setting")

    @staticmethod
    def _number(text, whole=True):
        try:
            v = float(text)
        except ValueError:
            raise Refused("send a number") from None
        if not v == v or whole and not v.is_integer():
            raise Refused("whole numbers only")
        return int(v) if whole else v

    @staticmethod
    def _window(text):
        window = settings.parse_window(text)
        if window is None:
            raise Refused("send HH:MM-HH:MM")
        return window

    # ------------------------------------------------------------ running

    async def _run(self, kind, name, arg):
        r = self.robot
        urgent = kind == "command" and name in URGENT + ("joystick",)  # stopping and steering never queue
        queued = asyncio.get_running_loop().time()
        async with contextlib.nullcontext() if urgent else self._lock:
            if kind == "command" and asyncio.get_running_loop().time() - queued > STALE_WAIT:
                log.warning("command %s dropped: it waited too long behind another call", name)
                return
            if name != "joystick":  # up to 20 frames a second
                log.info("%s %s from Home Assistant%s", kind, name, f" ({arg})" if kind == "command" and arg else "")
            try:
                if kind == "command":
                    result = await r.command(name, arg)
                elif kind == "clear_errors":
                    result = [await r.command("clear_error", c) for c in r.active_codes or ()
                              if codes.describe(c)["level"] in ("error", "warning")]
                elif kind == "write":
                    result = await r.write_setting(name, arg)
                elif kind == "preference":
                    result = await r.set_preference(name, arg[0], arg[1])
                elif kind == "schedule":
                    result = await r.set_schedule(name, arg)
                elif kind == "call":  # a robot method that reads, writes and reads back on its own
                    result = await getattr(r, name)(**arg)
                elif kind == "reset":
                    result = await r.reset_consumable(name)
                elif kind == "rename":
                    result = await r.rename_map(arg)
                else:
                    result = await r.edit_map(name, arg)
                log.info("%s %s: mower answered %s", kind, name, _answer(result))
            except ERRORS as e:
                log.warning("%s %s not done: %s (%s)", kind, name, type(e).__name__, e)


def _answer(result):
    """A short, value-free description of a reply."""
    if isinstance(result, list):
        return f"{len(result)} answers"
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], tuple):  # a map edit: reply, push
        return f"status {result[0][0]!r}, task push {result[1]!r}"
    if isinstance(result, tuple):  # (r, d) of a 2:50 call
        return f"status {result[0]!r}"
    if isinstance(result, dict):
        out = result.get("out")
        if isinstance(out, list) and out and isinstance(out[0], dict) and "r" in out[0]:
            return f"status {out[0]['r']!r}"
        return f"code {result.get('code')!r}"
    return f"status {result!r}" if result is None or type(result) is int else type(result).__name__
