# Mower protocol notes

Measured live on one Dreame A1 Pro (model `dreame.mower.g2540d`, firmware 4.3.6) on 10 Dec, with reads only. Nothing
in this file was learned by sending a command or a write. Everything here is what that mower did on that day. Other
models and firmware may differ. Values in examples are synthetic.

Each section says where its facts come from: **measured** (read from this mower), or **from the cloud
integration** (the community Home Assistant integration's protocol notes, not checked on this mower).

## Connection

- MQTT 3.1.1 over TLS, port 19973.
- CONNECT: client id `device_<did>`, username `<did>`. The DID can be negative (`device_-123456789`).
- The mower subscribes to `/ctrl/<did>/` and `/result/<did>/`.
- Broker name: not measured on the mower. The add-on assumes the Dreame vacuum name,
  `10000.mt.<region>.iot.dreame.tech`. The built-in DNS logs what the mower really asks for.

## Topics

| Direction | Topic | Content |
|---|---|---|
| mower to us | `/query/<did>/<uid>/<model>/<region>/` | `local.query_time` |
| us to mower | `/result/<did>/` | the `local.time` answer |
| mower to us | `/status/<did>/<uid>/<model>/<region>/` | `properties_changed` pushes, events |
| us to mower | `/ctrl/<did>/` | requests (`get_properties`, `action`) |
| mower to us | `/recv/...` | replies to requests |

The add-on matches the mower's topics by first segment and DID, never by uid.

## Time query

The mower publishes, wrapped in `data`:

```json
{"did": "-123456789", "id": 42, "data": {"id": 42, "method": "local.query_time", "params": {}}}
```

The answer goes to `/result/<did>/`:

```json
{"id": 42, "method": "local.time", "params": 1765380000}
```

`params` is the Unix time in whole seconds. Other queries get no answer.

## Property pushes

Top level, not wrapped:

```json
{"did": "-123456789", "id": 31, "method": "properties_changed",
 "params": [{"siid": 2, "piid": 1, "value": 13}]}
```

## Reading properties

Request on `/ctrl/<did>/`. The notes write the envelope `did` as a number and each item's `did` as a string; the
add-on sends it that way. Not verified: Dreame vacuums take a string in both places.

```json
{"mid": 1765380001, "did": -123456789, "id": 1001, "method": "get_properties", "from": "userIot",
 "params": [{"did": "-123456789", "siid": 2, "piid": 1}]}
```

The reply comes on a `/recv/` topic, either at the top level or wrapped in `data`; the add-on reads both:

```json
{"id": 1001, "result": [{"siid": 2, "piid": 1, "code": 0, "value": 13}]}
```

Pairs that answered: 1:1-4, 1:50-55, 2:1-2, 2:50-67, 3:1-2, 5:100-108, 6:1, 6:3, 99:10, 99:20. siid 4 has no
properties; 4:1 is an event (mission completion). A request that held a pair the mower does not have got no reply
at all, so the add-on never sends one.

1:5 is the serial number. The add-on never reads it, and drops it if a push carries it.

## Properties the add-on uses

| Pair | Meaning | Values |
|---|---|---|
| 1:1 | heartbeat | 20 bytes, see below |
| 2:1 | status | 1 mowing, 2 standby, 3 paused, 4 error, 5 returning, 6 charging, 13 charged, 14 updating |
| 2:2 | error code | number; no name table yet |
| 3:1 | battery | percent |
| 3:2 | charging state | 2 seen while docked and full; other values not seen |

Home Assistant `lawn_mower` activity from 2:1: mowing (1), idle (2), paused (3), error (4), returning (5), docked (6
and 13). Updating (14) has no activity; the activity becomes unknown and the status sensor says `updating`.

## Heartbeat (1:1)

20 bytes. The layout is from the cloud integration; the recorded value fits it (measured, docked and full,
3:1 = 100):

```
index: 0   1 2 3 4 5 6 7 8 9 10 11  12  13  14 15 16  17  18  19
value: 206 0 0 0 0 0 0 0 0 0 0  100 193 255 0  0  128 171 127 206
```

| Byte | Meaning |
|---|---|
| 0, 19 | 0xCE frame marker |
| 1-10 | active device codes as a bitmask (code = byte index x 8 + bit). Not decoded yet. |
| 11 | battery percent; bit 7 set while charging |
| 12 | low nibble: main state + 1 (4 = working) |
| 13 | sub state; while working, 33 + the task (0 mowing, 1 returning to charge, 2 returning for an error, ...) |
| 14 | bits 0-1 location state, bits 2-4 docking state (0 in the station) |
| 17 | Wi-Fi RSSI, signed (171 = -85 dBm) |
| 18 | cellular RSSI; 127 means no 4G module (this unit has none) |

The add-on shows the heartbeat's task, location, docking and Wi-Fi only while byte 11 equals 3:1. There is no
remaining-time field anywhere we have seen, so the remaining-time sensor stays unknown. An earlier version of this
file described a byte-9 battery layout; that layout belongs to another robot family and is wrong for this mower.

## Settings, maps and tasks: action 2:50

One action carries reads, writes and tasks. Request on `/ctrl/<did>/`:

```json
{"siid": 2, "aiid": 50, "in": [{"m": "g", "t": "CFG"}]}
```

The reply carries `out: [{"r": status, "d": data}]`, `r` 0 on success. `m` is the mode: `g` reads, `s` writes,
`a` starts a task (`o` is the opcode, `p` a sub-mode). Other plain actions (5:1 start and so on) take `"in": []`.

### Reads used (measured)

| Key | `d` sent | Answer |
|---|---|---|
| `DEV` | none | `fw`, `mac`, `ota`, `sn`. The add-on keeps `fw` and drops the rest. |
| `CFG` | none | all settings as one object (below). |
| `MAPL` | none | one row per map slot: `[index, current, holds a map, has a backup, ...]` |
| `MAPI` | `{"idx": n}` | `{"hash": md5, "idx", "size"}` of slot n's map document |
| `MAPD` | `{"start", "size"}` | one chunk of the map document (below) |
| `DOCK` | none | `{"dock": {"x", "y", "yaw", ...}}` |
| `MPOS` | none | `{"x", "y", "yaw"}`; all zeros while docked |
| `PRE` | `{"idx": map, "region": zone}` | mowing preferences, a list of 20 numbers |
| `SCHDIV3` | `{"i": n}` | `{"i", "l": length, "v": version}` of the schedule document |
| `SCHDDV3` | `{"s": start, "l": length, "v": version}` | a chunk of the schedule document as text |
| `CMS` | none | `{"value": [blade, brush, robot, ...]}` minutes used; full lives 6000, 30000, 3600 |
| `MIHIS` | none | `{"area" m2, "time" min, "count", "start"}` totals |
| `RPET` | none | `{"endTime"}`: when a rain hold ends, 0 when none |
| `PREI` | `{"idx": map}` | `{"type": 0 map-wide / 1 per zone, "ver"}` |
| `RGBPSTA` | `{"idx": map}` | `[{"rg_id", "pro" (1/100 %), ...}]`: where an unfinished task goes on |
| `OBS` | `{"idx": map}` | `{"obstacle": [{"id", "type", "data": [[x, y] cm]}]}`; no answer from this mower |
| `MITRC` | `{"idx", "size": 60}` | `{"track": base64}`, 5 bytes per point as in the 1:4 pose, only while a task runs |

### CFG (measured)

On this mower `CFG` held these keys: `AOP`, `ATA`, `BAT`, `BP`, `CLS`, `CMS`, `DLS`, `DND`, `FDP`, `LANG`, `LIT`,
`LOW`, `MSG_ALERT`, `PATH`, `PRE`, `PROT`, `REC`, `STUN`, `TIME`, `VER`, `VOICE`, `VOL`, `WRF`, `WRP`. The add-on
keeps `WRP` `[on, hours, sensitivity]`, `FDP`, `DND` `[on, start, end]` (minutes after midnight), `LOW` `[on, start,
end]`, `BAT` `[recharge %, resume %, resume after, window on, start, end]`, `ATA` `[lift, off map, location]`, `BP`
`[on, days]`, `LIT` `[on, start, end, standby, working, charging, error, ...]`, `VOICE` (4 flags), `LANG` `[text,
voice]`, `VOL` 0-100 and `CLS`, `PATH`, `PROT`, `STUN`, `AOP`. `PATH` arrives as a JSON bool. `TIME`, `VER`, `REC`,
`DLS`, `WRF`, `MSG_ALERT` and `CMS` (read on its own) are not kept.

### PRE (measured shape, meaning from the cloud integration)

`[version, map, zone, efficiency, height_mm, direction mode, angle, auto edge, ?, edge obstacle avoidance, blade
offset, edge laps, LiDAR, obstacle height, obstacle distance, AI mask, safe edge, ?, ?, turning]`. Height is in
millimetres (45 = 4.5 cm), 30-70 in steps of 5. The add-on reads it for the map (zone 0) and, when `PREI` says
per zone, for each zone. A write sends the whole record back as `d` with slot 0 set to 0; an answer of -3 means
the mower wants the first 16 slots only.

### Map document (measured)

`MAPI` gives the md5 and size; `MAPD` gives chunks of at most 400. The joined text is a JSON document whose md5 equals
`MAPI`'s hash (checked). One quirk: `start` and `size` count each `"` twice (as if the text were escaped), while the
chunk text carries it once. So a chunk answers `size: 400` with fewer characters. The add-on moves `start` on by the
`size` the mower reports and keeps the whole chunk text; the md5 check confirms the result.

The document's keys: `map`, `name`, `total_area`, `point`, `spot`, `semantic`, `cut_relation`, `trajectory`. Each
`map` item has an `id`, a `type` and a polygon:

| type | meaning | polygon |
|---|---|---|
| 0 | mowing zone | `data`; also `name`, `area` in m2 |
| 1 | path between zones | `data` |
| 2 | no-go area or line | `description.points` (`description.type` 1 is a line) |

Units are centimetres. The shoelace area of the measured zone agreed with its `area` within 0.6 %.

### Frame

`/api/garden` uses one frame for everything: millimetres, the mower's own origin, **x to the right and y up**, as on a
maths graph (an SVG or canvas drawing must flip y). The y-up direction is from the cloud integration's notes and was
not checked against the real garden. Angles are degrees, converted from the mower's units; their zero direction and
sense of rotation were not checked.

- Zones, paths and no-go: map document points x 10.
- `DOCK`: `x`, `y` in cm (x 10), `yaw` in tenths of a degree.
- `MPOS`: `x`, `y` in cm (x 10), `yaw` in 1/255 of a turn.
- 1:4 pose (from the cloud integration, not seen yet: the mower pushes 1:4 only while it drives): x and y are signed
  20-bit values in cm, heading in 1/255 of a turn. The task part gives the zone id, percent x 100, and the zone area
  and mowed area in 1/100 m2. See `mower_local/pose.py`.

`boundary` is the zone outline when there is one zone, else the convex hull of all zones. This mower's map has no
separate boundary polygon. Fields the mower does not have become empty lists.

### Schedules (measured shape, layout from the cloud integration)

`SCHDIV3` then `SCHDDV3` in chunks of 100 give `{"d": [[slot, enabled, name, tasks], ...], "v": version}`. `tasks`
is base64 of frames `0xAA, length, day << 4 | type, start low byte, start high nibble, 0, zone ids..., 0xED`
(type 0 all area, 1 zones). Here `l` counts plain characters (no escaping quirk). The vendor app's writes, recorded
over relay mode on 11 Dec, confirm the frame: `AA 07 (day << 4 | type) start-low start-high 00 ED`, Sunday = 0,
start in minutes (`0x0564` = 23:00). A plan row without its fourth item has no tasks; the app deletes tasks that way.

### Writes (format from the cloud integration; checked against the vendor app over relay mode on 11 Dec)

Each is checked field by field by `mower_local/guard.py` against `tables.WRITES`, which is the reference.

| Key | `d` |
|---|---|
| `WRP` | `{"value": 0/1, "time": hours 0-24, "sen": 0-2}` |
| `FDP`, `CLS`, `PATH`, `PROT`, `STUN`, `AOP` | `{"value": 0/1}` |
| `DND`, `LOW` | `{"value": 0/1, "time": [start, end]}` in minutes |
| `BAT` | `{"type": "charging", "value": [on, start, end]}`, or `{"type": "power", "value": [return %, resume %, resume after 0/1]}` (the add-on allows 5-50, 50-100, return below resume). The app always sends 1 as the third value and has no control for it |
| `ATA` | `{"value": [lift, off map, location]}` (the whole record; the add-on writes slots 1 and 2 as 0) |
| `LANG` | `{"type": "text" or "voice", "value": 0-15}` |
| `BP` | `{"on": true/false, "day": 1-7}` |
| `LIT` | `{"value", "time": [start, end], "light": [4 flags]}` |
| `VOL` | `{"value": 0-100}` |
| `VOICE` | `{"value": [4 flags]}` |
| `CMS` | `{"value": [the whole list]}` with the slot to reset at 0 |
| `PRE` | the 16 to 24 slot list itself (the app sends 21 slots, slot 0 at 0; slot 20 was 30, meaning unknown) |
| `SCHDSV3` | `{"i": plan, "v": version, "s": [0/1 per plan]}`; status `d.r`, 1 means a stale version |
| `SCHDIV3` | `{"i": map, "l": byte length of one plan row, "v": new version}` (`schedule_edit`) |
| `SCHDDV3` | `{"s": byte offset, "l": bytes, "d": text, "v": the same version}`, 50 bytes at most (`schedule_edit`) |

Schedule start-time edit (as EvotecIT's client does it on an A2): the plan row `[id, enabled, name, base64]` as
compact JSON goes out as `SCHDIV3` then `SCHDDV3` chunks, with a version in milliseconds. The document is read again
and must match, then `SCHDSV3` sets the plan flags as they were with the version just read. Only a task frame of 7
bytes with type 0 is changed: start low byte, and the low nibble of the next byte. On this mower the offsets count
plain characters, without the doubled quotes of map reads (the app sent a 49-character row as `l: 49`). The mower
keeps its own version: the `SCHDDV3` answer carries it in `d.v` (a small number, not the milliseconds sent), and
`SCHDIV3` reads it back. `SCHDSV3` with that version answers `d.r` 0 and a new version; with a stale one it answers
`d.r` 1 and the current version, which the app then resends. The app also reads `SCHDTV3` `{"t": 1}` (answer 0,
meaning unknown).

Mow despite rain: task 11 `{"fault": 56}` then start 5:1 (antondaubert's service). Rain codes 56, 57, 58; `RPET`
`{"endTime": unix s}`, 0 when there is no hold.

### Commands and map edits (format from the cloud integration; find, dock, stop returning and clear error sent 11 Dec, the rest never sent to this mower)

Start, stop, dock, pause: action 5:1, 5:2, 5:3, 5:4 with `"in": []`. Everything else is a task on 2:50,
`{"m": "a", "p": p, "o": op, "d": ...}`; `tables.TASKS` lists each op with its `p` and `d` shape: resume 5, find 9,
clear code 11, stop returning 13, edge mowing 101, zones 102, spot 103, go to point 109, switch map 200. Map edits
(214, 215, 218, 219, 220, 221, 224, 234) run between enter edit mode (204) and leave edit mode (201), and the mower
acknowledges each with a 2:50 push `{"t": "TASK", "d": {"o", "status", "error"}}`. Rename map is 210, outside edit
mode. Map delete, backup and restore (205-209) are never sent and have no code.

Recorded from the vendor app over relay mode (11 Dec): rename map `{"m": "a", "o": 210, "p": 0, "d": {"name":
"Map1", "idx": 0}}`; rename zone, between 204 `p: 0` and 201 `p: 1`, `{"m": "a", "o": 219, "p": 0, "d": {"name":
"Zone1", "region": 1}}`. Each is answered `r: 0`. A map that was never renamed stores `"name": ""` and the app shows a
default name; renaming it back to that default stores the name, so the map's md5 and size change while the geometry
stays the same.

### Device codes

Measured: the mower leaves 2:2 out of `get_properties` replies (absent, not an error code). From the cloud
integration's notes, not measured: 2:2 is pushed once when a code appears. The live state is in the heartbeat: bytes 1 to 10, bit n of byte b is code (b - 1) x 8 + n. Code 79
is always set and is ignored. Names and levels are in `mower_local/codes.py` (the add-on's own wording).

### Events

4:1 (task finished): piid 1 mode (+100 on current firmware: 0 all, 1 edge, 2 zones, 3 spot), 2 minutes, 3 area in
1/100 m2, 7 result (1 finished, 2 unfinished, 3 interrupted), 8 start time, 11 scheduled, 13 charging stops, 14
planned area, 16 map name, 60 stop reason. 9 (a cloud file path) is dropped.

### Pushes the add-on uses

- 1:4: pose and task progress (above).
- 2:51: a setting changed; the add-on reads `CFG`, the map, `PRE` and the schedules again.
- 2:56: `{"status": [[zone, code]]}`, per-zone state (-1 queued, 0 mowing, 2 done, 4 paused).
- 2:64: weekly statistics, passed on raw.
- 2:50 `TASK`: the acknowledgement of a map edit.

## Not measured

- Whether the envelope `did` of a request must be a number or a string.
- The broker DNS name and whether MOVA mowers use port 19973.
- Whether the mower sends `dev_start` or `_otc.info` (Dreame vacuums do). Firmware now comes from `DEV`.
- Whether the mower wants an acknowledgement for events (vacuums resend events until acknowledged). None is sent.
- Every command, write and map edit above: their answers, and whether the mower acts on them.
- The 1:4 layout and MITRC on this mower, the y direction against the real garden, and the schedule task frames.
- Why `OBS` gets no answer, and the 2:64 fields.
- Whether the text language slot of `LANG` uses the same 16-name list as the voice slot.
- `PIN`, `ARM`, task 12 and `LOCN`: formats seen in another model's app only; not ported.
