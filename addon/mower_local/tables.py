"""Protocol facts for the Dreame mower, measured live on a Dreame A1 Pro (dreame.mower.g2540d) on 10 Dec.

Only data here: no code reads or sends anything by itself. guard.py builds its allowlist from these tables.
"""
import re

# siid -> piids that answered a get_properties. A request for any other pair got no reply at all, so the guard
# never lets one out (a batch holding one unknown pair would time out whole). siid 4 has no properties: 4:1 is an
# event (mission completion).
EXISTING = frozenset(
    [(1, p) for p in (1, 2, 3, 4)] + [(1, p) for p in range(50, 56)] + [(2, 1), (2, 2)]
    + [(2, p) for p in range(50, 68)] + [(3, 1), (3, 2)] + [(5, p) for p in range(100, 109)]
    + [(6, 1), (6, 3), (99, 10), (99, 20)])
SERIAL = (1, 5)  # the serial number: never read, logged or published (not in EXISTING, and dropped on push)

HEARTBEAT = (1, 1)  # 20-byte list, see heartbeat.py
POSE = (1, 4)  # position, trail and task progress while the mower drives, see pose.py
STATUS = (2, 1)
ERROR = (2, 2)
SETTINGS_CHANGED = (2, 51)  # the mower announces that some setting changed; the add-on reads CFG again
ZONE_STATUS = (2, 56)  # {"status": [[zone id, code], ...]} for the running task
BATTERY = (3, 1)  # percent
CHARGING = (3, 2)  # raw value; 2 was seen while docked and full, other values not seen yet

# What the poll reads. Every pair here must be in EXISTING (tests/test_guard.py checks it).
POLL = (HEARTBEAT, STATUS, ERROR, BATTERY, CHARGING)
# What the cache keeps: the poll, and what only comes as a push. Anything else, the serial included, is dropped.
VOICE_CODES = ("EN", "CN", "DE", "FR", "IT", "ES", "PT", "NO", "SE", "DK", "FI", "NL", "TR", "PL", "RU", "LT")  # archive
# names on the vendor's static host, in settings.LANGUAGES order (the plugin's table; all 16 HEAD 200 on 11 Dec)
VOICE_URL = re.compile(  # the vendor's pack, or the add-on's copy on a private IPv4 address and port (voice.py)
    r"(https://static\.tsingting\.tech|http://(10\.\d{1,3}|172\.(1[6-9]|2\d|3[01])|192\.168)"
    r"\.\d{1,3}\.\d{1,3}:\d{1,5})/(p2255|g2405)/audio_ogg/("
    + "|".join(VOICE_CODES) + r")\.tar\.gz")
VOICE_PROGRESS = (2, 53)  # pushed: voice pack download progress 0..100 after task 16
MAP3D_PROGRESS = (2, 54)  # pushed: 3D map progress 0..100 after task 10 (vendor app; not seen on this mower yet)
MAP3D_DONE = (99, 20)  # any push of it ends a 3D map job (vendor app); its value is never kept or logged
TASK_ACK = (2, 50)  # pushed: {"t": "TASK", "d": {"o", "status", "error", ...}} after a task or map edit
WEEK = (2, 64)  # weekly statistics push: {"cw", "fw", ...}; units not known
BLUETOOTH = (1, 53)  # pushed: a phone is connected over Bluetooth (bool; cloud integration const.py, not seen yet)
POWER_OFF = (2, 57)  # pushed: 1 = the mower is turning off (cloud integration const.py, not seen yet)
KEPT = frozenset(POLL + (POSE, ZONE_STATUS, SETTINGS_CHANGED, WEEK, BLUETOOTH, POWER_OFF))
MISSION_EVENT = (4, 1)  # event: one task ended

# 2:1 status codes
STATUS_NAMES = {1: "mowing", 2: "standby", 3: "paused", 4: "error", 5: "returning", 6: "charging", 13: "charged",
                14: "updating"}
# 2:1 -> Home Assistant lawn_mower activity (mowing, paused, idle, docked, returning, error). "none" makes the
# activity unknown: updating has no activity; the status sensor carries it.
ACTIVITY = {1: "mowing", 2: "idle", 3: "paused", 4: "error", 5: "returning", 6: "docked", 13: "docked",
            14: "none"}

