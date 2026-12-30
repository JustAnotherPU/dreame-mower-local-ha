"""Mower side of the broker: the time answer, request/reply calls, the property cache, the poll, commands and
settings writes.

Every publish to the mower leaves through _send_ctrl or _send_result, the only two callers of broker.send_to_robot,
and each publishes what guard.py returned, nothing else. Mower payloads are data: bad JSON or odd shapes are logged
by shape, never raised, and never logged by value.
"""
import asyncio
import base64
import binascii
import collections
import hashlib
import itertools
import json
import logging
import time

from . import capabilities, codes, heartbeat, mapdata, pose, settings, tables, uploads
from .broker import RobotOffline
from .guard import BLOCK, Denied, check_ctrl, check_result

log = logging.getLogger(__name__)

CALL_TIMEOUT = 8.0
POLL_DELAY = 4.0  # s after connect before the first read (the mower subscribes first)
POLL_INTERVAL = 60.0  # s between reads of tables.POLL
MAP_INTERVAL = 1800.0  # s between checks of the map hash, the dock, the mowing preference and the schedules
SEEN_MAX = 64
RUN_SAMPLES_MAX = 2000  # battery samples kept for one task (a poll every few seconds: hours of mowing)
VOICE_TIMEOUT = 300.0  # inferred: s for the mower to fetch a voice pack (a few MB) and report 100
VOICE_STALL = 30  # 0 % pushes in a row (one a second) before the fetch counts as failed: the host is unreachable
ACK_TIMEOUT = 30.0  # s to wait for the TASK push that confirms a map edit
MAP3D_POLL = 8.0  # s without a 2:54 push before 2:54 is read (the vendor app's interval)
# inferred: the app sets no end we know of. A point cloud of one garden should take minutes; 15 min leaves room for a
# large garden and stops the 8 s reads of a job whose end never comes (the mower offline, 99:20 never pushed)
MAP3D_TIMEOUT = 900.0
WIFI_LIST_MAX = 16  # networks kept from NET
TRAIL_PAGES = 20  # MITRC pages read per poll at most
WORKING = (1, 3, 5)  # 2:1 mowing, paused, returning: a task is under way
CLOCK_SANE = (1735689600, 4102444800)  # 2025-01-01 .. 2100-01-01: outside, the host clock is wrong; do not pass it on
DOCKED = (6, 13, 15, 16)  # 2:1 charging, charged, charging paused (too hot, too cold)
COLD = 16  # 2:1 and 3:2 "charging paused: battery too cold" (cloud integration's notes, not measured)
COLD_CODES = (43, 59)  # too cold to charge; too cold to mow, returning
RAIN_CODES = (56, 57, 58)  # rain: the mower waits; 56 is the code the app clears to mow anyway
LOW_CODE, LOW_BATTERY = 54, 20  # battery low code; percent at or under which battery_low is on
DROP_POINTS, DROP_SECONDS = 20, 300  # off the dock, this many points lost within this long is a sudden drop
MISSION_FIELDS = {1: "mode", 2: "duration_min", 3: "area", 7: "result", 8: "start", 11: "scheduled",
                  14: "planned_area_m2", 60: "stop_reason"}  # 4:1 arguments kept (9 is a cloud file path: dropped)
MISSION_MODES = {0: "all_area", 1: "edges", 2: "zones", 3: "spot", 7: "patrol", 8: "edge_patrol", 9: "patrol"}
MISSION_RESULTS = {1: "finished", 2: "unfinished", 3: "interrupted"}


ALERTS = ("charge_paused_cold", "battery_low", "battery_dropping", "offline_away")


REPLY_MAX = 2000  # characters of a reply's data put on the event; longer ones are only announced


class RobotError(Exception):
    """The mower answered a call with an error instead of a result."""


def _json(payload):
    try:
        msg = json.loads(payload)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    return msg if isinstance(msg, dict) else None


def body_of(msg):
    """The part of a frame that carries method, params, result or error. Measured both ways: local.query_time comes
    wrapped in "data", properties_changed at the top level, and /recv/ replies either way."""
    data = msg.get("data")
    if isinstance(data, dict) and {"method", "result", "error"} & set(data):
        return data
    return msg


def _msg_id(msg, body):
    for v in (msg.get("id"), body.get("id")):
        if type(v) is int and v >= 0:
            return v
    return None


class _Shape:
    """An answer to announce by its shape only (robot._reply)."""
    def __init__(self, value):
        self.value = value


