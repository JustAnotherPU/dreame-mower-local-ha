# Changelog

## 0.6.8

- A schedule with a frame the add-on cannot read is reported as unreadable (`tasks: null`) as a whole. It was listed up
  to that frame, so a dashboard writing the list back would have dropped the rest.

## 0.6.7

- The Map items sensor shows its attributes (0.6.6 published them without announcing them).

## 0.6.6

- New Map items sensor for dashboards: the no-go areas, spot areas, maintenance points and zone names of the current
  map as they are now, the edges that edge mowing takes (`[zone, index]`, also in `GET /api/garden`), and whether
  `map_edit` is on (`can_edit`).
- The Schedules on sensor says whether schedules can be edited (`can_edit`: `settings_write` and `schedule_edit`).

## 0.6.5

- Relay mode: settings no longer stay unknown after a restart. The vendor app's CFG reads (child lock, lights,
  frost and rain protection, do not disturb, charging window and the other CFG settings), its map-wide PRE reads
  and writes (cutting height, mowing mode and the other mowing preferences) and its RPET reads (rain hold) are taken
  from the mower's answers as they pass, and kept on disk with the consumables.

## 0.6.4

- Relay mode: right after a restart, before the mower pushes its status, the mower entity reads "docked" when the
  trusted heartbeat says the mower is in the station, instead of unknown. A pushed status always wins.

## 0.6.3

- Relay mode: blades, brush and maintenance life and the lifetime totals no longer wait for a poll the add-on never
  makes. Every CMS or MIHIS read the vendor app does is taken from the mower's answer as it passes, and so is a
  consumable reset made in the app. The last readings are kept on disk across restarts. Each finished task adds its
  mowing minutes the way the mower counts them (blade, brush and maintenance minutes all grow by the mowing time)
  until the next real reading; the blades entity shows the minutes counted since in `counted_since_read_min`.

## 0.6.2

- Relay mode: battery, task, Wi-Fi signal and device codes no longer stay unknown after the add-on restarts. In relay
  mode the add-on sends nothing, so the 3:1 battery only comes back when the mower pushes it, which a docked, charged
  mower may not do for days. The 1:1 heartbeat (polled by the vendor cloud) is now trusted on its own on a firmware
  where it has already been seen to agree with 3:1, either built in (4.3.6_0623 on the A1 Pro) or remembered from
  an earlier agreement. A 3:1 that disagrees still wins. Blades and other consumables still wait for the next read.

## 0.6.1

- Features the A1 Pro lacks but other models have are offered on those models only. The add-on reads the model id
  and the firmware build and applies the same gates as the vendor app (docs/PROTOCOL.md, "Model gates"): 4G signal
  in bars, off-map alarm and real-time location (with a 4G module), rain sensitivity, fill light, EdgeMaster,
  obstacle sensitivity, trimmer attachment, AI obstacle types, rush mode and cutting heights up to 10 cm.
- The lift alarm switch now keeps the off-map and location slots as read. It used to write them as 0, which on a
  mower with a 4G module would have turned both off.
- Bluetooth: reads tested on the A1 Pro through an ESPHome proxy. When the proxy refuses notifications, the add-on
  reads the reply back after each write, and waits up to 15 s for it.
- Nothing new in this version was sent to a mower; the A1 Pro has none of these features.

## 0.6.0

- Four new options, all off by default, open the rest of the vendor plugin's Wi-Fi commands, one family each.
  `security` opens the lock task (12) and, with `settings_write`, the PIN write. `map_manage` opens map clear,
  expand, delete, backup and restore (205-209), learning (110) and the building steps (216, 217, 225, 231, 233,
  250-254, 256, 257), and with `settings_write` the `LOCN` write. `camera` opens patrol (107, 108, 111, 112, 223),
  video on and off (400), photo (401) and turning an AI obstacle into a no-go area (17), and with `settings_write`
  the `REC`, `CRUISED` and `AIOBS` ignore writes. `maintenance` opens the plan tasks (104-106, 300, 301) and
  cutter calibration (503), and with `settings_write` the `CHECK`, `DBG` and `ARM` writes. A family's tasks need
  only its option, so `map_manage` alone can delete the mower's map.
