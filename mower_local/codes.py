"""Device codes: what the mower reports on 2:2 (announced once) and keeps set in the heartbeat while they last.

Names and levels follow the cloud integration's base table (it does not list this model separately), in our own
words; none of them was seen on this mower yet. Level: error stops the mower, warning needs attention, maintenance
is a wear reminder, info is a notice. The heartbeat (1:1) bytes 1-10 are a bitmask: byte b, bit n (least
significant first) is code (b - 1) * 8 + n. Code 79 is always set and means nothing.
"""
ALWAYS_SET = 79

_E, _W, _M, _I = "error", "warning", "maintenance", "info"
CODES = {
    1: ("tilted", _E), 2: ("trapped", _E), 3: ("path to the station too narrow", _E), 4: ("left wheel", _E),
    5: ("right wheel", _E), 6: ("lift motor", _E), 7: ("cutter disc blocked", _E), 8: ("side motor", _E),
    9: ("bumper", _E), 10: ("charging fault", _E), 11: ("battery too hot", _E), 12: ("LiDAR blocked", _E),
    13: ("LiDAR overheated", _E), 14: ("LiDAR overheated", _E), 15: ("LiDAR overheated", _E),
    16: ("LiDAR dirty", _E), 17: ("LiDAR fault", _E), 18: ("weak positioning", _E), 19: ("lost", _E),
    20: ("sensor fault", _E), 21: ("stuck in a no-go area", _E), 22: ("outside the map", _E),
    23: ("emergency stop", _E), 24: ("battery empty, switching off", _E), 25: ("map file damaged", _E),
    26: ("too far from the map", _E), 27: ("positioning failed", _E),
    28: ("blades worn", _M), 29: ("station brush worn", _M), 30: ("maintenance due", _M),
    31: ("could not return to the station", _W), 32: ("docking failed", _W), 33: ("could not locate itself", _W),
    34: ("could not locate itself", _W), 35: ("positioning unusual", _W), 36: ("task could not start", _W),
    37: ("path blocked", _E), 38: ("LiDAR dirty", _W), 39: ("camera dirty", _W), 40: ("camera fault", _W),
    41: ("camera covered", _W), 42: ("battery hot", _W), 43: ("too cold to charge", _W),
    44: ("boundary needs attention", _W), 45: ("edge needs attention", _W),
    46: ("boundary done", _I), 47: ("schedule skipped: already working", _I), 48: ("task finished", _I),
    49: ("task started", _I), 50: ("task started", _I), 51: ("patrol started", _I), 52: ("point task started", _I),
    53: ("scheduled task started", _I), 54: ("battery low, returning", _I), 55: ("schedule paused: battery low", _I),
    56: ("rain protection", _I), 57: ("schedule interrupted by rain", _I), 58: ("schedule paused by rain", _I),
    59: ("battery too cold: returning", _W), 60: ("schedule paused: frost", _I), 61: ("do not disturb: returning", _I),
    62: ("schedule paused: do not disturb", _I), 63: ("schedule paused: already working", _I),
    64: ("schedule paused: remote control", _I), 65: ("schedule paused: emergency stop", _I),
    66: ("schedule paused: cover open", _I), 67: ("schedule paused: fault", _I), 68: ("schedule timed out", _I),
    69: ("station not linked to the work area", _I), 70: ("do not disturb ended", _I),
    71: ("returning after standing idle", _I), 72: ("returning after a long pause", _I), 73: ("cover open", _E),
    74: ("patrol finished", _I), 75: ("at the maintenance point", _I), 76: ("maintenance point unreachable", _I),
    77: ("fault on the way to the maintenance point", _I), 78: ("returning: outside working hours", _I),
    80: ("LiDAR cooling down", _I),
}
RANK = {_E: 0, _W: 1, _M: 2, _I: 3}


def describe(code):
    name, level = CODES.get(code, (f"code {code}", _W))
    return {"code": code, "name": name, "level": level}


def active(value):
    """Sorted codes set in a 20-byte heartbeat (bytes 1-10), or None for anything else."""
    if not (isinstance(value, list) and len(value) == 20 and all(type(b) is int and 0 <= b <= 255 for b in value)):
        return None
    return sorted(c for c in ((b - 1) * 8 + n for b in range(1, 11) for n in range(8) if value[b] >> n & 1)
                  if c != ALWAYS_SET)


def is_info(code):
    """True for a notice (task started, rain hold, ...), which the error sensors do not show."""
    return describe(code)["level"] == _I


def worst(codes):
    """The most serious of some codes (error before warning, maintenance, info; lowest number first), or None."""
    return min(codes, key=lambda c: (RANK[describe(c)["level"]], c), default=None)