def _shape(value):
    """Key names and types only, for logs and /api/state: never a value."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (ValueError, RecursionError):
            return {"type": "str", "length": len(value)}
    if isinstance(value, dict):
        return {"type": "object", "keys": sorted(str(k)[:32] for k in value)[:64]}
    if isinstance(value, list):
        return {"type": "list", "length": len(value)}
    return {"type": type(value).__name__}


def _out(result):
    out = result.get("out") if isinstance(result, dict) else None
    item = out[0] if isinstance(out, list) and out and isinstance(out[0], dict) else {}
    data = item.get("d")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except (ValueError, RecursionError):
            pass
    return item.get("r"), data


class Robot:
    def __init__(self, broker, clock=time.time, poll_delay=POLL_DELAY, poll_interval=POLL_INTERVAL,
                 commands=False, settings_write=False, map_interval=MAP_INTERVAL, map_edit=False, schedule_edit=False,
                 relay=False, model="dreame.mower.g2540d", **families):
        self.broker, self._clock, self.model = broker, clock, model
        self._voice_done = None  # future: the voice pack download reached 100
        self._voice_zeros, self._voice_moved = 0, False
        self.wifi_map = None  # the mower's last Wi-Fi coverage map (uploads.wifi_map), shown on the Wi-Fi sensor
        self.wifi = None  # _wifi(NET): {"current": ssid, "networks": [{"ssid", "rssi"}]}
        self.map3d = {"state": None, "progress": None, "exists": None, "file": None}  # the last 3D map job
        self._map3d_event = None  # set on each 2:54 value while a job is followed
        self._map3d_started, self._map3d_moved = None, False  # unix s task 10 was sent; a value under 100 came
        self.upload_base = None  # () -> "http://host:port" of the upload server (uploads.py); None: no answer
        self.voice_source = None  # async (model, index) -> pack URL (voice.VoicePacks.url); None: the vendor's
        self.polling_stopped = False  # the poll loop died: entities go unavailable rather than show stale values
        self._step_errors = set()  # (step, error type) already logged
        self._poll_delay, self._poll_interval, self._map_interval = poll_delay, poll_interval, map_interval
        self.commands, self.settings_write = commands is True, settings_write is True  # handed to the guard as is
        self.map_edit = map_edit is True
        if set(families) - set(tables.FAMILIES):
            raise TypeError("unknown option")
        self.families = {f: families.get(f) is True for f in tables.FAMILIES}  # handed to the guard
        self.ble = None  # ble_link.BleLink when the Bluetooth link is on
        self.lte_seen = False  # a heartbeat has reported a 4G module
        self.schedule_edit = schedule_edit is True
        self.relay = relay is not False  # relay mode: no poll and no send; state comes from what passes by
        self.recorder = None  # relay mode: the relay.Recorder, for the Relay last app command sensor
        self.cache = {}  # (siid, piid) -> value, tables.KEPT pairs only
        self.firmware = None
        self.remember_firmware = lambda fw: None  # __main__: persist it
        self.hb_firmware = None  # the firmware on which the heartbeat was seen to agree with 3:1 (heartbeat())
        self.remember_hb_firmware = lambda fw: None  # __main__: persist it
        self.last_seen = None
        self.settings = {}  # settings.KEPT keys of CFG only
        self.cfg_keys = None  # the names of every key the mower's CFG holds (no values); None until CFG is read
        self.preference = {}  # settings.preference() of the current map
        self.schedules = None  # settings.schedules() of the current map
        self._schedule_v2 = False  # True once SCHDIV2/SCHDDV2 answered, so V3 is not retried on every poll
        self.garden = None  # mapdata.garden() of the current map
        self.position = None  # {"x", "y", "a", "source", "at"}
        self.progress = None  # pose task block of the running task
        self.events = 0  # 4:1 mission completion events seen
        self.pre_record = None  # the map-wide PRE record as read (read-modify-write starts from a fresh read)
        self.per_zone = None  # PREI: True when the map keeps one preference record per zone
        self.zone_preferences = {}  # zone id -> settings.preference(), when per_zone
        self.consumables = None  # settings.consumables()
        self.totals = None  # settings.totals()
        # last readings kept on disk (relay mode reads nothing; a restart must not blank them): "cms" CMS minutes,
        # "mihis" MIHIS d, "added_min" mission minutes counted since the last CMS, "cfg" settings.pick(CFG) and
        # "cfg_keys", "pre" the map-wide PRE record, "rain" RPET endTime
        self.counts = {}
        self.on_counts = lambda doc: None  # __main__: persist self.counts
        self.rain_until = None  # unix s rain protection holds the mower until, 0 when it does not
        self.obstacles = []  # mapdata.obstacles() of the current map
        self.stop_points = None  # RGBPSTA rows: where an unfinished task will go on
        self.trail = []  # points of the running task in mm, None between lanes (pose.trail)
        self.active_codes = None  # device codes set in the heartbeat (codes.active)
        self.last_code = None  # the last code announced on 2:2
        self.alerts = dict.fromkeys(ALERTS, False)
        self._battery_seen = []  # (time, percent) off the dock
        self.notices = collections.deque(maxlen=50)  # code changes for Home Assistant events, drained by discovery
        self.worklog = collections.deque(maxlen=50)  # recent 4:1 missions, newest last
        self.on_mission = lambda entry: None  # __main__: store it
        self.on_run = lambda entry, trail, battery, file=None: None  # __main__: store.keep_run
        self._mission_file = None
        self.run_battery = []  # [unix s, %] sampled at each poll while a task runs
        self.on_map = lambda index, md5, text: None  # __main__: keep a copy of each new map document
        self.on_schedule_backup = None  # __main__: keep a copy of a schedule document before it is changed
        self.unanswered = {}  # "s.p" -> code, for a polled pair the mower answered with a non-zero code
        self._trail_next = 0
        self._was_working = False
        self._acks = {}  # opcode -> future of its TASK push
        self._map_hash = None
        self._info_read = False
        self._next_map = 0.0
        self._pending = {}
        self._tasks = set()
        self._seen = set()
        self._ids = itertools.count(1001)
        self._mids = itertools.count(int(clock()))
        broker.on_robot_publish(self._on_publish)
        broker.on_robot_state(self._on_state)

    @property
    def online(self):
        return self.broker.robot_online and not self.polling_stopped

    def keys(self):
        """The mower's CFG key names and its capability flags (capabilities.py): what discovery's "needs" checks."""
        hb = self.heartbeat()
        if hb is not None and capabilities.has_module(hb.lte):
            self.lte_seen = True  # latched: a heartbeat that drops out must not take the 4G entities away
        return frozenset(self.cfg_keys or ()) | capabilities.flags(self.model, self.firmware, self.lte_seen)

    def heartbeat(self):
        """The decoded 1:1 heartbeat when it agrees with the 3:1 battery, else None (heartbeat.py says why).

        While 3:1 is unknown it is trusted on a firmware whose layout is already proved: heartbeat.CHECKED, or one
        on which it agreed with 3:1 before (kept across restarts). A 3:1 that disagrees always wins."""
        hb = heartbeat.decode(self.cache.get(tables.HEARTBEAT))
        battery = self.cache.get(tables.BATTERY)
        if type(battery) is int:
            if not heartbeat.consistent(hb, battery):
                return None
            if self.firmware is not None and self.hb_firmware != self.firmware:
                self.hb_firmware = self.firmware
                self.remember_hb_firmware(self.firmware)
            return hb
        fw = self.firmware
        return hb if fw is not None and (fw in heartbeat.CHECKED or fw == self.hb_firmware) else None

    def battery(self):
        """Battery percent: 3:1, else byte 11 of a trusted heartbeat, else None."""
        battery = self.cache.get(tables.BATTERY)
        if type(battery) is int:
            return battery
        hb = self.heartbeat()
        return None if hb is None else hb.battery

    def state(self):
        """Snapshot for GET /api/state: decoded values only, never the serial, the MAC or the garden geometry."""
        props = {f"{s}.{p}": (_shape(v) if (s, p) in (tables.HEARTBEAT, tables.POSE) else v)
                 for (s, p), v in self.cache.items()}
        hb = self.heartbeat()
        return {"online": self.online, "last_seen": self.last_seen, "firmware": self.firmware, "properties": props,
                "heartbeat": None if hb is None else hb.__dict__,
                # the time zone hints at where the owner lives: the Time zone entity has it, this snapshot does not
                "settings": {k: v for k, v in self.settings.items() if k != "TIME"},
                "preference": self.preference, "schedules": self.schedules, "events": self.events,
                "garden": None if self.garden is None else mapdata.summary(self.garden),
                "position_source": None if self.position is None else self.position["source"],
                "active_codes": self.active_codes, "last_code": self.last_code, "unanswered": self.unanswered,
                "consumables": self.consumables, "totals": self.totals, "rain_until": self.rain_until,
                "per_zone": self.per_zone, "obstacles": len(self.obstacles), "trail_points": len(self.trail),
                "stop_points": None if self.stop_points is None else len(self.stop_points),
                "missions": len(self.worklog),
                "commands": self.commands, "settings_write": self.settings_write, "map_edit": self.map_edit,
                **self.families,
                "schedule_edit": self.schedule_edit}

    # ---------------------------------------------------------------- mower-bound

    async def call(self, method, params, timeout=CALL_TIMEOUT):
        """Send one request on /ctrl/ and wait for its /recv/ reply; returns the result.
        Raises Denied (guard), RobotOffline, RobotError, or TimeoutError."""
        rid = self._send_ctrl(method, params)
        fut = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut  # no await since the publish: the reply cannot have been read yet
        try:
            return await asyncio.wait_for(fut, timeout)
        finally:
            self._pending.pop(rid, None)

    async def get_properties(self, pairs, timeout=CALL_TIMEOUT):
        out = []
        for i in range(0, len(pairs), BLOCK):
            result = await self.call("get_properties", [{"siid": s, "piid": p} for s, p in pairs[i:i + BLOCK]],
                                     timeout)
            if isinstance(result, list):
                self._cache_items(result, need_code=True)
                out.extend(result)
                got = {(it.get("siid"), it.get("piid")) for it in result if isinstance(it, dict)}
                for s, p in pairs[i:i + BLOCK]:
                    if (s, p) not in got:  # left out of the reply altogether
                        self.unanswered[f"{s}.{p}"] = "absent"
            else:
                log.warning("get_properties reply is not a list")
        return out

    async def setting(self, item, timeout=CALL_TIMEOUT):
        """One action 2:50 call with in = [item]. Returns (r, d) of the first out item; d parsed when it is JSON
        text."""
        return _out(await self.call("action", {"siid": tables.SETTINGS_ACTION[0], "aiid": tables.SETTINGS_ACTION[1],
                                               "in": [item]}, timeout))

    async def read_setting(self, key, data=None, timeout=CALL_TIMEOUT):
        """Settings read (m "g"), with "d" = data when given."""
        return await self.setting({"m": tables.READ_MODE, "t": key} if data is None else
                                  {"m": tables.READ_MODE, "t": key, "d": data}, timeout)

    async def read_document(self, info_key, info_data, chunk_key, chunk_fields, chunk_size):
        """A document the mower hands out in chunks (a map, a schedule). Returns (bytes, info d) or None.

        Offsets count in the mower's own unit, the "size"/"l" of each answer, which is not always the length of the
        text it carries: a map chunk answers size 400 with 400 minus one character per double quote in it (measured;
        the map's md5 then matches the text put together). So the next read starts at the reported size, and the
        whole text of each answer is kept."""
        r, info = await self.read_setting(info_key, info_data)
        if r not in (None, 0) or not isinstance(info, dict):
            return None
        length = info.get("size", info.get("l"))
        if type(length) is not int or not 0 < length <= tables.READS[chunk_key][chunk_fields[0]][1]:
            return None
        start_name, size_name, *extra = chunk_fields
        chunks, offset, total = [], 0, 0
        reads_left = 2 * -(-length // chunk_size) + 2  # every read must move on by close to a whole chunk
        while offset < length:
            reads_left -= 1
            if reads_left < 0:
                return None
            want = min(chunk_size, length - offset)
            fields = {start_name: offset, size_name: want}
            if extra:
                fields[extra[0]] = info.get("v")
            r, d = await self.read_setting(chunk_key, fields)
            text = d.get("data", d.get("d")) if isinstance(d, dict) else None
            if r not in (None, 0) or not isinstance(text, str) or not text:
                return None
            got = d.get("size", d.get("l"))
            total += len(text)
            if len(text) > want or total > length:  # a chunk carries at most what was asked (quotes count twice)
                return None
            chunks.append(text.encode())
            offset += got if type(got) is int and 0 < got <= want else len(chunks[-1])
        return b"".join(chunks), info

    async def read_map(self):
        """Read the current map when its hash changed, and the dock. Keeps the garden; logs counts only."""
        r, rows = await self.read_setting("MAPL")
        index, held = mapdata.current_slot(rows) if r in (None, 0) else (None, [])
        if index is None:
            log.info("the mower reports no current map (slots holding one: %d)", len(held))
            self.garden, self._map_hash = None, None
            return
        r, info = await self.read_setting("MAPI", {"idx": index})
        md5 = info.get("hash") if isinstance(info, dict) else None
        if md5 and md5 == self._map_hash and self.garden is not None:
            r, d = await self.read_setting("DOCK")
            self.garden = {**self.garden, "dock": pose.from_dock(d) if r in (None, 0) else self.garden["dock"]}
            return
        got = await self.read_document("MAPI", {"idx": index}, "MAPD", ("start", "size"), tables.MAP_CHUNK)
        if got is None or hashlib.md5(got[0]).hexdigest() != got[1].get("hash"):
            log.warning("map read failed or did not match its hash; keeping the last one")
            return
        try:
            document = json.loads(got[0])
        except (ValueError, UnicodeDecodeError, RecursionError):
            log.warning("map document is not JSON; keeping the last one")
            return
        r, d = await self.read_setting("DOCK")
        self.garden = mapdata.garden(document, index, pose.from_dock(d) if r in (None, 0) else None)
        self._map_hash = got[1].get("hash")
        log.info("map read: %s", mapdata.summary(self.garden))
        if isinstance(document, dict):
            log.info("map lists: %s", mapdata.shapes({k: v for k, v in document.items() if k in ("point", "spot")}))
        try:
            self.on_map(index, self._map_hash, got[0])
        except OSError as e:
            log.warning("map copy not stored: %s", type(e).__name__)

    @property
    def map_index(self):
        return None if self.garden is None else self.garden["map_id"] - 1

    async def read_extras(self):
        """Everything read every MAP_INTERVAL besides the map: preferences, schedules, consumables, totals, rain hold,
        obstacles and stop points. One failed read does not stop the others."""
        index = self.map_index
        steps = [self.read_consumables, self.read_totals, self.read_rain, self.read_wifi]
        if index is not None:
            steps = [self.read_preferences, self.read_schedules, self.read_obstacles, self.read_stop_points] + steps
        for step in steps:
            try:
                await step()
            except (RobotError, TimeoutError, Denied) as e:
                log.warning("read %s failed: %s", step.__name__, type(e).__name__)

    async def read_preferences(self):
        index = self.map_index
        r, record = await self.read_setting("PRE", {"idx": index, "region": 0})
        ok = r in (None, 0) and isinstance(record, list)
        self.pre_record = list(record) if ok else None
        self.preference = settings.preference(record) if ok else {}
        r, d = await self.read_setting("PREI", {"idx": index})
        self.per_zone = bool(d.get("type")) if r in (None, 0) and isinstance(d, dict) else None
        self.zone_preferences = {}
        if self.per_zone:
            for zone in self.garden["zones"][:tables.MAX_ZONES]:
                r, record = await self.read_setting("PRE", {"idx": index, "region": zone["id"]})
                if r in (None, 0):
                    self.zone_preferences[zone["id"]] = settings.preference(record)

    async def read_schedules(self):
        pairs = (("SCHDIV2", "SCHDDV2"), ("SCHDIV3", "SCHDDV3")) if self._schedule_v2 else (
            ("SCHDIV3", "SCHDDV3"), ("SCHDIV2", "SCHDDV2"))
        for info_key, data_key in pairs:
            try:
                got = await self.read_document(info_key, {"i": self.map_index}, data_key, ("s", "l", "v"),
                                               tables.SCHEDULE_CHUNK)
            except (RobotError, TimeoutError):
                continue
            if got is not None:
                self._schedule_v2 = info_key == "SCHDIV2"
                try:
                    self.schedules = settings.schedules(json.loads(got[0]))
                except (ValueError, UnicodeDecodeError, RecursionError):
                    self.schedules = None
                return

    async def read_consumables(self):
        r, d = await self.read_setting("CMS")
        self.consumables = settings.consumables(d) if r in (None, 0) else None
        if self.consumables is not None:
            self._read_counts("cms", d["value"])
        return d if r in (None, 0) else None

    async def read_totals(self):
        r, d = await self.read_setting("MIHIS")
        self.totals = settings.totals(d) if r in (None, 0) else None
        if self.totals is not None:
            self._read_counts("mihis", d)

    # ------------------------------------------------- consumables and totals without a poll (relay mode, restarts)

    def restore_counts(self, doc):
        """At start: the last CMS and MIHIS kept on disk, advanced by the missions counted since."""
        if not isinstance(doc, dict):
            return
        cms, mihis, pre = doc.get("cms"), doc.get("mihis"), doc.get("pre")
        added = doc.get("added_min") if type(doc.get("added_min")) is int else 0
        self.counts = {"cms": cms if settings.consumables({"value": cms}) else None,
                       "mihis": mihis if settings.totals(mihis) else None, "added_min": added,
                       "cfg": settings.pick(doc.get("cfg")) or None,
                       "cfg_keys": [k for k in doc.get("cfg_keys") or () if isinstance(k, str)][:256] or None,
                       "pre": pre if settings.preference(pre) else None,
                       "rain": doc.get("rain") if type(doc.get("rain")) is int else None}
        self._show_counts()

    def _show_counts(self):
        c = self.counts
        if c.get("cms") is not None:
            self.consumables = settings.consumables({"value": c["cms"]})
        if c.get("mihis") is not None:
            self.totals = settings.totals(c["mihis"])
        if c.get("cfg"):
            self.settings = settings.pick(c["cfg"])
            if c.get("cfg_keys"):
                self.cfg_keys = frozenset(c["cfg_keys"])
        if c.get("pre") is not None:
            self.pre_record, self.preference = list(c["pre"]), settings.preference(c["pre"])
        if c.get("rain") is not None:
            self.rain_until = c["rain"]

    def _keep_counts(self):
        try:
            self.on_counts(self.counts)
        except OSError as e:
            log.warning("consumables not stored: %s", type(e).__name__)

    def _read_counts(self, key, value):
        """A real reading from the mower (a poll, or the vendor app's read seen in relay mode) replaces the count."""
        self.counts = {**self.counts, key: value, **({"added_min": 0} if key == "cms" else {})}
        self._show_counts()
        self._keep_counts()

    def _count_mission(self, entry):
        """A finished task, counted the way the mower counts (CMS: blade, brush and service minutes all grow by the
        mowing time, measured equal on the A1 Pro) until the next real reading."""
        minutes = entry.get("duration_min")
        known = self.counts.get("cms") or self.counts.get("mihis")
        if type(minutes) is not int or not 0 < minutes < 24 * 60 or not known:
            return
        cms, mihis = self.counts.get("cms"), self.counts.get("mihis")
        if cms is not None:
            cms = [v + minutes for v in cms[:len(settings.CONSUMABLES)]] + list(cms[len(settings.CONSUMABLES):])
        if mihis is not None:
            mihis = {**mihis, "time": mihis["time"] + minutes, "count": mihis["count"] + 1,
                     "area": round(mihis["area"] + entry.get("area_m2", 0), 2)}
        self.counts = {**self.counts, "cms": cms, "mihis": mihis,
                       "added_min": self.counts.get("added_min", 0) + minutes}
        self._show_counts()
        self._keep_counts()

    def relay_reply(self, command, reply):
        """Relay mode: a 2:50 call the vendor app made and the mower's answer. A CMS, MIHIS, CFG, map-wide PRE or
        RPET read, or a CMS write (a consumable reset), gives the same readings a poll would."""
        p = command.get("params") if isinstance(command, dict) and command.get("method") == "action" else None
        items = p.get("in") if isinstance(p, dict) and (p.get("siid"), p.get("aiid")) == tables.SETTINGS_ACTION else None
        if not (isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict)):
            return
        m, t = items[0].get("m"), items[0].get("t")
        r, d = _out(reply.get("result") if isinstance(reply, dict) else None)
        if r not in (None, 0):
            return
        if m == tables.READ_MODE and t == "CMS" and "d" not in items[0] and settings.consumables(d):
            self._read_counts("cms", d["value"])
        elif m == tables.READ_MODE and t == "MIHIS" and "d" not in items[0] and settings.totals(d):
            self._read_counts("mihis", d)
        elif m == tables.WRITE_MODE and t == "CMS" and settings.consumables(items[0].get("d")):
            self._read_counts("cms", items[0]["d"]["value"])
        elif m == tables.READ_MODE and t == "CFG" and "d" not in items[0] and isinstance(d, dict) and settings.pick(d):
            if settings.consumables({"value": d.get("CMS")}):
                self.counts = {**self.counts, "cms": d["CMS"], "added_min": 0}
            self.counts["cfg_keys"] = sorted(k for k in d if isinstance(k, str) and k.isalnum() and len(k) <= 16)
            self._read_counts("cfg", settings.pick(d))
        elif m == tables.READ_MODE and t == "PRE" and settings.preference(d):
            q = items[0].get("d")
            if isinstance(q, dict) and q.get("region") == 0 and q.get("idx") in (None, self.map_index):
                self._read_counts("pre", list(d))
        elif m == tables.WRITE_MODE and t == "PRE" and settings.preference(items[0].get("d")) and items[0]["d"][1] == 0:
            self._read_counts("pre", list(items[0]["d"]))  # the app writes the whole map-wide record [map, region 0, ...]
        elif m == tables.READ_MODE and t == "RPET" and isinstance(d, dict) and type(d.get("endTime")) is int:
            self._read_counts("rain", d["endTime"])

    async def read_rain(self):
        r, d = await self.read_setting("RPET")
        end = d.get("endTime") if r in (None, 0) and isinstance(d, dict) else None
        self.rain_until = end if type(end) is int else None

    async def read_wifi(self):
        """NET: the network the mower is on and the networks it lists. The reply is cut down to SSIDs and signal
        strengths here, the first place it is looked at; nothing else of it is logged, kept or published."""
        r, d = await self.read_setting("NET")
        self.wifi = _wifi(d) if r in (None, 0) else None

    async def read_obstacles(self):
        r, d = await self.read_setting("OBS", {"idx": self.map_index})
        self.obstacles = mapdata.obstacles(d) if r in (None, 0) else []

    async def read_stop_points(self):
        r, d = await self.read_setting("RGBPSTA", {"idx": self.map_index})
        rows = d if isinstance(d, list) else []
        self.stop_points = [{"zone": x["rg_id"], "progress": x.get("pro", 0) / 100 if type(x.get("pro")) is int
                             else None} for x in rows[:tables.MAX_ZONES]
                            if isinstance(x, dict) and type(x.get("rg_id")) is int] if r in (None, 0) else None

    async def read_trail(self):
        """New trail points of the running task (MITRC pages of 60), at most TRAIL_PAGES pages per call."""
        for _ in range(TRAIL_PAGES):
            r, d = await self.read_setting("MITRC", {"idx": self._trail_next, "size": tables.TRAIL_PAGE})
            points = pose.trail(d.get("track")) if r in (None, 0) and isinstance(d, dict) else None
            if not points:
                return
            self.trail.extend(points)
            del self.trail[:-mapdata.TRAIL_MAX]
            self._trail_next += len(points)
            if len(points) < tables.TRAIL_PAGE:
                return

    async def read_info(self):
        """DEV (the firmware version only: DEV also holds the serial and the MAC) and CFG (settings.KEPT only)."""
        r, dev = await self.read_setting("DEV")
        fw = dev.get("fw") if r in (None, 0) and isinstance(dev, dict) else None
        if isinstance(fw, str) and fw and fw[:64] != self.firmware:
            self.firmware = fw[:64]
            self.remember_firmware(self.firmware)
        await self.read_cfg()
        self._info_read = True

    async def read_cfg(self):
        r, cfg = await self.read_setting("CFG")
        if r in (None, 0) and isinstance(cfg, dict):
            self.settings = settings.pick(cfg)
            self.cfg_keys = frozenset(k for k in cfg if isinstance(k, str) and k.isalnum() and len(k) <= 16)

    async def read_position(self):
        r, d = await self.read_setting("MPOS")
        found = pose.from_mpos(d) if r in (None, 0) else None
        if found is not None:
            self.position = {**found, "source": "mpos", "at": self._clock()}

    async def task(self, o, d=None):
        """One task (m "a") with the p tables.TASKS lists. The guard refuses it unless its option is on."""
        p = tables.TASKS[o][0] if o in tables.TASKS else 0
        return await self.setting({"m": tables.TASK_MODE, "p": p, "o": o} if d is None else
                                  {"m": tables.TASK_MODE, "p": p, "o": o, "d": d})

    async def json_read(self, key, d=None, via=None):
        """Any allowlisted read, its answer as a reply notice (the event entity). Private answers (tables.PRIVATE_READS)
        and long ones are announced without their data. via "ble": over the Bluetooth link."""
        item = {"m": tables.READ_MODE, "t": key} if d is None else {"m": tables.READ_MODE, "t": key, "d": d}
        r, out = await self._ble(item) if via == "ble" else await self.setting(item)
        self._reply({"read": key, **({"via": "ble"} if via == "ble" else {})}, r,
                    out if key in tables.PUBLIC_READS else None if key in tables.PRIVATE_READS else _Shape(out))
        return r, None

    async def json_task(self, o, d=None, via=None):
        """Any allowlisted task (the guard checks its option, p and d), its answer as a reply notice. Bluetooth-only
        opcodes, and any with via "ble", go over the Bluetooth link."""
        if o in tables.BLE_TASKS or via == "ble":
            p = (tables.BLE_TASKS.get(o) or tables.TASKS.get(o) or (0,))[0]
            r, out = await self._ble({"m": tables.TASK_MODE, "p": p, "o": o, **({} if d is None else {"d": d})})
        else:
            r, out = await self.task(o, d)
        self._reply({"task": o, **({"via": "ble"} if via == "ble" or o in tables.BLE_TASKS else {})}, r,
                    None if o == 14 or out is None else _Shape(out))  # task answers: their shape only
        return r, out

    async def joystick(self, v, w, cut=0):
        """One joystick frame over Bluetooth (the guard bounds it). The caller keeps sending while the stick is off
        centre and sends 0, 0 to stop, as the app does."""
        b = [*int(v).to_bytes(2, "little", signed=True), *int(w).to_bytes(2, "little", signed=True), int(cut)]
        await self._ble({"m": "r", "d": b})

    async def _ble(self, item):
        if self.ble is None:
            raise Denied("no Bluetooth link: turn on ble and set ble_token, then add the companion integration")
        result = await self.ble.request(item)
        return (None, None) if result is None else result

    def _reply(self, what, r, d):
        if isinstance(d, _Shape):
            self.notices.append({"event_type": "reply", **what, "r": r, "shape": _shape(d.value)})
            return
        text = json.dumps(d, separators=(",", ":"))
        extra = {} if d is None else {"d": d} if len(text) <= REPLY_MAX else {"too_large": len(text)}
        self.notices.append({"event_type": "reply", **what, "r": r, **extra})

    async def command(self, name, arg=None):
        """One mower command. Plain actions: start, stop, dock, pause. Tasks: resume, find, stop_returning, relocate
        (the mower leaves the dock to find a moved station), and with
        an argument mow_zones (zone ids), mow_edges ([zone, contour] pairs), mow_spots (spot ids), go_to_point (point
        ids), switch_map (map index), clear_error (one code), make_3d_map (map index, None for the current map). The
        guard refuses all of them while commands is off."""
        if name in tables.PLAIN_ACTIONS:
            siid, aiid = tables.PLAIN_ACTIONS[name]
            return await self.call("action", {"siid": siid, "aiid": aiid, "in": []})
        simple = {"resume": 5, "find": 9, "stop_returning": 13, "relocate": 19}
        if name in simple:
            return await self.task(simple[name])
        with_arg = {"mow_zones": (102, "region"), "mow_edges": (101, "edge"), "mow_spots": (103, "area"),
                    "go_to_point": (109, "point"), "switch_map": (200, "idx"), "clear_error": (11, "fault")}
        if name == "make_3d_map":
            return await self.make_3d_map(arg)
        if name == "joystick":
            return await self.joystick(*arg)
        if name in with_arg:
            o, field = with_arg[name]
            result = await self.task(o, {field: arg})
            if name == "switch_map":
                self._map_hash, self._next_map = None, 0.0  # read the new current map at the next poll
            return result
        raise Denied("unknown command")

    async def make_3d_map(self, index=None):
        """Task 10 for one map (the current one by default), then its progress followed in the background: 2:54
        pushes, 2:54 read after MAP3D_POLL s without one, until 100 %, a 99:20 push or MAP3D_TIMEOUT. OBJ is read
        before and after; only whether it names a file is logged. Returns as soon as the mower answered the task."""
        if not self.commands:
            raise Denied("the 3D map needs the commands option")  # before the OBJ read
        if self.map3d["state"] == "running":
            raise Denied("a 3D map is already being made")
        index = self.map_index if index is None else index
        if index is None:
            raise Denied("no map")
        await self._read_obj("before")
        self.map3d = {"state": "running", "progress": 0, "exists": self.map3d["exists"], "file": None}
        self._map3d_event, self._map3d_started, self._map3d_moved = asyncio.Event(), self._clock(), False
        try:
            r, d = await self.task(10, {"idx": index})
        except BaseException:
            self.map3d["state"] = "failed"
            raise
        if r not in (None, 0):
            self.map3d["state"] = "failed"
        else:
            self._spawn(self._follow_3d())
        return r, d

    async def _follow_3d(self):
        loop = asyncio.get_running_loop()
        end = loop.time() + MAP3D_TIMEOUT
        while self.map3d["state"] == "running":  # _on_state ends it too ("interrupted")
            left = end - loop.time()
            if left <= 0:
                self.map3d["state"] = "timeout"
                log.warning("3D map: no end after %d s", MAP3D_TIMEOUT)
                return
            self._map3d_event.clear()
            try:
                await asyncio.wait_for(self._map3d_event.wait(), min(MAP3D_POLL, left))
            except TimeoutError:
                try:
                    await self.get_properties([tables.MAP3D_PROGRESS])
                except (RobotError, RobotOffline, TimeoutError, Denied) as e:
                    log.info("3D map progress not read: %s", type(e).__name__)
        if self.map3d["state"] == "done":
            await self._read_obj("after")

    async def _read_obj(self, when):
        """OBJ type 3dmap: whether the mower names a stored 3D map. The name itself is never logged or kept."""
        try:
            r, d = await self.read_setting("OBJ", {"type": "3dmap"})
        except (RobotError, RobotOffline, TimeoutError) as e:
            log.info("3D map %s the job: OBJ not read (%s)", when, type(e).__name__)
            return
        name = d.get("name") if r in (None, 0) and isinstance(d, dict) else None
        names = name.values() if isinstance(name, dict) else name if isinstance(name, list) else [name]
        self.map3d["exists"] = any(isinstance(v, str) and v for v in names)
        log.info("3D map %s the job: %s", when, "the mower has one" if self.map3d["exists"] else "none on the mower")

    def _map3d_value(self, v, pushed):
        """One 2:54 value (push or read). 100 ends the job when pushed, or when read after a lower value was seen
        in this job: a stale 100 left from an earlier job must not end a new one."""
        job = self.map3d
        if job["state"] is None or type(v) is not int or not 0 <= v <= 100 or v == 100 and not (
                pushed or self._map3d_moved):
            return
        if v != job["progress"]:
            log.info("3D map: %d %%", v)
        job["progress"] = v
        if v == 100:
            self._map3d_end("100 %")
        self._map3d_moved = self._map3d_moved or v < 100
        if self._map3d_event is not None:
            self._map3d_event.set()

    def _map3d_end(self, why):
        if self.map3d["state"] in ("running", "interrupted"):
            self.map3d["state"], self.map3d["progress"] = "done", 100
            log.info("3D map finished (%s)", why)
        if self._map3d_event is not None:
            self._map3d_event.set()

    def note_upload(self, suffix, size, at):
        """A stored upload that is not the Wi-Fi map: taken as the 3D map's file when it came after task 10."""
        # shortcut: the 3D map's suffix is not known, so any upload after the job but a .txt (the log the mower sends
        # at connect) counts, a task detail included; narrow it to the suffix once one is seen
        if self._map3d_started is not None and self.map3d["state"] != "failed" and at >= int(self._map3d_started) \
                and not suffix.endswith("txt"):
            self.map3d["file"] = {"suffix": suffix[:24], "bytes": size, "at": at}

    async def write_setting(self, key, data):
        """One settings write (m "s"), then CFG read again. The guard refuses it while settings_write is off."""
        r, _ = await self.setting({"m": tables.WRITE_MODE, "t": key, "d": data})
        await self.read_cfg()
        return r

    async def set_time_zone(self, tz=None):
        """TIME as the vendor app writes it: a zone (the mower's current one by default) and this host's clock, taken
        now so a queued call never sets a stale time."""
        tz = self.settings.get("TIME") if tz is None else tz
        if not isinstance(tz, str):
            raise RobotError("time zone not read from the mower yet")
        return await self.write_setting("TIME", {"tz": tz, "time": int(self._clock())})

    async def _cfg_now(self, key):
        """CFG read now (never the cached copy) and the record of one key, or RobotError."""
        r, cfg = await self.read_setting("CFG")
        if r not in (None, 0) or not isinstance(cfg, dict):
            raise RobotError("settings not readable")
        self.settings = settings.pick(cfg)
        record = self.settings.get(key)
        if not isinstance(record, list):
            raise RobotError(f"{key} not readable")
        return list(record)

    async def _write_record(self, key, data, expected):
        """One write, then CFG read again and compared with the whole record expected: a slot that is not what was
        meant (issue #198 on an A1 Pro: the wrong anti-theft switch moved) raises a write_mismatch alert notice."""
        r, _ = await self.setting({"m": tables.WRITE_MODE, "t": key, "d": data})
        try:
            got = await self._cfg_now(key)
        except (RobotError, TimeoutError):
            log.warning("%s written, not read back", key)
            return r
        if r in (None, 0) and got != expected:
            slots = [i for i in range(max(len(got), len(expected)))
                     if i >= len(got) or i >= len(expected) or got[i] != expected[i]]
            self.notices.append({"event_type": "alert", "alert": "write_mismatch", "key": key, "slots": slots})
            log.warning("%s read back differs from the write at slots %s", key, slots)
        return r

    async def set_power(self, recharge=None, resume=None, resume_after=None):
        """Battery thresholds (BAT type power): go home at recharge %, resume at resume %, resume after charging.
        BAT read first; the charging window slots 3-5 are left as they are. The guard bounds the values."""
        bat = await self._cfg_now("BAT")
        if len(bat) < 6:
            raise RobotError("BAT not readable")
        value = [bat[0] if recharge is None else recharge, bat[1] if resume is None else resume,
                 bat[2] if resume_after is None else resume_after]
        return await self._write_record("BAT", {"type": "power", "value": value}, value + bat[3:])

    async def set_language(self, kind, index):
        """Text (slot 0) or voice (slot 1) language, an index into settings.LANGUAGES."""
        if kind not in ("text", "voice"):
            raise Denied("text or voice")
        lang = await self._cfg_now("LANG")
        if len(lang) < 2:
            raise RobotError("LANG not readable")
        expected = list(lang)
        expected[0 if kind == "text" else 1] = index
        if kind == "voice" and index not in settings.VOICE_BUILT_IN and lang[1] != index:
            await self._voice_pack(index)  # the app's flow: the mower fetches the pack, LANG only once it is at 100 %
        return await self._write_record("LANG", {"type": kind, "value": index}, expected)

    async def _voice_pack(self, index):
        self._voice_done = asyncio.get_running_loop().create_future()
        self._voice_zeros, self._voice_moved = 0, False  # a 100 counts only after a lower value: not a stale one
        try:
            url = await self.voice_source(self.model, index) if self.voice_source else None
            r, _ = await self.task(16, {"url": url or settings.voice_url(self.model, index), "type": 0})
            if r not in (None, 0):
                raise RobotError(f"voice pack fetch refused ({r})")
            try:
                await asyncio.wait_for(self._voice_done, VOICE_TIMEOUT)
            except TimeoutError:
                raise RobotError("voice pack download did not reach 100 %") from None
        finally:
            self._voice_done = None

    async def set_lift_alarm(self, on):
        return await self.set_anti_theft(0, on)

    async def set_anti_theft(self, slot, on):
        """Anti-theft record: ATA read first, one slot set (0 lift alarm, 1 off-map alarm, 2 location report; 1 and 2
        need a 4G module), the other slots kept as read, the whole record written and read back."""
        if slot not in (0, 1, 2):
            raise Denied("anti-theft slot: 0, 1 or 2")
        if slot and on and "cap:4g" not in self.keys():  # turning one off always works
            raise Denied("the off-map alarm and the location report need a 4G module")
        record = await self._cfg_now("ATA")
        if len(record) < 3:
            raise RobotError("ATA not readable")
        record[slot] = int(bool(on))
        return await self._write_record("ATA", {"value": record}, record)

    def rain_hold(self):
        """True while rain holds the mower: a rain code in the heartbeat, or an RPET end time still ahead."""
        until = self.rain_until
        return bool(set(self.active_codes or ()) & set(RAIN_CODES)) or type(until) is int and until > self._clock()

    async def mow_despite_rain(self):
        """As the app's button: clear code 56 (op 11), then start. Refused unless rain holds the mower."""
        if not self.rain_hold():
            raise Denied("rain is not holding the mower")
        r, _ = await self.command("clear_error", 56)
        if r not in (None, 0):
            return r
        return await self.command("start")

    async def reset_consumable(self, name):
        """Set one consumable counter back to 0: CMS read, that slot 0, every other value written back as read."""
        index = [n for n, _ in settings.CONSUMABLES].index(name)
        d = await self.read_consumables()
        values = d.get("value") if isinstance(d, dict) else None
        if not isinstance(values, list) or len(values) <= index:
            raise RobotError("consumables not readable")
        values = list(values)
        values[index] = 0
        r, _ = await self.setting({"m": tables.WRITE_MODE, "t": "CMS", "d": {"value": values}})
        await self.read_consumables()
        return r

    async def set_preference(self, field, value, zone=0):
        """Change one PRE field of the map-wide record (zone 0) or one zone's: read, change, write the whole record.
        Firmware with the short record answers -3 to the long one; it is then written again cut to 16 slots."""
        index = self.map_index
        found = settings.pre_value(field, value)
        if index is None or found is None:
            raise Denied("unknown preference field or value, or no map")
        slot, v = found
        if not settings.pre_allowed(field, v, self.keys()):
            raise Denied(f"{field}: this model has no such setting (or value)")
        r, record = await self.read_setting("PRE", {"idx": index, "region": zone})
        if r not in (None, 0) or not isinstance(record, list) or len(record) <= slot:
            raise RobotError("preference record not readable")
        record = list(record)
        record[0], record[1], record[2], record[slot] = 0, index, zone, v
        r, _ = await self.setting({"m": tables.WRITE_MODE, "t": "PRE", "d": record})
        if r == -3 and len(record) > 16 and slot < 16:
            r, _ = await self.setting({"m": tables.WRITE_MODE, "t": "PRE", "d": record[:16]})
        await self.read_preferences()
        return r

    async def set_schedule(self, slot, on):
        """Turn one schedule plan on (the others go off) or off. The mower checks the document version: on a stale
        one (status 1 inside d) the version is read again and the write sent once more."""
        index = self.map_index
        if index is None or not self.schedules:
            raise Denied("no schedules read yet")
        flags = [int(p["enabled"]) for p in sorted(self.schedules, key=lambda p: p["slot"])]
        if not 0 <= slot < len(flags):
            raise Denied("no such schedule slot")
        flags = [int(i == slot) for i in range(len(flags))] if on else [f if i != slot else 0
                                                                          for i, f in enumerate(flags)]
        r = None
        for _ in range(2):
            r0, info = await self.read_setting("SCHDIV3", {"i": index})
            version = info.get("v") if r0 in (None, 0) and isinstance(info, dict) else None
            if type(version) is not int:
                raise RobotError("schedule version not readable")
            r, d = await self.setting({"m": tables.WRITE_MODE, "t": "SCHDSV3", "d": {"i": index, "v": version,
                                                                                    "s": flags}})
            inner = d.get("r") if isinstance(d, dict) else None
            if inner != 1:
                r = inner if r in (None, 0) and inner is not None else r
                break
        await self.read_schedules()
        return r

    async def set_schedule_start(self, slot, task, minutes):
        """Move the start time of one all-area task of an existing plan (the only schedule content write known).
        The document is read and a copy kept first; the plan row goes out as SCHDIV3 + SCHDDV3 chunks with a new
        version, the document is read again and must match exactly, then SCHDSV3 sets the plan flags as they were.
        Refused while a task is under way or paused, for an empty plan, and for zone, edge or patrol tasks."""
        if type(slot) is not int or type(task) is not int or type(minutes) is not int or not 0 <= minutes <= 1439:
            raise Denied("slot, task and minutes 0-1439")
        index = self._plan_edit_allowed()
        text, rows = await self._schedule_rows(index)
        row = next((p for p in rows if p[0] == slot), None)
        if row is None or len(row) < 4 or not isinstance(row[3], str) or not row[3]:
            raise Denied("this plan has no task to change")
        try:
            blob = bytearray(base64.b64decode(row[3], validate=True))
        except (binascii.Error, ValueError):
            raise Denied("this plan's tasks cannot be read") from None
        at = _task_offset(blob, task)
        if at is None or blob[at + 1] != 7 or blob[at + 2] & 0x0F != 0:
            raise Denied("only an existing all-area task can be changed")
        blob[at + 3], blob[at + 4] = minutes & 0xFF, blob[at + 4] & 0xF0 | minutes >> 8
        return await self._write_plan(index, text, rows, [*row[:3], base64.b64encode(bytes(blob)).decode()])

    async def set_schedule_tasks(self, slot, frames):
        """Replace every task of one existing plan with frames, a list of (day 0-6 from Sunday, type 0 all area / 1
        zones / 2 edges, start minutes, elements), in the vendor app's encoding; an empty list empties the plan. Same
        write path as set_schedule_start: backup, SCHDIV3 + SCHDDV3, exact read back, plan flags as they were."""
        self._plan_edit_allowed()
        await self.read_map()  # zone ids and map index as they are now, not from the last poll
        index = self._plan_edit_allowed()
        text, rows = await self._schedule_rows(index)
        row = next((p for p in rows if p[0] == slot), None)
        if row is None:
            raise Denied("no such schedule plan")
        old = settings.schedules({"d": [row]}) or [{"tasks": []}]
        if old[0]["tasks"] is None or any(t["type"] not in settings.TASK_TYPES[:3] for t in old[0]["tasks"]):
            raise Denied("this plan holds a task type the add-on cannot write back (patrol or cyclic): use the app")
        zones = self._zone_ids_now()
        for day, kind, start, elements in frames:
            if kind == 1 and not set(elements) <= zones or kind == 2 and not set(elements[0::2]) <= zones:
                raise Denied("zone id not on the current map")
        blob = b"".join(settings.encode_task(*f) for f in sorted(frames, key=lambda f: (f[0], f[2])))
        return await self._write_plan(index, text, rows, [*row[:3], base64.b64encode(blob).decode()] if blob
                                      else list(row[:3]))

    def _plan_edit_allowed(self):
        """The map index, when a schedule content edit may go out now."""
        if not (self.settings_write and self.schedule_edit):
            raise Denied("schedule edits need settings_write and schedule_edit")  # before any read or backup
        if self.map_index is None:
            raise Denied("no map")
        if self.cache.get(tables.STATUS) in WORKING:
            raise Denied("no schedule edit while a task is under way or paused")
        if self.on_schedule_backup is None:
            raise Denied("nowhere to keep a backup of the schedule")
        return self.map_index

    def _zone_ids_now(self):
        return {z["id"] for z in (self.garden or {}).get("zones", ())}

    async def _write_plan(self, index, text, rows, new):
        """Write one plan row: the document kept first, SCHDIV3 then SCHDDV3 chunks under a new version, read back
        exactly, then SCHDSV3 with the plan flags as they were."""
        slot = new[0]
        try:
            self.on_schedule_backup(index, text)
        except OSError as e:
            raise RobotError(f"schedule backup not written ({type(e).__name__}): nothing sent") from None
        data = json.dumps(new, separators=(",", ":"), ensure_ascii=False).encode()
        version = int(self._clock() * 1000)
        r, d = await self.setting({"m": tables.WRITE_MODE, "t": "SCHDIV3", "d": {"i": index, "l": len(data),
                                                                                "v": version}})
        if r not in (None, 0):
            return r
        if type(d) is int and d != 0:  # the app wants d == 0: 1 version, 2 JSON, 3 size, 4 busy, 6 batch id
            raise RobotError(f"schedule write refused by the mower (code {d}); nothing written")
        for s, chunk in _utf8_chunks(data, tables.SCHEDULE_WRITE_CHUNK):
            r, d = await self.setting({"m": tables.WRITE_MODE, "t": "SCHDDV3", "d": {
                "s": s, "l": len(chunk), "d": chunk.decode(), "v": version}})
            if r not in (None, 0) or isinstance(d, dict) and d.get("r") not in (None, 0):
                raise RobotError(f"schedule chunk at {s} refused ({r if r not in (None, 0) else d.get('r')}); "
                                 "the document copy was kept")
        _, after = await self._schedule_rows(index)
        expected = [new if p[0] == slot else p for p in rows]
        if after != expected:
            self.notices.append({"event_type": "alert", "alert": "write_mismatch", "key": "SCHDDV3", "slots": [slot]})
            raise RobotError("schedule read back differs; plan flags not sent, the document copy was kept")
        r0, info = await self.read_setting("SCHDIV3", {"i": index})
        now = info.get("v") if r0 in (None, 0) and isinstance(info, dict) else None
        if type(now) is not int:
            raise RobotError("schedule version not readable")
        flags = [int(bool(p[1])) for p in sorted(rows, key=lambda p: p[0])]
        r, d = await self.setting({"m": tables.WRITE_MODE, "t": "SCHDSV3", "d": {"i": index, "v": now, "s": flags}})
        await self.read_schedules()
        inner = d.get("r") if isinstance(d, dict) else None
        return inner if r in (None, 0) and inner is not None else r

    async def _schedule_rows(self, index):
        """(document text, plan rows) of the V3 schedule of one map, read now."""
        got = await self.read_document("SCHDIV3", {"i": index}, "SCHDDV3", ("s", "l", "v"), tables.SCHEDULE_CHUNK)
        if got is None:
            raise RobotError("schedule not readable")
        try:
            rows = json.loads(got[0]).get("d")
        except (ValueError, UnicodeDecodeError, RecursionError, AttributeError):
            rows = None
        if not isinstance(rows, list) or not all(isinstance(p, list) and len(p) >= 3 and type(p[0]) is int
                                                 for p in rows):
            raise RobotError("schedule document not understood")
        if sum(bool(p[1]) for p in rows) > 1 or len({p[0] for p in rows}) != len(rows):
            raise RobotError("schedule document not as expected (one plan on at most, distinct ids)")
        return got[0], rows

    async def edit_map(self, o, d):
        """One map edit inside edit mode: 204 (222 point mode for a maintenance point), the edit, its TASK push (up to ACK_TIMEOUT), then 201 whatever
        happened, and the map read again. The guard refuses all of it unless map_edit is on. Refused while a task
        runs (the mower refuses edits then too)."""
        if o not in tables.EDIT_OPS:
            raise Denied("not a map edit")
        if self.cache.get(tables.STATUS) in WORKING:
            raise Denied("no map edit while a task is under way")
        loop = asyncio.get_running_loop()
        fut, entered = loop.create_future(), loop.create_future()
        try:
            if o == 224 or (o == 218 and d.get("type") == 3):  # maintenance points are set and deleted inside point
                self._acks[222] = entered  # mode (222), after its push; inside 204 the A1 Pro answers but keeps them
                await self.task(222, {"type": "clean_point"})
                try:
                    got = await asyncio.wait_for(entered, ACK_TIMEOUT)
                except TimeoutError:
                    got = {}
                if got.get("status") is not True:
                    raise RobotError(f"point mode not entered: {got or 'no answer'}")
            else:
                await self.task(tables.OP_EDIT)
            self._acks[o] = fut
            result = await self.task(o, d)
            try:
                ack = await asyncio.wait_for(fut, ACK_TIMEOUT)
            except TimeoutError:
                ack = None
        finally:
            self._acks.pop(o, None)
            self._acks.pop(222, None)
            await self.task(tables.OP_EDIT_END)
            self._map_hash = None
            await self.read_map()
        return result, ack

    async def rename_map(self, name):
        """Name the current map (210, outside edit mode)."""
        if self.map_index is None:
            raise Denied("no map")
        return await self.task(210, {"idx": self.map_index, "name": name})

    def _send_ctrl(self, method, params):
        """Guard, then publish one request on /ctrl/<DID>/. Returns its id. No await between check and publish."""
        did = self.broker.did
        topic = f"/ctrl/{did}/"
        if did is None or not self.broker.robot_reachable(topic):
            raise RobotOffline("mower not connected or not subscribed to /ctrl/")
        safe = check_ctrl(method, params, did, commands=self.commands, settings_write=self.settings_write,
                          map_edit=self.map_edit, schedule_edit=self.schedule_edit, relay=self.relay, **self.families)
        rid = next(self._ids)
        # measured on the A1 Pro: it answers with the envelope's did a number and the items' did a string
        envelope = {"mid": next(self._mids), "did": int(did), "id": rid, "method": method, "from": "userIot",
                    "params": safe}
        self.broker.send_to_robot(topic, json.dumps(envelope, separators=(",", ":")).encode())
        return rid

    def _send_result(self, rid, body):
        safe = check_result(body, relay=self.relay)
        try:
            self.broker.send_to_robot(f"/result/{self.broker.did}/",
                                      json.dumps({"id": rid, **safe}, separators=(",", ":")).encode())
        except RobotOffline:
            log.warning("no answer sent: mower not connected or not subscribed to /result/")

    # ---------------------------------------------------------------- connection and poll

    def _on_state(self, online):
        log.info("mower %s", "online" if online else "offline")
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(RobotOffline("mower connection changed"))
        for task in list(self._tasks):
            task.cancel()
        if self.map3d["state"] == "running":  # its follower was just cancelled; pushes can still finish it
            self.map3d["state"] = "interrupted"
        if online and not self.relay:
            self._info_read, self._next_map, self.polling_stopped = False, 0.0, False
            self._spawn(self._poll())
        status = self.cache.get(tables.STATUS)
        self._set_alert("offline_away", not online and status is not None and status not in DOCKED,
                        status=tables.STATUS_NAMES.get(status, status), battery=self.battery())

    def _spawn(self, coro):
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _poll(self):
        try:
            await self._poll_loop()
        except asyncio.CancelledError:
            raise
        except Exception:
            self.polling_stopped = True
            log.exception("polling stopped; the mower's entities are unavailable until it reconnects")

    async def _poll_loop(self):
        await asyncio.sleep(self._poll_delay)
        loop = asyncio.get_running_loop()
        while True:
            for step in self._poll_steps(loop.time()):
                try:
                    await step()
                except Exception as e:  # a bad value from the mower must not end polling
                    seen = (step.__name__, type(e).__name__)
                    level = logging.DEBUG if seen in self._step_errors else logging.WARNING
                    self._step_errors.add(seen)
                    log.log(level, "poll step %s failed: %s", *seen)
            await asyncio.sleep(self._poll_interval)

    def _poll_steps(self, now):
        steps = [self._read_poll]
        if not self._info_read:
            steps.append(self.read_info)
        if now >= self._next_map:
            self._next_map = now + self._map_interval
            steps += [self.read_map, self.read_extras]
        steps.append(self._read_motion)
        return steps

    async def _read_motion(self):
        """Decided after the poll read the status: the trail while a task runs, MPOS unless the mower drives (1:4
        pushes carry the position then)."""
        status = self.cache.get(tables.STATUS)
        if status in WORKING:
            await self.read_trail()
        if status not in (1, 5):
            await self.read_position()

    async def _read_poll(self):
        await self.get_properties(tables.POLL)
        hb = self.heartbeat()
        if hb is not None and hb.task in ("idle", "exit"):
            self.progress = None  # no task running: no progress to show
        working = self.cache.get(tables.STATUS) in WORKING
        if working and not self._was_working:  # a new task: its trail starts again at point 0
            self.trail, self._trail_next, self.run_battery = [], 0, []
        if working and type(self.cache.get(tables.BATTERY)) is int and len(self.run_battery) < RUN_SAMPLES_MAX:
            self.run_battery.append([int(self._clock()), self.cache[tables.BATTERY]])
        self._was_working = working
        self._track_codes(codes.active(self.cache.get(tables.HEARTBEAT)) if hb is not None else None)
        self._alerts()

    def _set_alert(self, name, on, **detail):
        """Keep the flag; a notice (event_type "alert") when it turns on, and one (event_type "cleared") when off."""
        if on == self.alerts[name]:
            return
        self.alerts[name] = on
        self.notices.append({"event_type": "alert" if on else "cleared", "alert": name, **detail})
        log.warning("alert %s %s %s", name, "on" if on else "off", detail or "")

    def _alerts(self):
        """Owner alerts from the cache: too cold to charge, low battery, a sudden drop off the dock."""
        status, charging = (v if type(v) is int else None for v in map(self.cache.get, (tables.STATUS, tables.CHARGING)))
        battery = self.battery()
        now = set(self.active_codes or ())
        cold = bool(now & set(COLD_CODES)) or COLD in (status, charging) or (
            self.last_code in COLD_CODES and charging != 1)  # an announced code stays until charging resumes
        self._set_alert("charge_paused_cold", cold, battery=battery)
        self._set_alert("battery_low", (battery is not None and battery <= LOW_BATTERY) or LOW_CODE in now,
                        battery=battery)
        t = self._clock()
        if status in DOCKED or battery is None:
            self._battery_seen = []
        else:
            self._battery_seen = [s for s in self._battery_seen if t - s[0] <= DROP_SECONDS] + [(t, battery)]
        drop = max((p for _, p in self._battery_seen), default=0) - (battery or 0)
        self._set_alert("battery_dropping", bool(self._battery_seen) and drop >= DROP_POINTS or (
            self.alerts["battery_dropping"] and status not in DOCKED), battery=battery, lost=max(drop, 0))

    def _track_codes(self, now):
        """Notices for codes that appeared in or left the heartbeat since the last poll."""
        if now is None:
            return
        before = set(self.active_codes or ())
        for c in sorted(set(now) - before):
            self.notices.append({"event_type": codes.describe(c)["level"], **codes.describe(c), "source": "heartbeat"})
            log.info("device code %d set: %s", c, codes.describe(c)["name"])
        for c in sorted(before - set(now)) if self.active_codes is not None else ():
            self.notices.append({"event_type": "cleared", **codes.describe(c), "source": "heartbeat"})
            log.info("device code %d cleared", c)
        self.active_codes = list(now)

    # ---------------------------------------------------------------- mower publishes

    def _cache_items(self, items, need_code):
        for it in items if isinstance(items, list) else ():
            if not isinstance(it, dict):
                continue
            key = (it.get("siid"), it.get("piid"))
            if need_code and key in tables.KEPT:
                code = it.get("code", 0)
                if code != 0 or "value" not in it:  # the pair was asked for and not answered with a value
                    self.unanswered[f"{key[0]}.{key[1]}"] = code if type(code) is int else str(code)[:16]
                    continue
                self.unanswered.pop(f"{key[0]}.{key[1]}", None)
            if "value" not in it:
                continue
            if key == tables.TASK_ACK and not need_code:
                self._task_ack(it["value"])
                continue
            if key == tables.VOICE_PROGRESS and not need_code:
                if it["value"] != self.cache.get(key):  # the mower repeats it every second
                    log.info("voice pack download: %r %%", it["value"])
                self.cache[key] = it["value"]
                done = self._voice_done
                if done is not None and not done.done():
                    v = it["value"]
                    self._voice_zeros = self._voice_zeros + 1 if v == 0 else 0
                    if v == 100 and self._voice_moved:
                        done.set_result(True)
                    elif self._voice_zeros >= VOICE_STALL:
                        done.set_exception(RobotError("voice pack not fetched: the mower stays at 0 % (host "
                                                      "unreachable?)"))
                    self._voice_moved = self._voice_moved or type(v) is int and v < 100
                continue
            if key == tables.MAP3D_PROGRESS:
                self._map3d_value(it["value"], pushed=not need_code)
                continue
            if key == tables.MAP3D_DONE:  # the value is not looked at
                if not need_code:
                    self._map3d_end("99:20")
                continue
            if key not in tables.KEPT:  # anything else, the serial included, is dropped here
                continue
            if key == tables.POWER_OFF and it["value"] == 1 and not need_code:
                self.notices.append({"event_type": "alert", "alert": "powered_off"})
                log.warning("the mower says it is turning off")
            self.cache[key] = it["value"]
            if key == tables.POSE:
                found, task = pose.decode(it["value"])
                if found is not None:
                    self.position = {**found, "source": "live", "at": self._clock()}
                if task is not None:
                    self.progress = task
            elif key == tables.ERROR and not need_code and type(it["value"]) is int and it["value"] != 0:
                self.last_code = it["value"]  # announced once; while it lasts it is also set in the heartbeat
                self.notices.append({"event_type": codes.describe(it["value"])["level"], **codes.describe(it["value"]),
                                     "source": "announced"})
                log.info("device code %d announced: %s", it["value"], codes.describe(it["value"])["name"])
            elif key == tables.SETTINGS_CHANGED and self.online:
                self._next_map = 0.0  # read CFG, the preference and the schedules again at the next poll
                self._info_read = False
        if not need_code:
            self._alerts()

    def _task_ack(self, value):
        """2:50 push {"t": "TASK", "d": {"o", "status", "error", ...}}: hands it to a waiting map edit, logs it."""
        d = value.get("d") if isinstance(value, dict) and value.get("t") == "TASK" else None
        if not isinstance(d, dict) or type(d.get("o")) is not int:
            return
        log.info("mower task %d acknowledged: status %r, error %r", d["o"], d.get("status"), d.get("error"))
        fut = self._acks.get(d["o"])
        if fut is not None and not fut.done():
            fut.set_result({k: d[k] for k in ("o", "status", "error", "id", "ids", "exe") if k in d})

    def _mission(self, params):
        """A 4:1 event as a work-log entry (units: minutes, m2, unix s), or None."""
        args = params.get("arguments") if isinstance(params, dict) else None
        if (params.get("siid"), params.get("eiid")) != tables.MISSION_EVENT or not isinstance(args, list):
            return None
        raw = {a["piid"]: a.get("value") for a in args if isinstance(a, dict) and type(a.get("piid")) is int}
        self._mission_file = raw.get(9) if isinstance(raw.get(9), str) else None  # its uploaded detail (uploads.py)
        entry = {name: raw[piid] for piid, name in MISSION_FIELDS.items()
                 if piid in raw and type(raw[piid]) in (int, float, bool)}
        mode = entry.get("mode")
        if type(mode) is int:
            entry["mode"] = MISSION_MODES.get(mode % 100, f"code_{mode}")  # current firmware adds 100
        if type(entry.get("result")) is int:
            entry["result"] = MISSION_RESULTS.get(entry["result"], f"code_{entry['result']}")
        if "area" in entry:  # current firmware sends 1/100 m2
            entry["area_m2"] = round(entry.pop("area") / 100, 2)
        entry["at"] = int(self._clock())
        return entry

    def _first(self, kind, method):
        key = (kind[:16], str(method)[:48])
        if key not in self._seen and len(self._seen) < SEEN_MAX:
            self._seen.add(key)
            log.info("first mower publish on /%s/ method %r", *key)

    def _on_publish(self, topic, payload):
        parts = topic.split("/")
        if len(parts) < 3 or parts[0] or parts[2] != self.broker.did:  # by prefix and DID, never by uid
            log.info("ignored a mower publish on an unexpected topic")
            return
        self.last_seen = self._clock()
        kind = parts[1]
        msg = _json(payload)
        if msg is None:
            self._first(kind, "(not JSON)")
            return
        body = body_of(msg)
        method, params = body.get("method"), body.get("params")
        self._first(kind, method)
        rid = _msg_id(msg, body)
        if self.relay and kind in ("query", "recv"):  # the vendor broker answers; the app's reads fill the cache
            if kind == "recv" and isinstance(body.get("result"), list):
                self._cache_items(body["result"], need_code=False)
            return
        if kind == "query":
            if method == tables.QUERY_TIME and rid is not None:
                now = int(self._clock())
                if not CLOCK_SANE[0] <= now <= CLOCK_SANE[1]:
                    log.warning("time request not answered: this host's clock looks wrong (%d)", now)
                else:
                    self._send_result(rid, {"method": tables.TIME_REPLY, "params": now})
            elif method == tables.QUERY_PRESIGN and rid is not None and self.upload_base is not None:
                suffix = params.get("suffix") if isinstance(params, dict) else None
                reply = uploads.presign_reply(suffix, self.upload_base(), self.broker.did, self._clock())
                if reply is None:
                    log.info("upload address not given: %s", uploads.refusal(suffix))
                else:
                    log.info("upload address given for a .%s file", suffix)
                    self._send_result(rid, reply)
            else:
                log.info("mower query %.48r not answered (only local.query_time is), params %s", method,
                         _shape(params))
        elif kind == "recv":
            self._resolve(rid, body)
        elif kind == "status" and method == "properties_changed":
            self._cache_items(params, need_code=False)
        elif kind == "status" and method == "event_occured":
            self.events += 1  # not acknowledged: an ack was never measured on the mower
            if isinstance(params, dict):
                log.info("mower event %r.%r", params.get("siid"), params.get("eiid"))
                entry = self._mission(params)
                if entry is not None:
                    self.worklog.append(entry)
                    self._count_mission(entry)
                    self._next_map = 0.0  # consumables, totals and obstacles changed: read them at the next poll
                    try:
                        self.on_mission(entry)
                        # shortcut: the trail as last polled, points after the last MITRC read are missing
                        self.on_run(entry, list(self.trail), list(self.run_battery), self._mission_file)
                    except OSError as e:
                        log.warning("work log entry not stored: %s", type(e).__name__)

    def _resolve(self, rid, body):
        fut = self._pending.get(rid)
        if fut is None or fut.done():
            log.info("mower reply for no waiting call (late or unknown id)")
        elif "result" not in body and "error" in body:
            fut.set_exception(RobotError(str(_shape(body["error"]))))
        else:
            fut.set_result(body.get("result"))


def _ssid(v):
    return v[:32] if isinstance(v, str) and v and v.isprintable() else None


def _wifi(d):
    """NET's answer as {"current": ssid, "networks": [{"ssid", "rssi"}]}, built from those two fields only, or None."""
    if not isinstance(d, dict):
        return None
    rows = d.get("list") if isinstance(d.get("list"), list) else []
    return {"current": _ssid(d.get("current")),
            "networks": [{"ssid": _ssid(x.get("ssid")), "rssi": x["rssi"] if type(x.get("rssi")) is int else None}
                         for x in rows[:WIFI_LIST_MAX] if isinstance(x, dict) and _ssid(x.get("ssid"))]}


def _task_offset(blob, n):
    """Byte offset of task n in a framed schedule blob (0xAA, length, ..., 0xED), or None."""
    i = 0
    for _ in range(n + 1):
        if i + 7 > len(blob) or blob[i] != 0xAA or blob[i + 1] < 7 or i + blob[i + 1] > len(blob) \
                or blob[i + blob[i + 1] - 1] != 0xED:
            return None
        at, i = i, i + blob[i + 1]
    return at


def _utf8_chunks(data, size):
    """(byte offset, chunk) pieces of at most size bytes, never cutting a UTF-8 character."""
    i = 0
    while i < len(data):
        j = min(i + size, len(data))
        while j < len(data) and data[j] & 0xC0 == 0x80:
            j -= 1
        yield i, data[i:j]
        i = j