- Bluetooth link: the add-on builds and checks every frame and a companion integration
  (`custom_components/mower_local_ble`, docs/BLE.md) passes the bytes to the mower through Home Assistant's
  Bluetooth. New options `ble`, `wifi_setup` (task 14: add, switch or delete a network), `remote_control` (tasks 2,
  3, 15 and joystick frames, with `commands` too), `ble_port` and `ble_token`. The Bluetooth-only opcodes (2, 14,
  202, 203, 211-213, 226-230, 232, 255) are accepted only by `guard.check_ble`; the MQTT path never sends them. The
  mower was seen advertising and accepting a connection through an ESPHome proxy at -80 dBm, but no byte has been
  sent to it over Bluetooth. The integration only moves bytes; its 47 unit tests run without Home Assistant, and it
  has never run inside Home Assistant.
- JSON `task` `{"o", "d", "via"}` and `read` `{"key", "d", "via"}` on `mower_local/command` send any opcode or read
  key on the allowlist, except those with their own flow (map edits, the 3D map, voice packs). The answer comes on
  the Device code event with `event_type` `reply`. Only the answers of `PIN`, `MISTA`, `CHECKI` and `SCHDTV3` come
  whole (over 2000 characters they are only announced). `DEV`, `NET`, `LOCN` and `REMOTE` answers carry no data, and
  every other read or task answer carries only its shape: key names and types. JSON `joystick` `{"v", "w", "cut"}`
  sends one frame over Bluetooth, only while the link is up, never queued behind other calls and not logged. If no
  new frame follows within 300 ms, the add-on sends the zero frame itself.
- New reads: `MISTA`, `CFGI`, `PIN`, `REMOTE`, `CHECKI`, `IOT`, `PATHI`, `PATHD`, `LOCN`, `CRUISEI`, `CRUISED`,
  `AIOBS`, `MAPBI`, `MAPBD`, `SCHDTV3`. New writes with `settings_write`: `DLS`, `WRF` (weather adaptation), `PATHD`,
  `MAPL`, `WINFO`. New tasks with `commands`: stop and pause as tasks (3, 4), the app's return-to-station button
  (6), stop returning (7), the manual-mode blade settings (15) and mowing the whole map (100).
- Set daylight saving time and Set weather adaptation switches. They show up only when the mower's `CFG` holds
  `DLS` or `WRF`, through a new check in discovery for entities that need a `CFG` key. What `DLS` does is not known.
- PIN locked and Camera on binary sensors, from bits 5 and 7 of heartbeat byte 14. Camera on also needs `REC` in
  `CFG`.
- Corrections from the vendor plugin. `ARM` is the robotic arm of one MOVA model (g2421), not an anti-theft alarm.
  The PIN is 4 digits sent as a number. Its results are 0 OK, 1 no match, 4 retry limit reached (with a lockout
  time) and 5 not in reset mode, and `g PIN` answers the lockout seconds. OTA (task 8) stays refused, since the
  firmware comes from the vendor's servers. Reset (task 0) is refused too. Video streams go through the vendor's P2P
  cloud service, so only the switch is ported.
- None of this was sent to a mower; it has only run against the fake mower in the tests.

## 0.5.21

- Message types: four switches (anomaly, error, task, consumables) that write `MSG_ALERT` `{"value": [4 flags]}`,
  the frame the vendor app sent over relay mode. What the mower does with it in local mode is not known.
- Time zone sensor, and a Sync clock and time zone button plus JSON `set_time_zone` (`{"tz": "Europe/Paris"}`)
  that write `TIME` `{"tz", "time"}` as the app does. The add-on fills `time` from its own clock; a caller can not
  set it. The zone stays out of the web state and the logs.
- Relocate after moving the station: a button and JSON `relocate` (with `commands`) that send task 19, from the
  vendor app's command table. The mower leaves the dock; not tried on a mower.
- docs: the vendor plugin's whole command table sorted by what the add-on does with each entry, and FEATURES.md
  rows for the A1 Pro app's settings that reach no mower key (area unit, the app's Bluetooth switch) and the keys
  with no A1 Pro screen (rain sensitivity, edge laps, `DLS`, `WRF`). The class counts are recounted.

