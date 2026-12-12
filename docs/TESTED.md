# Tested

## Live, 10 Dec evening (movement, version 0.3.0)

The owner checked the garden and gave the go. `commands` was on for the test window only.

- Start (5:1) and pause (5:4) were accepted over the local broker and the mower acted on them.
- Off the station the battery reading fell from 99 % to 4 % in 77 seconds. The mower went home by itself at 10 %
  and shut down about a minute later (Wi-Fi gone). The app had been showing "Charging paused: battery temperature
  is too low" for days while the gauge read 100 %.
- Device codes seen live: 50 (task started) in the heartbeat at the start, then 24 (battery empty, switching off)
  announced on 2:2 just before the shutdown, which fired the Device code event with `event_type: error`. Code 43
  (too cold to charge) was not seen: the app's notices came through the vendor cloud before the add-on ran.
- Not settled that evening: the map frame's orientation against the trail, the 1:4 layout and the error path.

## Live, 12 Dec (version 0.6.0, Bluetooth reads only)

The companion integration ran inside Home Assistant and reached the docked mower through the bedroom ESPHome proxy
(about -80 dBm, MTU 185). Add-on in local mode with only `ble` on, then back to relay mode. `CFG` over Bluetooth:
status 0, the same 24 keys as the Wi-Fi read. `DEV`: status 0 (data kept in the add-on). `PIN`: status 0, no
lockout. `MISTA`: -1. Replies took 2 to 10 s. The proxy refused notification registrations (ESPHome error -2, out
of memory, or -3), so the add-on read the characteristic after each write. The link let the mower go after 60 s
idle; the mower stayed online over Wi-Fi throughout. No task, write or joystick frame was sent.

## Live, 10 Dec night (version 0.3.1, reads only)

The mower was switched off. The add-on updated and started; the four alert entities were created. Offline away from
the station read `off`: the add-on had restarted, so it had no last status from before the mower went away. The
alerts themselves have only run against the fake mower.

## Live, 10 Dec (version 0.3.0)

Same mower and setup, docked and charged. `commands`, `settings_write` and `map_edit` **off**; only reads sent.

- `/api/state`: 2:2 recorded as absent from the poll reply; no device code active; Error sensor `none`, Error code
  `0`.
- `CMS`: blades 69 %, station brush 94 %, maintenance 48 %; maintenance due `off`.
- `MIHIS`: totals read (area, time in hours, 9 tasks).
- `RPET` 0 (no rain hold), `PREI` map-wide, `RGBPSTA` one stop point.
- `CFG` switches: lift alarm off, child lock off, path avoidance off, navigation direct, back to station on, low
  speed off, lights off, volume 80, four voice prompts on, language English, charging window off, continue from the
  stop point on.
- `PRE` in full: direction criss-cross 90, edge mowing on, LiDAR obstacle avoidance on, turning efficient.
- A copy of the map document was written to the add-on's storage.
- `OBS` got no answer (timeout, logged, the rest of the reads went on).
- Offline check: the live `CFG` and `PRE` records fed through every `set_*` builder pass the guard slot by slot
  (fake broker; nothing sent).
- Not seen: the trail, zone status, work log entries and weekly statistics (the mower did not mow), any device code
  event.

## Live, 10 Dec (version 0.2.0)

One Dreame A1 Pro (`dreame.mower.g2540d`, firmware 4.3.6), docked and fully charged the whole time, with Home
Assistant OS and the Mosquitto add-on. `commands` and `settings_write` were **off**. Only `get_properties` and 2:50
`g` reads were sent: no action, no write, no task.

Checked:

- The add-on installs, starts and rebuilds on Home Assistant; the ingress page answers.
- The mower connects over TLS, gets its time answer and stays online.
- The poll: battery 100, status `charged`, charging state 2, `lawn_mower` `docked`, online `on`.
- `DEV` gives the firmware; the sensor shows it.
- The heartbeat decodes with the mower layout and agrees with 3:1: task `idle`, docking `in_station`, Wi-Fi -85 dBm.
- The map: `MAPL`, `MAPI`, 15 `MAPD` chunks, md5 equal to `MAPI`'s hash, parsed and served on `/api/garden`
  (one zone, one path, one no-go line, the dock).
- `MPOS` answers zeros while docked; the position sensor shows the dock with `source: dock`.
- `CFG`: rain protection on (8 h, sensitivity 1), frost protection on, do not disturb off (20:00-08:00).
- `PRE`: cutting height 4.5 cm, mode standard.
- Schedules: `SCHDIV3` and `SCHDDV3` read; two plans, both off and empty.
- `tools/garden_card.py` on the live map: its YAML parses back equal to the JSON.
- With both options off, Home Assistant shows no command entity and the `lawn_mower` has no supported commands.

## Unit tests only (fake mower)

- 0.5.1: DNS-over-HTTPS against a local fake resolver (checked and unchecked certificates), refusal of an unpinned
  mower, online only after CONNACK 0, no CONNECT sent for a mower gone while dialling, backoff, masking, clearing.
  The DNS-over-HTTPS code also resolved the real Dreame EU broker name from a Mac (Cloudflare and Google agreed).
- 0.5.0 relay mode, against a fake vendor broker: bytes pass unchanged both ways, the CONNECT and its password are
  never logged or recorded, an untrusted or wrongly pinned certificate closes the session before the CONNECT is
  sent, an upstream address of this host is refused, the public resolver query, masking and file caps. Relay mode
  has not run against the real vendor broker or the mower.

- 0.4.0: battery levels, text and voice language, the Mow despite rain button, the schedule start-time edit and
  the checked lift alarm write. No write from 0.4.0 has been sent to the A1 Pro. The tests check the read before
  each write, the slots kept, the read-back and the `write_mismatch` alert, the 50-byte schedule chunks, the backup
  copy, and each refusal (values out of range, no rain hold, empty plan, zone task, task under way, option off).

- Every command, settings write and map edit. None was ever sent to a real mower, so their answers and effects
  are unknown. Map edits are checked to run inside enter/leave edit mode, to leave it after an error, and to be
  refused while a task runs.
- Device code events, the work log from the 4:1 event, the trail pages and the obstacle list.
- The 1:4 pose and progress push, the current zone, mowed area and progress while mowing. The mower only pushes 1:4
  while it drives.
- Schedule task frames (the real plans were empty).
- The allowlist: a test drives every read, command and write path against a fake mower and checks the exact set of
  messages sent, with all options off (reads only), each option alone, all on, and while a task runs (MITRC).
- Reading the map again when its hash changes, and skipping it when the hash is the same.

## Not tested

- The broker DNS name, MOVA mowers, any other model or firmware.
- The y direction of the map against the real garden.
- A mower that is mowing, returning, paused or in error.
