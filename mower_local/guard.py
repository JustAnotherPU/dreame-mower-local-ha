"""The one gate in front of every publish to the mower. Deny by default.

Always allowed:
  /ctrl/:   get_properties on pairs in tables.EXISTING (at most BLOCK per request)
            action 2:50 with in = [{"m": "g", "t": key (, "d": ...)}] for a key in tables.READS, "d" exactly as that
            table says (a read)
  /result/: {"method": "local.time", "params": <unix seconds>}, the answer to local.query_time

Allowed only with commands=True:
            action 5:1 start, 5:2 stop, 5:3 dock, 5:4 pause, each with "in": []
            action 2:50 with in = [{"m": "a", "p": p, "o": o (, "d": ...)}] for an opcode of tables.TASKS opened by
            "commands" (resume, find, clear a code, stop returning, mow edges, zones or spot areas, go to a
            maintenance point, switch map, make the 3D map), p and d exactly as listed
Allowed only with settings_write=True:
            action 2:50 with in = [{"m": "s", "t": key, "d": ...}] for a key in tables.WRITES, d exactly as listed
Allowed only with settings_write=True and schedule_edit=True:
            SCHDIV3 and SCHDDV3 writes (tables.SCHEDULE_WRITES): one schedule plan row, its length and its chunks
Allowed only with map_edit=True:
            the tables.TASKS opcodes opened by "map_edit": enter and leave edit mode, rename a map, set or delete
            no-go areas, spot areas, maintenance points and ignore areas, rename, split or merge zones
Allowed only with the family's own option (security, map_manage, camera, maintenance; all default off):
            the tables.TASKS opcodes it opens, and with settings_write as well the tables.WRITES keys
            tables.WRITE_FAMILY gives it (PIN; map delete, backup and restore; patrol and video; self-check)

Nothing else, whatever the options say: no set_properties, no other action or task opcode (no OTA, no file pull
but the voice pack, none of the Bluetooth-only opcodes), no write of any other key.
Each check returns a canonical copy built from the allowlist; the caller publishes that copy, never its own input.
"""
import math

from . import tables

BLOCK = 12  # pairs per get_properties request


class Denied(Exception):
    pass


class _Bad(Exception):
    pass


def _int(v):
    return type(v) is int  # bool is not an int here


def _in(v, bounds):
    return _int(v) and bounds[0] <= v <= bounds[1]


def _check(v, spec):
    """Canonical copy of v when it fits spec (the forms are listed in tables.py), else raise _Bad."""
    if isinstance(spec, dict):
        if not isinstance(v, dict):
            raise _Bad
        names = {k.rstrip("?"): k.endswith("?") for k in spec}
        if set(v) - set(names) or {k for k, optional in names.items() if not optional} - set(v):
            raise _Bad
        return {k: _check(v[k], spec[k + "?" if names[k] else k]) for k in names if k in v}
    if isinstance(spec, list):
        if not isinstance(v, list) or len(v) != len(spec):
            raise _Bad
        return [_check(x, s) for x, s in zip(v, spec)]
    tag = spec[0]
    if _int(tag):
        if not _in(v, spec):
            raise _Bad
        return v
    if tag == "num":
        if type(v) not in (int, float) or not math.isfinite(v) or not spec[1] <= v <= spec[2]:
            raise _Bad
        return round(v, 3)
    if tag == "re":
        if not isinstance(v, str) or spec[1].fullmatch(v) is None:
            raise _Bad
        return v
    if tag == "str":
        if not isinstance(v, str) or not spec[1] <= len(v) <= spec[2] or not v.isprintable():
            raise _Bad
        return v
    if tag == "bool":
        if type(v) is not bool:
            raise _Bad
        return v
    if tag == "is":
        if type(v) is not type(spec[1]) or v != spec[1]:
            raise _Bad
        return v
    if tag == "in":
        if not any(type(v) is type(c) and v == c for c in spec[1]):
            raise _Bad
        return v
    if tag == "list":
        _, item, lo, hi, distinct = spec
        if not isinstance(v, list) or not lo <= len(v) <= hi:
            raise _Bad
        out = [_check(x, item) for x in v]
        if distinct and len({repr(x) for x in out}) != len(out):
            raise _Bad
        return out
    if tag == "rec":
        _, slots, lo, hi, rest = spec
        if not isinstance(v, list) or not lo <= len(v) <= hi:
            raise _Bad
        return [_check(x, slots[i] if i < len(slots) else rest) for i, x in enumerate(v)]
    if tag == "any":
        for alt in spec[1:]:
            try:
                return _check(v, alt)
            except _Bad:
                pass
        raise _Bad
    raise _Bad


def fits(value, spec):
    """True when value fits a tables.py spec (for callers that check before they send)."""
    try:
        _check(value, spec)
    except _Bad:
        return False
    return True