## 0.5.20

- 3D map: a Make 3D map button (with `commands`) and JSON `make_3d_map` (`{"map_id": n}`, the current map when left
  out). The add-on reads `OBJ` (type `3dmap`), sends task 10 `{"idx"}`, then follows the 2:54 progress pushes and
  reads 2:54 after 8 s without one, until 100 %, a 99:20 push or 15 min. A 3D map progress sensor shows the percent,
  with `state`, `on_mower` and `file_received` as attributes; the file comes in through the upload path. Format
  from the vendor app, not yet sent to a mower.
- Wi-Fi network sensor: the SSID the mower is on, attribute `networks` with each listed network's SSID and signal
  strength, from `NET`, read at each connection and every 30 min. The add-on keeps the SSID and signal strength and
  drops the other fields. Format from the vendor app, not yet seen on this mower.
- A refused upload is logged with its reason and suffix (never the object name).
- The guard still refuses mapping (110), Wi-Fi change (14) and remote control (2) whatever the options; tests pin it.

## 0.5.19

- The Wi-Fi coverage map the mower uploads is read and published: attribute `coverage_map` on the Wi-Fi signal
  sensor and `wifi_map` in `/api/garden`, a grid in the garden's frame (mm, row 0 at the bottom) with one dBm value
  per cell, `null` where the mower did not measure. Units inferred from the one map seen: start in cm, cell size
  in m; with them the grid covers the garden exactly.
- README brought up to date (it described 0.5.3).

## 0.5.18

- `GET /api/uploads` lists the files the mower uploaded; `?name=` returns one. Seen live: right after connecting,
  the mower uploads a small `.0623.txt` file.
- Bluetooth sensor (1:53, a phone connected over Bluetooth) and a `powered_off` alert when the mower announces it is
  turning off (2:57 = 1). Both formats come from the cloud integration and were not yet seen live.

## 0.5.17

- Each finished task keeps its trail and battery curve in `runs/<unix s>.json` (100 kept); `GET /api/runs` lists
  them, `?at=<unix s>` returns one.
- The mower's upload address request (`_sync.gen_presigned_url`) is answered with an address on the add-on's own
  port (`voice_port`), where the mower can PUT or POST the file; the answer passes the guard only for a private
  address. A task's detail file, named by 4:1 piid 9, is attached to its run when it was uploaded here. Formats from
  the MOVA vacuum add-on, not yet seen on a mower.

## 0.5.16

- The pack URL names the address the mower's session reached (pinned from its first session), not
  `advertise_host`: a mower on another VLAN could not reach the latter.

## 0.5.15

- Voice packs over plain HTTP on the LAN: the A1 Pro never connected over HTTPS with the broker's certificate on an
  IP address. The guard takes `http://` only for a private IPv4 address; the vendor URL stays `https://`.

## 0.5.14

- The voice pack server listens on every address (it answers LAN peers only) on port 19977, and a port it cannot
  bind is logged instead of stopping the add-on: 0.5.13 stopped on a bind error. Port 19977: 19974 and 19980
  are the MOVA vacuum add-ons' broker and upload ports.

## 0.5.13