# Settings, maps and tasks ride on one action, siid 2 aiid 50, in [{"m": mode, "t": key, "d": data}], and the reply
# carries out [{"r": status, "d": data}]. Mode "g" reads, "s" writes a setting, "a" runs a task.
SETTINGS_ACTION = (2, 50)
READ_MODE, WRITE_MODE, TASK_MODE = "g", "s", "a"

MAP_SLOTS = 8  # map index bound for the reads below; the A1 Pro holds a few slots, this only bounds the guard
MAP_CHUNK = 400  # bytes per MAPD read
SCHEDULE_CHUNK = 100  # bytes per schedule document read
SCHEDULE_WRITE_CHUNK = 50  # bytes per schedule row chunk written (as the app does)
VERSION = (0, (1 << 48) - 1)  # a schedule version; after an edit it is a time in milliseconds
TRAIL_PAGE = 60  # points per MITRC read

# Read keys -> the fields their "d" takes, each an inclusive int range, or None when the read takes no "d".
READS = {
    "DEV": None,  # info block: only "fw" is ever kept (it also holds the serial and the MAC)
    "CFG": None,  # the settings record
    "MAPL": None,  # map slots: rows [index, current, holds a map, has a backup, ...]
    "MAPI": {"idx": (0, MAP_SLOTS - 1)},  # hash and byte size of one map; names the map MAPD reads from
    "MAPD": {"start": (0, 1 << 24), "size": (1, MAP_CHUNK)},  # one chunk of the map named by the last MAPI
    "DOCK": None,  # the charging station: x, y in cm, yaw in tenths of a degree
    "MPOS": None,  # where the mower stands: x, y in cm, yaw in 1/255 of a turn
    "PRE": {"idx": (0, MAP_SLOTS - 1), "region": (0, 255)},  # the mowing preference record of one map (region 0)
    "SCHDIV3": {"i": (0, MAP_SLOTS - 1)},  # schedule document of one map: byte length "l", version "v"
    "SCHDDV3": {"s": (0, 1 << 20), "l": (1, SCHEDULE_CHUNK), "v": VERSION},  # one chunk of it
    "SCHDIV2": {"i": (0, MAP_SLOTS - 1)},  # the same, one generation back (some MOVA mowers)
    "SCHDDV2": {"s": (0, 1 << 20), "l": (1, SCHEDULE_CHUNK), "v": (0, (1 << 31) - 1)},
    "CMS": None,  # consumables: {"value": [blade, station brush, robot maintenance, ...]} minutes used
    "MIHIS": None,  # totals: {"area" m2, "time" minutes, "count", "start" unix s}
    "MITRC": {"idx": (0, 1 << 20), "size": (1, TRAIL_PAGE)},  # trail points of the running task, 5 bytes each
    "OBS": {"idx": (0, MAP_SLOTS - 1)},  # obstacles the mower met on one map, outlines in cm
    "RPET": None,  # {"endTime": unix s} when rain protection lets the mower go again; 0 when not holding
    "PREI": {"idx": (0, MAP_SLOTS - 1)},  # {"type": 0 map-wide, 1 per zone, "ver": [[zone, version], ...]}
    "RGBPSTA": {"idx": (0, MAP_SLOTS - 1)},  # stop points: [{"rg_id", "pro" 1/100 %, "bp_ts", "bp_ts_utc"}]
    "OBJ": {"type": ("is", "3dmap")},  # {"name": ...}: the cloud object name of the stored 3D map, empty when none
    "NET": None,  # {"current": ssid, "list": [{"ssid", "rssi", ...}]}: only ssid and rssi are kept (robot.read_wifi)
    # Read only through the JSON read action (shapes from the vendor plugin, 12 Dec; most not read on a mower yet)
    "MISTA": None,  # task status: {"status": [[zone, state], ...], "prg", "total", "fin"}
    "CFGI": None,  # never read by the app
    "PIN": None,  # {"time": s of PIN lockout left, 0 or less unlocked}
    "REMOTE": None,  # 4G models: the SIM's ICCID (private, dropped from replies)
    "CHECKI": None,  # self-check item names: {"half": [...], "auto": [...]}
    "IOT": None,  # {"status": the mower has Wi-Fi information}
    "PATHI": {"idx": (0, MAP_SLOTS - 1)},  # paths: [[id, version], ...]
    "PATHD": {"idx": (0, MAP_SLOTS - 1), "id": (1, 100000)},  # one path: [avoid obstacles 0/1, ...]
    "LOCN": None,  # two-camera models: {"pos": [lon, lat]} (private, dropped from replies)
    "CRUISEI": {"idx": (0, MAP_SLOTS - 1)},  # camera models, patrol items: {"ver", "ids": [[a, b], ...]}
    "CRUISED": {"idx": (0, MAP_SLOTS - 1), "id": [(-1, 100000), (0, 100000)]},  # one: [a, b, photos 0/1, laps]
    "AIOBS": {"idx": (0, MAP_SLOTS - 1)},  # camera models, AI obstacles: {"obs": [[xs, ys, conf, type, image, ...]]}
    "MAPBI": {"idx": (0, MAP_SLOTS - 1)},  # the mower-side map backup, as MAPI (the app never reads it)
    "MAPBD": {"idx": (0, MAP_SLOTS - 1), "start": (0, 1 << 24), "size": (1, MAP_CHUNK)},
    "SCHDTV3": {"t": (0, 8)},  # the app reads {"t": 1}: a scheduled task left unfinished today (the A1 Pro said 0)
}
PRIVATE_READS = ("DEV", "NET", "LOCN", "REMOTE")  # their answers never leave the add-on (serial, MAC, passwords,
                                                  # position, SIM)