def _task(item, opened):
    o = item.get("o")
    if not _int(o) or o not in tables.TASKS:
        raise Denied("task not on the allowlist")
    p, option, spec = tables.TASKS[o]
    if option not in opened:
        raise Denied(f"task {o} needs the {option} option")
    if spec is None:
        if set(item) != {"m", "p", "o"} or not _int(item["p"]) or item["p"] != p:
            raise Denied(f"task {o} takes p {p} and no data")
        return {"m": tables.TASK_MODE, "p": p, "o": o}
    if set(item) != {"m", "p", "o", "d"} or not _int(item["p"]) or item["p"] != p:
        raise Denied(f"task {o} takes p {p} and data")
    try:
        return {"m": tables.TASK_MODE, "p": p, "o": o, "d": _check(item["d"], spec)}
    except _Bad:
        raise Denied(f"task {o}: data outside its allowlist") from None


def _settings_item(item, opened):
    if not isinstance(item, dict):
        raise Denied("settings action takes one object")
    mode, key = item.get("m"), item.get("t")
    if mode == tables.READ_MODE:
        if not isinstance(key, str) or key not in tables.READS:
            raise Denied("settings key not on the read allowlist")
        spec = tables.READS[key]
        if spec is None:
            if set(item) != {"m", "t"}:
                raise Denied(f"read of {key} takes no data")
            return {"m": mode, "t": key}
        try:
            if set(item) != {"m", "t", "d"}:
                raise _Bad
            return {"m": mode, "t": key, "d": _check(item["d"], spec)}
        except _Bad:
            raise Denied(f"read of {key}: data outside its allowlist") from None
    if mode == tables.WRITE_MODE:
        if "settings_write" not in opened:
            raise Denied("settings writes need the settings_write option")
        table = tables.WRITES
        if isinstance(key, str) and key in tables.SCHEDULE_WRITES:
            if "schedule_edit" not in opened:
                raise Denied("schedule edits need the schedule_edit option as well")
            table = tables.SCHEDULE_WRITES
        if not isinstance(key, str) or key not in table or set(item) != {"m", "t", "d"}:
            raise Denied("settings key not on the write allowlist")
        family = tables.WRITE_FAMILY.get(key)
        if family is not None and family not in opened:
            raise Denied(f"write of {key} needs the {family} option as well")
        try:
            d = _check(item["d"], table[key])
        except _Bad:
            raise Denied(f"write of {key}: a field is missing, extra or out of range") from None
        if key == "BAT" and d["type"] == "power" and not d["value"][0] < d["value"][1]:
            raise Denied("BAT: the return level must be below the resume level")
        return {"m": mode, "t": key, "d": d}
    if mode == tables.TASK_MODE:
        if not opened - {"schedule_edit"}:
            raise Denied("tasks need an option")
        return _task(item, opened)  # each task then needs its own option (tables.TASKS)
    raise Denied("unknown settings mode")


def check_ctrl(method, params, did, commands=False, settings_write=False, map_edit=False, schedule_edit=False,
               relay=False, security=False, map_manage=False, camera=False, maintenance=False):
    """Canonical params for one /ctrl/ request, or raise Denied. The options default to off; only True turns one on.
    relay=True (relay mode) refuses everything, reads included: only the vendor broker talks to the mower then."""
    if relay is not False:
        raise Denied("relay mode: the add-on sends nothing to the mower")
    opened = {name for name, on in (("commands", commands), ("settings_write", settings_write),
                                    ("map_edit", map_edit), ("schedule_edit", schedule_edit), ("security", security),
                                    ("map_manage", map_manage), ("camera", camera), ("maintenance", maintenance))
              if on is True}
    commands = "commands" in opened
    if not isinstance(did, str) or not did:
        raise Denied("no device id")
    if method == "get_properties":
        if not isinstance(params, list) or not 1 <= len(params) <= BLOCK:
            raise Denied(f"get_properties takes 1 to {BLOCK} items")
        out = []
        for item in params:
            if not isinstance(item, dict) or set(item) - {"did", "siid", "piid"} or not {"siid", "piid"} <= set(item):
                raise Denied("get_properties items are {siid, piid}")
            pair = (item["siid"], item["piid"])
            if not all(_int(x) for x in pair) or pair not in tables.EXISTING:
                raise Denied("property not on the read allowlist")
            out.append({"did": did, "siid": pair[0], "piid": pair[1]})
        return out
    if method == "action":
        if not isinstance(params, dict) or set(params) - {"did", "siid", "aiid", "in"} \
                or not {"siid", "aiid", "in"} <= set(params):
            raise Denied("action params are {siid, aiid, in}")
        pair, items = (params["siid"], params["aiid"]), params["in"]
        if not (_int(pair[0]) and _int(pair[1])):
            raise Denied("action ids are ints")
        if pair in tables.PLAIN_ACTIONS.values():
            if not commands:
                raise Denied("plain actions need the commands option")
            if items != []:
                raise Denied("plain actions take no input")
            return {"did": did, "siid": pair[0], "aiid": pair[1], "in": []}
        if pair != tables.SETTINGS_ACTION:
            raise Denied("action not on the allowlist")
        if not (isinstance(items, list) and len(items) == 1):
            raise Denied("settings action takes one item")
        return {"did": did, "siid": pair[0], "aiid": pair[1],
                "in": [_settings_item(items[0], opened)]}
    raise Denied("method not allowed")