- Voice packs served by the add-on: on `voice_port` (19977, TLS with the broker's certificate) it hands the mower
  its own copy from `/share/mower_local/voice/<folder>/<CODE>.tar.gz`, fetched once from the vendor host or
  dropped there by hand. A voice change then needs no internet. Without a copy the mower gets the vendor URL.
- A voice fetch that stays at 0 % for 30 pushes fails at once instead of after 5 minutes; a refused task 16 fails
  at once; a 100 counts only after a lower value.
- New JSON command `set_schedule_tasks` (`settings_write` and `schedule_edit`): replaces a plan's tasks with days,
  a start time and all area, zones or edges, in the vendor app's encoding. At most 2 tasks a day at different times,
  as the app. The map is read first; a plan holding a patrol or cyclic task is left alone.
- Schedule writes stop on the mower's inner error codes (SCHDIV3 `d`, chunk `d.r`).
- A command that waited more than 15 s behind another call is dropped instead of run late; a malformed JSON
  command is logged and ignored instead of ending the MQTT session.

## 0.5.12

- Changing the voice language downloads the pack first, as the vendor app does: task 16 with the language's archive
  on the vendor's static host, a wait for the 2:53 download progress to reach 100, then `LANG`. English and Chinese
  are built in and skip the download. Task 16 sits behind `settings_write` and only takes the 32 known archive URLs.

## 0.5.11

- Deleting a maintenance point also goes inside point mode (222, 218, 201). Inside edit mode the A1 Pro answers
  but keeps the point.

## 0.5.10

- Maintenance points reach `/api/garden` (`points`), read from the A1 Pro's `{"id", "type", "point": [x, y]}`
  entries. Setting one was tested on the mower.

## 0.5.9

- The log shows the shape of the map's spot and point lists (field names and types, never values), to learn
  other models' layouts.

## 0.5.8

- A maintenance point waits for the mower to confirm point mode (the TASK push of 222) before it sends 224, as the
  app does, and stops there (with 201) when the mower refuses.

## 0.5.7

- A maintenance point is set inside point mode (task 222 `{"type": "clean_point"}`, then 224, then 201), as the
  vendor app does. Inside edit mode (204) the A1 Pro acknowledged it but kept no point.

## 0.5.6

- `/api/garden` gives each no-go area and path its id, and lists spot areas (`spots`) and maintenance points
  (`points`) with their ids, which spot mowing, go to point and delete need.

## 0.5.5

- Map edits and the code clear now send exactly what the vendor app's plugin builds: a no-go area always carries
  `radius` (0 for lines and rectangles, 0.5 to 10 m for circles), a maintenance point's heading runs 0 to 2 half
  turns (truncated, from 0 to 360 degrees), and task 11 goes with `p` 2.

## 0.5.4

- Relay mode lets the vendor app's voice pack download through (task 16 with a Dreame `audio_ogg` archive URL and
  nothing else). It used to drop it as a firmware update, so changing the voice language in the app hung on
  "Loading". Firmware URLs and task 8 are still dropped.
- Wi-Fi signal sensor in dBm, from the heartbeat (it was only an attribute of the Task sensor, which keeps it).
- AI obstacle photos (`AOP`): a binary sensor, and a switch under `settings_write` that writes `{"value": 0/1}` as the
  cloud integration does. Never sent to a mower; the A1 Pro has no camera.
- `docs/FEATURES.md`: every function of the mower, what the add-on offers and how strong the evidence is.
- Tests pin the vendor app's map rename, zone rename and charging window frames recorded over relay mode.

## 0.5.3

- Four switches for the voice prompts (regular, work status, special status, errors), written as `VOICE` with the
  other three flags kept. The format is the one the vendor app sends, recorded over relay mode.
- The charging window switch is tested on the mower: it turns on and off and reads back.

## 0.5.2

- Relay mode drops firmware updates from the vendor broker (`relay_block_ota`, on by default): OTA-looking methods,
  task opcode 8, firmware URLs, and non-JSON payloads with an `ota` key. Each drop is acknowledged to the vendor
  broker under its own packet id (PUBACK, or PUBREC and PUBCOMP), logged, recorded and sent as an `ota_blocked`
  alert event. Both directions now forward whole packets, still byte for byte.

## 0.5.1

Relay mode fixes after an independent review. Relay mode is still off by default and untested on a real mower.

- The vendor broker's address is looked up over DNS-over-HTTPS (1.1.1.1, then Google) with certificates checked.
  Plain DNS is gone: on the test network, plain DNS to public resolvers was answered locally.
- Relay mode learns nothing: a mower must be pinned by a local session first. It counts as online only after the
  vendor broker's CONNACK 0. A mower session that ends while the add-on dials never has its CONNECT sent.
- Recordings mask more: field names by part (sn, token, pin, lat, lon and others) at any depth, JSON inside strings,
  every MAC notation, URL queries, the DID as a key. They are excluded from backups, and the recordings page has a
  Clear recordings button.
- Backoff of 2 to 300 seconds after upstream failures; `upstream_insecure` needs `upstream_host`; the recorder
  checks files only when it starts a new one.

## 0.5.0