# Reads whose answer goes whole to the reply event (and so into Home Assistant's history): the settings the add-on
# already shows, and small status answers. Any other read or task answer is announced by its shape only.
PUBLIC_READS = ("WRP", "FDP", "DND", "LOW", "BAT", "ATA", "BP", "LIT", "VOICE", "LANG", "VOL", "CLS", "PATH", "PROT",
                "STUN", "AOP", "MSG_ALERT", "DLS", "WRF", "SCHDTV3", "PIN", "MISTA", "CHECKI")  # not TIME: the zone
INFO_KEYS = ("DEV", "CFG")  # read once per connection, and CFG again when 2:51 announces a change

# Commands (option `commands`). Plain actions take "in": [].
PLAIN_ACTIONS = {"start": (5, 1), "stop": (5, 2), "dock": (5, 3), "pause": (5, 4)}
MAX_ZONES = 32
ZONE_ID = (1, 255)
ITEM_ID = (1, 100000)  # an existing no-go, spot area, point or zone id on the map
NEW_OR_ID = (-1, 100000)  # -1 asks the mower for a new item
METRES = ("num", -2000, 2000)  # map edits take metres, rounded to 0.01 (the add-on converts from mm)
POINT_M = [METRES, METRES]

# Specs (guard.py reads them): (lo, hi) an int in range; ("num", lo, hi) an int or float; ("str", lo, hi) a printable
# string of that length; ("bool",) a JSON bool; ("is", v) exactly v; ("in", (v, ...)) one of; [s, s] a list of exactly
# these; ("list", s, lo, hi, distinct) a list of lo..hi items; ("rec", [s, ...], lo, hi, rest) a list of lo..hi items,
# the first ones checked by position, the others by rest; {name: s} an object with exactly these keys ("name?":
# optional); ("any", s, s, ...) the first that fits.

