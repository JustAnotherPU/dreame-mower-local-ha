# Changelog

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