- Relay mode (`mode: relay`, off by default): the mower's session is passed byte for byte to the vendor broker, and
  every PUBLISH both ways is recorded, masked, in `/data/relay/`. The add-on sends nothing of its own in this mode,
  and the guard refuses every request. New Relay last app command sensor and a `/relay` page on ingress.
- New options `upstream_host`, `upstream_fingerprint` and `upstream_insecure` (unsafe, off). The vendor broker's
  address comes from a public resolver, and an address of this host is refused.

## 0.4.0

None of these has been sent to a real mower yet; they have only run against the fake one.

- Battery levels (`settings_write`): Set return to charge at (5-50 %), Set resume mowing at (50-100 %, above the
  return level) and Set resume after charging. Each write reads the settings first, leaves the charging window as
  it is, and reads back. Also as `set_power` on `mower_local/command`.
- Rain hold sensor, and a Mow despite rain button (`commands`) that clears code 56 and starts. The button is only
  available while rain holds the mower.
- Set text language and Set voice language selects (`settings_write`), written separately and read back. The text
  names are a guess (see the README), and a new voice may need a voice pack from the vendor cloud.
- New option `schedule_edit` (off by default, needs `settings_write` too): `set_schedule_start` moves the start
  time of an existing all-area task. The add-on keeps a copy of the schedule document first, writes the plan in
  50-byte chunks, reads the document back and only then sends the plan flags. Refused for an empty plan, other task
  types, and while a task runs or is paused.
- Lift alarm writes read the anti-theft record first, write it whole with the off-map and location alarms off (they
  need a Link Module), and read back. Any slot that comes back different fires a `write_mismatch` alert event, as
  do the battery and language writes.
- The raw `write` action no longer takes the anti-theft record, the battery levels or schedule content.
- README: what is not ported and why (PIN, alarm, lock, location, schedule day/zone/new-task encoding), and that
  Stop locks the mower until the PIN is typed on it, so automations should pause or dock instead.

## 0.3.2

- The broker listens on `advertise_host`, on the local addresses the mower's broker name resolves to, and on the
  address the pinned mower used, instead of every address. Set `bind_host` to `0.0.0.0` for the old behaviour.
- The mower's network address is pinned from its first session and kept in the add-on's storage. Another address
  can no longer connect with the mower's id, and a second connection with the same id from another address never
  replaces the mower's session. `device_ip: any` pins it again from the next session.
- At most 16 connections at once, and a connection must send its whole CONNECT within 10 seconds.
- Stop, pause and dock no longer wait behind a map edit or a settings write.
- Polling carries on after any bad value from the mower and logs each kind of failure once. If polling stops, the
  mower's entities go unavailable instead of showing old values.
- Map chunks are checked: none may carry more than was asked, the total may not exceed the announced length, and
  the number of reads is capped.
- The add-on no longer answers the mower's time request when the host clock is outside 2025 to 2100.
- The privacy test reads your mower's own values from a gitignored file (`tests/private_values.txt`) or the
  `MOWER_PRIVATE_VALUES` environment variable, and skips that check with a notice when neither is set.
- README: who can send commands (anyone who can publish on the MQTT broker, so use ACLs), what stays changed after a
  rollback, which safety settings `settings_write` can turn off, edit mode after a dropped link, the STOP button as
  the last resort, and who can read `/api/state` and `/api/garden`. THIRD_PARTY_NOTICES lists the protocol
  references and their licences.

## 0.3.1

- Alerts you can automate on, each a binary sensor plus a Device code event (`event_type: alert`) when it turns on:
  Charging paused: battery too cold (device codes 43 and 59, status or charging state 16), Battery low (20 % or
  code 54), Battery dropping fast (20 points within 5 minutes off the station) and Offline away from the station.
  The Device code event and the offline alert stay available while the mower is disconnected.
- Info codes such as "task started" no longer show on the Error and Error code sensors. They still fire the Device
  code event with `event_type: info`.
- Code 59 is now named "battery too cold: returning" and counts as a warning.
- Start and pause were tried on a real mower for the first time and worked over the local broker.
- README: installing from the add-on repository, how the DNS redirection works, the safety options, what needs the
  vendor cloud and what only works over Bluetooth. `repository.yaml` points at the right repository.

## 0.3.0