# Task opcodes (m "a"): opcode -> (p, the option that opens it, spec of d or None for no d). Formats are the cloud
# integration's and the vendor plugin's (12 Dec). Families with their own option, default off: security (lock),
# map_manage (map delete, backup, restore, clear, expand, learning, building steps), camera (patrol, video, photos,
# AI obstacles), maintenance (reset, calibration, plan tasks the app never sends). Not listed, whatever the options:
# 8 OTA (the firmware comes from the vendor's servers), and the Bluetooth-only opcodes (2 remote control, 14 Wi-Fi
# change, 202, 203, 211-213, 226-230, 232, 255), which go over the Bluetooth link (ble.py) when that is built.
LON, LAT = ("num", -180, 180), ("num", -90, 90)
TASKS = {
    5: (0, "commands", None),  # resume the paused task
    16: (0, "settings_write", {"url": ("re", VOICE_URL), "type": ("is", 0)}),  # fetch a voice pack, before LANG
    9: (1, "commands", None),  # find: the mower calls out, it does not move
    10: (0, "commands", {"idx": (0, MAP_SLOTS - 1)}),  # make the 3D map of one map (vendor app; not sent yet)
    11: (2, "commands", {"fault": (1, 255)}),  # clear (suppress) one device code, p 2 as the app sends it
    13: (2, "commands", None),  # stop returning: the mower stays where it is
    19: (0, "commands", None),  # relocate after the station moved: the mower leaves the dock (vendor plugin, not sent)
    3: (2, "commands", None),  # stop, as a task (the app; the add-on's own stop is action 5:2)
    4: (2, "commands", None),  # pause, as a task
    6: (1, "commands", None),  # the app's return-to-station button (the add-on's own dock is action 5:3)
    7: (1, "commands", None),  # stop returning to the station (the app never sends it; 13 does it)
    15: (0, "commands", {"c?": (0, 1), "h?": ("in", tuple(range(30, 101, 5))), "e?": (0, 1)}),  # manual-mode blade:
                                                     # c 0 centre 1 left, h height in mm, e trimmer (one model)
    100: (0, "commands", {"need_bp": ("bool",)}),  # mow the whole map; need_bp resumes from the stop point
    104: (0, "maintenance", None),  # plan, obstacle and info tasks: in the vendor table, never sent by the app
    105: (0, "maintenance", None),
    106: (0, "maintenance", None),
    300: (0, "maintenance", None),  # start and stop a plan: never sent by the app
    301: (0, "maintenance", None),
    503: (0, "maintenance", None),  # cutter bias calibration (never sent by the app)
    12: (2, "security", None),  # lock the robot (never sent by the app)
    205: (0, "map_manage", {"idx": (0, MAP_SLOTS - 1)}),  # clear a map
    206: (0, "map_manage", None),  # expand the map (the robot drives)
    207: (0, "map_manage", {"idx": (0, MAP_SLOTS - 1)}),  # delete a map ("clear the map" in the app); no undo but 209
    208: (0, "map_manage", {"idx": (0, MAP_SLOTS - 1)}),  # back the map up on the mower
    209: (0, "map_manage", {"idx": (0, MAP_SLOTS - 1)}),  # restore the map from that backup
    110: (0, "map_manage", {"region": ("any", (0, 255), ("list", ZONE_ID, 1, MAX_ZONES, True))}),  # learn the map
                                                     # (two-camera models; region shape not seen)
    216: (0, "map_manage", None),  # close the area being drawn (building steps; the robot may drive)
    217: (0, "map_manage", None),  # drop the area being drawn
    225: (0, "map_manage", ("any", {"id": ("is", 1), "pos": ("any", [LON, LAT], ("list", (0, 0), 0, 0, False))},
                            {"id": ("is", 2)})),  # calibration voice: 1 checks passed (with a position), 2 failed
    231: (0, "map_manage", None),  # stop auto-building
    233: (0, "map_manage", None),  # generate the edge
    250: (0, "map_manage", None),  # two-camera models: turn to calibrate
    251: (0, "map_manage", None),  # auto-building pause, end, continue
    252: (0, "map_manage", None),
    253: (0, "map_manage", None),
    254: (0, "map_manage", {"type": (0, 1)}),  # auto-building: 0 manual assist, 1 back to automatic
    256: (0, "map_manage", None),  # boundary edit: start point, end point
    257: (0, "map_manage", None),
    17: (0, "camera", {"id": (1, 1 << 31)}),  # turn an AI obstacle into a no-go area
    107: (0, "camera", {"point": ("list", ITEM_ID, 1, 10, True)}),  # patrol to points
    108: (0, "camera", {"edge": ("list", [(0, 255), (0, 255)], 1, 64, True)}),  # patrol along edges
    111: (0, "camera", {"point": [ITEM_ID, (1, 3)]}),  # time estimate of a patrol: id, laps; answer estimate_time s
    112: (0, "camera", {"edge": [(0, 100000), (1, 3)]}),
    223: (0, "camera", {"id": NEW_OR_ID, "points": [METRES, METRES, ("num", -2, 2)]}),  # patrol point, heading in
                                                                                       # half turns
    400: (0, "camera", {"on": ("bool",)}),  # video on (the stream itself goes through the vendor's P2P service)
    401: (0, "camera", None),  # take a picture (where it goes is not known)
    101: (0, "commands", {"edge": ("list", [(0, 255), (0, 255)], 1, 64, True)}),  # mow edges: [zone, contour] pairs
    102: (0, "commands", {"region": ("list", ZONE_ID, 1, MAX_ZONES, True), "need_bp?": ("bool",)}),  # mow zones
    103: (0, "commands", {"area": ("list", ITEM_ID, 1, MAX_ZONES, True)}),  # mow spot areas
    109: (0, "commands", {"point": ("list", ITEM_ID, 1, 8, True)}),  # go to a maintenance point
    200: (0, "commands", {"idx": (0, MAP_SLOTS - 1)}),  # make another stored map the current one
    204: (0, "map_edit", None),  # enter map edit mode
    222: (0, "map_edit", {"type": ("in", ("point", "clean_point"))}),  # enter point mode; the app opens it before a
                                                                       # maintenance point (224), with 201 to leave
    201: (1, "map_edit", None),  # leave map edit mode
    210: (0, "map_edit", {"idx": (0, MAP_SLOTS - 1), "name": ("str", 1, 24)}),  # rename a map (outside edit mode)
    214: (0, "map_edit", {"id": NEW_OR_ID, "points": ("list", POINT_M, 4, 4, False)}),  # spot area: 4 corners
    215: (0, "map_edit", ("any",  # no-go: 1 line (2 ends), 2 rectangle (4 corners), 3 circle (centre and radius)
                          {"id": NEW_OR_ID, "type": ("is", 1), "points": ("list", POINT_M, 2, 2, False), "radius": ("is", 0)},
                          {"id": NEW_OR_ID, "type": ("is", 2), "points": ("list", POINT_M, 4, 4, False), "radius": ("is", 0)},
                          {"id": NEW_OR_ID, "type": ("is", 3), "points": ("list", POINT_M, 1, 1, False),
                           "radius": ("num", 0.5, 10)})),  # the app always sends radius
    218: (0, "map_edit", {"id": ITEM_ID, "type": ("in", (0, 1, 3, 4))}),  # delete: 0 zone/path/no-go, 1 spot,
                                                                            # 3 maintenance point, 4 ignore area
    219: (0, "map_edit", {"region": ZONE_ID, "name": ("str", 1, 24)}),  # rename a zone
    220: (0, "map_edit", {"id": ZONE_ID, "line_start": POINT_M, "line_end": POINT_M}),  # split a zone along a line
    221: (0, "map_edit", {"ids": ("list", ZONE_ID, 2, 2, True)}),  # merge two zones
    224: (0, "map_edit", {"id": NEW_OR_ID, "points": [METRES, METRES, ("num", 0, 2)]}),  # maintenance point,
                                                                                # heading 0..2 half turns, as the app
    234: (0, "map_edit", {"id": NEW_OR_ID, "type": ("is", 0), "points": ("list", POINT_M, 4, 4, False)}),  # ignore-
                                                                                     # obstacle area: 4 corners
}
# Bluetooth-only opcodes (the vendor app sends them over Bluetooth only): opcode -> (p, the option that opens it,
# spec of d). Only guard.check_ble accepts them, and only with the ble option on as well; the MQTT path never does.
SSID = ("str", 1, 32)
BLE_TASKS = {
    2: (0, "remote_control", None),  # start remote control
    14: (0, "wifi_setup", ("any", {"type": ("is", "add"), "ssid": SSID, "passwd": ("str", 8, 63)},
                           {"type": ("in", ("switch", "delete")), "ssid": SSID})),  # Wi-Fi: add, switch, delete
    202: (0, "map_manage", None),  # mapping: calibrate the station, generate the map
    203: (0, "map_manage", None),
    211: (0, "map_manage", {"type": (0, 1)}),  # start drawing: an area (0 manual, 1 automatic), a no-go zone, a path
    212: (0, "map_manage", None),
    213: (0, "map_manage", None),
    226: (0, "map_manage", None),  # close an area merge
    227: (0, "map_manage", None),  # erase: enter, confirm, leave (force)
    228: (0, "map_manage", None),
    229: (0, "map_manage", {"force": ("bool",)}),
    230: (0, "map_manage", None),  # start auto-building (camera models)
    232: (0, "map_manage", {"work_type": (0, 1)}),  # auto-building walk: 0 lines, 1 along the side
    255: (0, "map_manage", None),  # start a boundary edit
}
REMOTE_TASKS = (2, 3, 15)  # remote control needs remote_control (3 ends it, 15 sets the blade) over Bluetooth
JOY_V, JOY_W = 80, 36  # largest joystick values the app sends (linear, angular)
BLE_OPTIONS = ("ble", "wifi_setup", "remote_control")
OP_ZONES, OP_FIND, OP_EDIT, OP_EDIT_END = 102, 9, 204, 201
EDIT_OPS = (214, 215, 218, 219, 220, 221, 224, 234)  # sent inside edit mode (204 ... 201)