def check_ble(item, opened, relay=False):
    """Canonical request item for the Bluetooth link (ble_link.py adds "q"), or raise Denied. opened: the names of
    the options that are on. Everything the MQTT path allows, with the same options, plus tables.BLE_TASKS and
    joystick frames with their own options; nothing at all without the ble option, nothing in relay mode."""
    if relay is not False:
        raise Denied("relay mode: the add-on sends nothing to the mower")
    if type(opened) not in (set, frozenset):
        raise Denied("opened: a set of option names")
    opened = {o for o in opened if o in tables.OPTIONS + tables.BLE_OPTIONS}
    if "ble" not in opened:
        raise Denied("the Bluetooth link needs the ble option")
    if not isinstance(item, dict):
        raise Denied("one object")
    if item.get("m") == "r":
        if not {"remote_control", "commands"} <= opened:
            raise Denied("joystick frames need the remote_control and commands options")
        d = item.get("d")
        if set(item) != {"m", "d"} or not isinstance(d, list) or len(d) != 5 or \
                not all(_int(b) and 0 <= b <= 255 for b in d) or d[4] not in (0, 1):
            raise Denied("joystick frame: [v_lo, v_hi, w_lo, w_hi, cut]")
        v, w = (int.from_bytes(bytes(d[i:i + 2]), "little", signed=True) for i in (0, 2))
        if abs(v) > tables.JOY_V or abs(w) > tables.JOY_W:
            raise Denied("joystick speed out of range")
        return {"m": "r", "d": list(d)}
    o = item.get("o")
    if item.get("m") == tables.TASK_MODE and _int(o) and o in tables.REMOTE_TASKS \
            and not {"remote_control", "commands"} <= opened:
        raise Denied(f"task {o} over Bluetooth needs the remote_control and commands options")
    if item.get("m") == tables.TASK_MODE and _int(o) and o in tables.BLE_TASKS:
        p, option, spec = tables.BLE_TASKS[o]
        if option not in opened:
            raise Denied(f"task {o} needs the {option} option")
        try:
            if spec is None:
                if set(item) != {"m", "p", "o"} or item["p"] != p or not _int(item["p"]):
                    raise _Bad
                return {"m": tables.TASK_MODE, "p": p, "o": o}
            if set(item) != {"m", "p", "o", "d"} or item["p"] != p or not _int(item["p"]):
                raise _Bad
            d = _check(item["d"], spec)
            if o == 14 and any(len(d.get(k, "").encode()) > n for k, n in (("ssid", 32), ("passwd", 63))):
                raise _Bad  # the mower counts bytes
            return {"m": tables.TASK_MODE, "p": p, "o": o, "d": d}
        except _Bad:
            raise Denied(f"task {o}: p or data outside its allowlist") from None
    return _settings_item(item, opened)


def check_result(body, relay=False):
    """Canonical body for one /result/ answer, or raise Denied. Nothing in relay mode."""
    if relay is not False:
        raise Denied("relay mode: the vendor broker answers the mower")
    if isinstance(body, dict) and set(body) == {"method", "params"} and body["method"] == tables.TIME_REPLY \
            and _int(body["params"]) and 0 < body["params"] < 2 ** 32:
        return {"method": tables.TIME_REPLY, "params": body["params"]}
    if isinstance(body, dict) and set(body) == {"result"} and isinstance(body["result"], dict) \
            and len(body["result"]) == 1:
        (suffix, e), = body["result"].items()
        m = tables.PRESIGN_URL.fullmatch(e.get("url", "")) if isinstance(e, dict) else None
        if m and set(e) == {"url", "method", "ok", "obj_name", "expires_time", "pwd"} and e["method"] == "PUT" \
                and e["ok"] is True and m["obj"] == e["obj_name"] and tables.PRESIGN_OBJ.fullmatch(e["obj_name"]) \
                and e["obj_name"].endswith("." + suffix) and _int(e["expires_time"]) \
                and isinstance(e["pwd"], str) and 8 <= len(e["pwd"]) <= 64:
            return {"result": {suffix: dict(e)}}  # an upload address on this LAN only (uploads.py)
    raise Denied("only the local.time and upload address answers may go to /result/")