- Device codes: the heartbeat's code bits are decoded into an Error sensor (worst active code, with name and level)
  and a Device code event entity that fires once per change (`error`, `warning`, `maintenance`, `info`,
  `cleared`). Error code now shows the worst active code. Measured: the mower leaves 2:2 out of its poll replies,
  which is why it was often unknown (the add-on now records such gaps in `/api/state`). That 2:2 is only announced
  once is from the cloud integration's notes, not measured.
- Consumables (blades, station brush, maintenance) with life left and a maintenance due sensor; totals (area, time,
  tasks); a work log built from the task-finished event, kept in the add-on's storage, with a Last task sensor and
  its history; weekly statistics passed on raw.
- While a task runs: the trail (MITRC), per-zone status and stop points. `/api/garden` adds `trail`, `obstacles`,
  `zone_status` and `position` (see "Card data" in the README). Existing keys are unchanged.
- Read-only sensors for every app setting: mowing direction and angle, edge mowing, LiDAR obstacle avoidance and its
  height and distance, turning, map-wide or per-zone settings, lift alarm, child lock, path obstacle avoidance,
  navigation path, back to the station when idle, low speed at night, lights, volume, voice prompts, language,
  charging window, continue from the stop point.
- A copy of each new map document is kept in the add-on's storage (five per slot).
- Commands (`commands: true`): resume, stop returning, clear error, edge mowing, spot mowing, go to a maintenance
  point and switch map, on top of the 0.2 commands.
- Settings writes (`settings_write: true`): a control for each setting above, schedules on/off, the full mowing
  preference record per map or zone (read, change one slot, write back), consumable resets.
- Map edits behind a new `map_edit` option (off by default): rename the map, no-go areas, spot areas, maintenance
  points, ignore areas, rename, split and merge zones, delete an item. Each runs inside the mower's edit mode.
- The guard now checks every task, write and record slot by slot against one spec table. Map delete, mower-side
  backup and restore still have no code path.
- A refused CONNECT now logs the peer address and the client id's shape (hex digits masked).

## 0.2.0

- Garden map: reads the current map from the mower (checked against its md5), serves it as `GET /api/garden` in
  millimetres with y up, and reads it again only when its hash changes. `tools/garden_card.py` turns it into a
  `garden:` YAML block for a dashboard card.
- New sensors: position (`x,y`, dock position while docked), task progress, mowed area, current zone, rain
  protection, frost protection, do not disturb, cutting height, mowing mode and schedules (plans as attributes).
- Firmware now comes from the `DEV` read. The heartbeat is decoded with the mower layout (battery at byte 11), so
  the task sensor works. Remaining time stays unknown: the mower has no such field that we know of.
- Commands, only with `commands: true`: start, pause, dock on the `lawn_mower` entity, stop and find buttons, and JSON
  on `mower_local/command` (`start`, `pause`, `dock`, `stop`, `find`, `mow_zones` with zone ids from the map).
- Settings writes, only with `settings_write: true`: rain protection on/off and delay, frost protection, do not
  disturb on/off and window. Each write is checked against an allowlist of keys and value ranges.
- Every command and write is logged with the mower's answer. With both options off, nothing is subscribed on the Home
  Assistant side and the allowlist lets only reads through.
- No code path for map edit, delete or restore, consumable resets, firmware update or file transfers.

## 0.1.1

- Web UI moves to port 8098, so the add-on runs next to MOVA Local (which uses 8099).

## 0.1.0

First version. Read-only.

- MQTT broker for the mower on port 19973 (TLS, your own certificate chain), with negative DIDs.
- Answers the mower's time query.
- Reads status, error, battery, charging state and heartbeat every 60 s, and the `DEV`/`CFG` info blocks (key names
  only) once per connection.
- MQTT discovery: a `lawn_mower` entity without commands, sensors for battery, status, error code, charging state,
  task, remaining time and firmware, and an online sensor.
- One allowlist for everything sent to the mower. No commands, no property writes, no settings writes.
- Setup page: pre-flight checks, settings, certificate import, learned DID, DNS recipes.
- Optional built-in DNS for the mower's broker name.
- `tools/pack_addon.sh` builds `dist/mower_local.tar.gz` for a local install.