FLAG = {"value": (0, 1)}
TIME_ZONE = re.compile(r"[A-Za-z][A-Za-z0-9_+-]{0,31}(/[A-Za-z0-9_+-]{1,32}){0,2}")  # an IANA zone name's shape
CLOCK = (1_700_000_000, 4_000_000_000)  # unix s: a clock before late 2023 or past 2096 is refused
WINDOW = [(0, 1439), (0, 1439)]
# The PRE record, slot by slot: version (written 0), map, zone (0 map-wide), efficiency, cutting height mm, direction
# mode, direction angle, auto edge, ?, obstacle avoidance at edges, edge blade offset, edge laps, LiDAR obstacles,
# lowest obstacle cm, obstacle distance cm, AI mask, safe edge, ?, ?, turning. Slots 8, 17, 18 are unknown and
# written back as read.
ANY = (-1, 1 << 16)
# 3: 3 = rush, and 4: up to 10 cm, on four-wheel-drive models only (settings.pre_allowed checks the model); 17
# obstacle sensitivity and 18 trimmer stay ANY: a record is written back whole as read, whatever other models keep there
PRE_SLOTS = [(0, 0), (0, MAP_SLOTS - 1), (0, 255), ("in", (0, 1, 3)), ("in", tuple(range(30, 105, 5))), (0, 2),
             (0, 179), (0, 1), ANY, (0, 1), (0, 1), (0, 20), (0, 1), ("in", (5, 10, 15, 20)), ("in", (10, 15, 20)),
             (0, 7), (0, 1), ANY, ANY, (0, 1)]

# Settings writes (m "s"), all behind settings_write. key -> spec of d.
WRITES = {
    "WRP": {"value": (0, 1), "time": (0, 24), "sen": (0, 2)},  # rain protection: on, hours to wait, sensitivity
    "FDP": FLAG,  # frost protection
    "DND": {"value": (0, 1), "time": WINDOW},  # do not disturb: on, [start, end] minutes
    "LOW": {"value": (0, 1), "time": WINDOW},  # low speed at night: on, [start, end] minutes
    "CLS": FLAG,  # child lock
    "PATH": FLAG,  # avoid obstacles on the paths between zones
    "PROT": FLAG,  # navigation path: 0 direct, 1 varied
    "STUN": FLAG,  # back to the station after an hour paused or idle
    "AOP": FLAG,  # photograph obstacles the camera recognises (the A1 Pro has no camera)
    "VOL": {"value": (0, 100)},
    "VOICE": {"value": [(0, 1)] * 4},  # prompts: regular, work status, special status, errors
    "LIT": {"value": (0, 1), "time": [(0, 1440), (0, 1440)], "light": [(0, 1)] * 4, "fill?": (0, 1)},
    "ATA": {"value": ("rec", [(0, 1)] * 3, 3, 4, (0, 1))},  # anti-theft record; [0] lift alarm
    "BP": {"on": ("bool",), "day": (1, 7)},  # continue from the stop point, kept this many days. Off clears them
    "BAT": ("any", {"type": ("is", "charging"), "value": [(0, 1), (0, 1439), (0, 1439)]},  # custom charging window
            {"type": ("is", "power"), "value": [(5, 50), (50, 100), (0, 1)]}),  # go home at %, resume at %, resume
    "LANG": {"type": ("in", ("text", "voice")), "value": (0, 15)},  # text or voice language, an index
    "CMS": {"value": ("rec", [], 3, 8, (-1, 1 << 24))},  # consumables, written back with one counter at 0
    "PRE": ("rec", PRE_SLOTS, 16, 24, ANY),  # one mowing preference record, the list itself is d
    "PREP": {"idx": (0, MAP_SLOTS - 1), "value": (0, 1)},  # 0 one map-wide record, 1 one record per zone
    "SCHDSV3": {"i": (0, MAP_SLOTS - 1), "v": VERSION, "s": ("list", (0, 1), 1, 8, False)},  # plans on
    "MSG_ALERT": {"value": [(0, 1)] * 4},  # messages to the app: anomaly, error, task, consumables
    "TIME": {"tz": ("re", TIME_ZONE), "time": CLOCK},
    "DLS": FLAG,  # in CFG; meaning not found (the app never writes it)
    "WRF": FLAG,  # weather adaptation (vendor plugin; no A1 Pro screen)
    "PATHD": {"idx": (0, MAP_SLOTS - 1), "value": [(1, 100000), (0, 1)]},  # a path: avoid obstacles on it
    "MAPL": {"idx": (0, MAP_SLOTS - 1)},  # the current map (the app never writes it; task 200 switches)
    "WINFO": {"ft": ("str", 0, 32), "s": ("list", (0, 255), 0, 48, False), "w": ("list", (0, 255), 0, 48, False)},
                                                     # weather for the mower: hourly codes (the app never sends it)
    # Family writes: settings_write and the family's option (WRITE_FAMILY)
    "PIN": ("any", {"type": ("in", ("auth", "update")), "value": (1, 9999)}, {"type": ("is", "forget")}),
                                                     # 4 digits as a number (0000 refused); forget needs the knob held
    "LOCN": {"pos": [LON, LAT]},  # two-camera models: where the garden is
    "REC": {"value": (0, 1), "sen": (0, 2), "mode": [(0, 1)] * 4,  # camera models: person detection, sensitivity,
            "report": ("rec", [(0, 1), (0, 1)], 2, 3, ("in", (3, 10, 20)))},  # [standby, mowing, returning, patrol],
                                                                                # [alert, photo, minutes]
    "CRUISED": {"idx": (0, MAP_SLOTS - 1), "value": [(-1, 100000), (0, 100000), (0, 1), (1, 3)]},  # a patrol item:
                                                                                         # photos, laps
    "AIOBS": {"id": (0, 1 << 31), "type": ("is", "ignore")},  # ignore an AI obstacle
    "CHECK": ("any", {"mode": ("is", -1)}, {"mode": (0, 3), "status": ("bool",)}),  # self-check: -1 leave, 0 half,
                                                                    # 1 auto, 2 LiDAR, 3 camera calibration
    "DBG": {"value": ("bool",)},  # debug mode
    "ARM": {"value": (0, 1)},  # the robotic arm of one MOVA model (g2421): start, stop  # time zone and the clock, unix s (the add-on fills time)
}
# Writes that change a schedule's content: they need settings_write and schedule_edit. One plan row goes out as
# SCHDIV3 (its byte length and a new version) and then SCHDDV3 chunks of it.
SCHEDULE_WRITES = {
    "SCHDIV3": {"i": (0, MAP_SLOTS - 1), "l": (1, 2048), "v": VERSION},
    "SCHDDV3": {"s": (0, 2047), "l": (1, SCHEDULE_WRITE_CHUNK), "d": ("str", 1, SCHEDULE_WRITE_CHUNK), "v": VERSION},
}
FAMILIES = ("security", "map_manage", "camera", "maintenance")  # default off, each opens only its own entries
OPTIONS = ("commands", "settings_write", "map_edit", "schedule_edit") + FAMILIES
WRITE_FAMILY = {"PIN": "security", "LOCN": "map_manage", "REC": "camera", "CRUISED": "camera", "AIOBS": "camera",
                "CHECK": "maintenance", "DBG": "maintenance", "ARM": "maintenance"}

# Topics, by their first segment. The mower publishes /query/, /status/ (and others not measured), the broker
# answers on /result/<did>/ and sends requests on /ctrl/<did>/; replies come back on /recv/.
QUERY_TIME = "local.query_time"
QUERY_PRESIGN = "_sync.gen_presigned_url"  # the mower asks where to upload a file (uploads.py)
_PRIVATE_V4 = r"(10\.\d{1,3}|172\.(1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}"
PRESIGN_OBJ = re.compile(r"ali_dreame/\d{4}/\d{2}/\d{2}/local/-?\d{1,20}_\d{6}\."
                         r"[A-Za-z0-9]{1,16}(\.[A-Za-z0-9]{1,8}){0,3}")
PRESIGN_URL = re.compile(r"http://" + _PRIVATE_V4 + r":\d{1,5}/device-log/pack/000000/(?P<obj>[^?]+)"
                         r"\?Expires=\d{1,10}&OSSAccessKeyId=local&Signature=local")
TIME_REPLY = "local.time"
