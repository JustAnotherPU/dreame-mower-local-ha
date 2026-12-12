# Feature matrix: Dreame A1 Pro (dreame.mower.g2540d, firmware 4.3.6)

One row per function of the mower, from four sources: this repository's README and PROTOCOL.md, an inventory of the
vendor app's functions, the cloud integration (antondaubert/dreame-mower 2.0.8 as installed on Home Assistant, read for
this table), and the live
sessions of 10 and 11 Dec. For each row: what the add-on offers, how strong the evidence is, what could go wrong if
the format were wrong, and how to undo it from a distance. State of 12 Dec, version 0.6.0.

## Evidence classes

| Class | Meaning |
|---|---|
| 1 | Sent by the add-on to this mower, the change seen and restored. For a read: read live from this mower, and the value checked against the vendor app or the mower's visible state. |
| 2 | The vendor app's frame was recorded over relay mode, it equals the add-on's frame, and a unit test pins that frame (test named in the row). |
| 2b | Recorded and equal, no test yet. None left: the three rows that were 2b are pinned in `tests/test_relay_formats.py`. |
| 3 | Matches the cloud integration's source only (file and line given; read on 11 Dec). For a read: the decoding matches that source, and live reads gave no value that could be checked, or only a trivial one. |
| 4 | Runs against the fake mower in the unit tests only, and the format is not in the cloud integration's source (another project may have it). |
| 5 | Out of scope, with the reason. "Gap" marks a function the add-on could carry but does not. "Reachable" marks a class 5 function the add-on still offers once its option is on. |

A mower answer of status 0 alone is never class 1. "(notes)" marks a fact from the owner's notes of the 11 Dec
session, not checked again for this table. The read rules in classes 1 and 3, and the use of class 5 for gaps, are
this table's own reading of the classes. Cloud source paths are relative to the integration's folder
(`custom_components/dreame_mower/`). Option names: `commands`, `settings_write`, `schedule_edit`, `map_edit`, the
four families `security`, `map_manage`, `camera` and `maintenance`, and for the Bluetooth link `ble`, `wifi_setup` and
`remote_control`, all off by default. A family task needs its family's option; a family write needs `settings_write`
as well (`tables.WRITE_FAMILY`). Everything added in 0.6.0 (the families, the Bluetooth link, the JSON `task` and
`read` actions, the new reads and writes) has run against the fake mower only; nothing of it was sent to this mower.

## State and device (reads)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Connection, time answer | broker on 19973, `local.time` reply, Online binary sensor | 1 | live 10 Dec (docs/TESTED.md) | mower offline | n/a (read only); rollback via DNS |
| Battery percent (3:1) | Battery sensor | 1 | live; 99 to 4 % seen 10 Dec (docs/TESTED.md) | wrong value shown | n/a (read only) |
| Status and activity (2:1) | Status sensor, `lawn_mower` activity | 1 | live: `charged` while docked (docs/TESTED.md) | wrong state shown | n/a (read only) |
| Charging state (3:2) | Charging state sensor (raw) | 3 | `dreame/const.py:87`; only value 2 seen live, its meaning not known | wrong value shown | n/a (read only) |
| Firmware version (`DEV`) | Firmware sensor | 1 | live, 4.3.6 | wrong version shown | n/a (read only) |
| Task, location, docking (heartbeat 1:1) | Task sensor, attributes | 3 | `dreame/property/property_misc.py:64-73`; only `idle` (the value whenever no task runs) and `in_station` seen live | wrong task shown | n/a (read only) |
| PIN lock (heartbeat byte 14 bit 5) | PIN locked binary sensor | 4 | bit from the vendor plugin's heartbeat parser; `tests/test_heartbeat.py::test_pin_and_camera_bits_of_byte_14`; the byte read live was 0 | wrong lock state shown | n/a (read only) |
| Camera open (heartbeat byte 14 bit 7) | Camera on binary sensor, offered only with the `camera` option (`REC` is in every `CFG`, the A1 Pro's too) | 4 | same parser and test as the row above; no camera on the A1 Pro | wrong state shown | n/a (read only) |
| Wi-Fi signal (heartbeat byte 17) | Wi-Fi signal sensor (dBm), new | 3 | `dreame/property/property_misc.py:97-100`; the byte read live gives -85 dBm, not compared with the app; the new sensor has not run on Home Assistant. The `NET` read is the next row | wrong dBm shown | n/a (read only) |
| Wi-Fi networks (`NET`) | Wi-Fi network sensor (the current SSID), attribute `networks` with each listed network's SSID and signal strength; read at each connection and every 30 min | 3 | format from the vendor app, which reads it over the cloud link; not yet seen on this mower. The add-on keeps the SSID and signal strength and drops the other fields (`tests/test_map3d_wifi.py`) | sensor unknown | n/a (read only) |
| Cellular signal (heartbeat byte 18) | Cellular signal sensor in bars (0 to 4, as the app draws them), offered on models with built-in 4G (g2568, g2541, q2501) or once byte 18 reports a module | 4 | vendor plugin: byte 18 signed, 127 no module, 126 not usable, bars at -60, -53, -45; `tests/test_capabilities.py`; the A1 Pro reads 127 (no module) | wrong bars shown | n/a (read only) |
| SIM number (`REMOTE`) | JSON `read`; the reply carries no data | 4 | 4G models only (vendor plugin); `tests/test_guard.py::test_reads_without_data`; `tests/test_json_any.py::test_a_read_answers_on_the_event_and_private_reads_drop_their_data` | none (the data is dropped) | n/a (read only) |
| Task status, other info (`MISTA`, `CFGI`, `IOT`) | JSON `read`, answer on the Device code event (`MISTA` whole, the others by shape only) | 4 | shapes from the vendor plugin; `tests/test_guard.py::test_reads_without_data`; not read on this mower | none (passed on raw) | n/a (read only) |
| Remaining time | Remaining time sensor, always unknown | 5 | no model reports one: the vendor plugin shows progress (percent, areas) from the task payload and `MISTA`, no time field (checked 12 Dec) | none | n/a |
| Device codes (heartbeat bitmask, 2:2) | Error, Error code sensors, Device code event | 1 | codes 50 and 24 seen live 10 Dec, event fired (docs/TESTED.md) | wrong or missed alert | n/a (read only) |
| Alerts: too cold to charge, battery low, dropping fast, offline away | four binary sensors and events | 4 | add-on logic on the codes and readings above | missed or false alert | n/a (read only) |
| Rain hold and its end time (`RPET`, codes 56-58) | Rain hold binary sensor, `hold_until` | 3 | `dreame/device.py:3583-3588`; only 0 (no hold) read live | rain hold not shown | n/a (read only) |
| Bluetooth connected (1:53), power-off notice (2:57) | Phone on Bluetooth sensor, `powered_off` alert | 3 | `dreame/const.py:64,77`, `dreame/device.py:2417-2422,2524-2529`; `tests/test_features.py::test_bluetooth_and_power_off_pushes`; not seen live yet | wrong sensor or a missed alert | n/a (read only) |
| Time zone and clock (`CFG` `TIME`, write `TIME`) | Time zone sensor; Sync clock and time zone button and JSON `set_time_zone` (`settings_write`), `{"tz", "time"}` with `time` taken from the add-on's clock, never the caller's | 2 | vendor app frame recorded 12 Dec (automatic sync off, the same zone picked, the mower answered with its own clock); pinned in `test_time_sync_is_the_apps_time_write_with_this_hosts_clock` (`tests/test_relay_formats.py`); the zone is kept out of the web state and the logs | mower clock or zone wrong: schedules and do not disturb shift | yes: sync again |

## Map and position (reads)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Garden map (`MAPL`, `MAPI`, `MAPD`) | `/api/garden`, copy in storage | 1 | live; md5 equals `MAPI`'s hash | map missing or wrong | n/a (read only) |
| Map read again when its hash changes | robot poll | 4 | fake mower only | stale map shown | n/a (read only) |
| Dock position (`DOCK`) | `/api/garden` dock, Position sensor while docked | 3 | `dreame/device.py:1119`; read live, not compared with the app | dock drawn in the wrong place | n/a (read only) |
| Position while mowing (1:4 pose, `MPOS`) | Position sensor, `/api/garden` position | 3 | `dreame/property/pose_coverage.py:87-110`, `dreame/device.py:1088-1092`; `MPOS` answers zeros docked | wrong position | n/a (read only) |
| Task progress, mowed area, current zone (1:4 task part) | three sensors | 3 | `dreame/property/pose_coverage.py:161-175` | wrong progress | n/a (read only) |
| Trail (`MITRC`, 1:4) | `/api/garden` trail, Position attributes | 3 | `dreame/const.py:534`, `dreame/property/pose_coverage.py:81` | wrong trail drawn | n/a (read only) |
| Zone status (2:56) | Task progress attribute `zones` | 3 | `dreame/const.py:76`, `:113` | wrong zone state | n/a (read only) |
| Stop points (`RGBPSTA`) | Task progress attribute `stop_points` | 3 | `dreame/device.py:1043-1056`; one point read live, not compared | wrong resume point shown | n/a (read only) |
| Obstacles on the map (`OBS`) | `/api/garden` obstacles (stays empty) | 5 | this mower does not answer `OBS`; the vendor app gets no answer either (notes) | none | n/a |
| 3D map (LiDAR point cloud: `OBJ`, task 10, 2:54) | Make 3D map button and JSON `make_3d_map` (`commands`); 3D map progress sensor (%) with attributes `state`, `on_mower`, `file_received`, `file`; the file arrives through the upload path (row below) and is listed by `GET /api/uploads` | 3 | sent by the add-on in the vendor app's format, not yet seen on this mower; frames pinned in `tests/test_map3d_wifi.py`. Whether the mower drives for it is not known | the mower ignores the task, or does something else with it | yes: stop or dock |
| Camera-recognised obstacles (`AIOBS` read), ignoring one (`AIOBS` write), turning one into a no-go area (task 17) | JSON `read`; JSON `write` (`settings_write` and `camera`); JSON `task` (`camera`) | 4 | formats from the vendor plugin; the cloud integration has the ignore service (`dreame/const.py:581`, `services.yaml:960`), not compared; `tests/test_guard.py::test_family_writes_need_settings_write_and_their_family`, `::test_a_family_opcode_opens_only_with_its_own_option`; no camera on the A1 Pro | an obstacle ignored or a no-go area added in the wrong place | partly: delete the no-go area; the ignore has no known undo |
| Paths (`PATHI`, `PATHD` read; `PATHD` write: avoid obstacles on one path) | JSON `read`; JSON `write` (`settings_write`) | 4 | formats from the vendor plugin; the write is on the allowlist but no test sends it yet | avoidance wrong on a path | yes: write it back |
| Garden location (`LOCN` read and write) | JSON `read`, the reply carries no data; JSON `write` (`settings_write` and `map_manage`) | 4 | two-camera models only (vendor plugin); `tests/test_formats_040.py::test_pin_arm_lock_and_location_stay_closed_without_their_family` | wrong location stored | yes: write it again |
| Mower-side map backup (`MAPBI`, `MAPBD`) | JSON `read` | 4 | the vendor plugin lists them, the app never reads them; no test reads them yet | none (passed on raw) | n/a (read only) |
| Current map (`MAPL` write) | JSON `write` (`settings_write`) | 4 | vendor plugin; the app switches with task 200 instead; only one map on this mower; no test sends it yet | wrong map active | yes: switch back |

## Statistics, consumables, logs (reads)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Consumables: blades, station brush, maintenance (`CMS`) | three life sensors, used hours | 1 | same percentages and hours as the vendor app (notes) | wrong life shown | n/a (read only) |
| Maintenance due | binary sensor | 4 | add-on logic: a life at 0 or codes 28-30 | missed reminder | n/a (read only) |
| Totals (`MIHIS`) | area, time, task count sensors | 3 | `dreame/device.py:929`; read live, not compared with the app | wrong totals | n/a (read only) |
| Weekly statistics (2:64) | Weekly statistics sensor, raw | 3 | `dreame/const.py:81` names the pair only; never seen | none (passed on raw) | n/a (read only) |
| Files the mower uploads (`_sync.gen_presigned_url`) | answered with an address on the add-on's port; `GET /api/uploads` lists and returns them | 1 | 11 Dec 16:11: the mower asked, got the add-on's address and uploaded its Wi-Fi coverage map (689 bytes) right after connecting | the mower keeps the file | n/a (read only) |
| Wi-Fi coverage map | the file in `GET /api/uploads` (`width`, `height`, `resolution`, `startX`, `startY`, `data` in dBm) | 1 | 11 Dec, uploaded by the mower and read back; Wi-Fi signal sensor attribute `coverage_map` and `wifi_map` in `/api/garden` (`tests/test_uploads.py::test_the_wifi_coverage_map_is_read_from_an_upload`) | none | n/a (read only) |
| Work log from the task-finished event (4:1) | Last task sensor, history attribute | 3 | `dreame/property/mission_completion.py:122-159` | wrong log entry | n/a (read only) |
| Work log details (per-task map, trail) | `runs/<unix s>.json`, `GET /api/runs`: the trail and battery curve the add-on saw, and the task's own detail file when the mower uploads it (4:1 piid 9 names it) | 4 | trail and battery: `tests/test_features.py::test_each_finished_run_keeps_its_trail_and_battery_curve`; detail file: the upload answer is class 1 (row below), a task-finished upload not yet seen | a run without its detail | n/a (read only) |
| Battery log per task | battery samples in each run (`GET /api/runs?at=`) | 4 | same test as the row above | none | n/a (read only) |

## Commands (`commands`, or the family the row names)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Start (5:1) | `lawn_mower` start, JSON `start` | 1 | short run 10 Dec (docs/TESTED.md) | mower starts unexpectedly | yes: pause or dock |
| Pause (5:4) | `lawn_mower` pause, JSON `pause` | 1 | same run | mower keeps mowing | yes: dock, or Stop on the mower |
| Dock (5:3) | `lawn_mower` dock, JSON `dock` | 3 | `dreame/const.py:162`; status 0 while docked, no movement (notes) | mower keeps mowing | yes: pause |
| Stop (5:2) | Stop button, JSON `stop` | 5 | never-list: locks the mower until the PIN is typed on it. Reachable | mower locked, needs someone at the mower | no |
| Resume (task 5) | Resume button | 3 | `dreame/const.py:167` | mower starts unexpectedly | yes: pause or dock |
| Find (task 9, p 1) | Find button | 2 | app frame recorded (notes); pinned in `test_all_options_on_the_code_sends_exactly_the_allowlist` (`tests/test_guard.py`); status 0 while docked, beep not heard (notes) | no sound | n/a (no lasting effect) |
| Stop returning (task 13, p 2) | Stop returning button | 3 | `dreame/const.py:169`; status 0 while docked (notes) | mower keeps driving home | yes: dock |
| Relocate after moving the station (task 19, p 0) | Relocate after moving the station button, JSON `relocate` (`commands`) | 4 | the vendor plugin's command table (Wi-Fi or Bluetooth) and the A1 Pro app's Update station location page; not sent to this mower, since the mower leaves the dock | mower leaves the dock and drives | yes: dock |
| Return to the station as the app's button does (task 6, p 1), stop returning (task 7, p 1) | JSON `task` (`commands`) | 4 | vendor plugin table; the add-on's own dock is 5:3 and its Stop returning is task 13 | mower keeps mowing, or keeps driving home | yes: pause or dock |
| Clear error (task 11 `fault`) | Clear error button, JSON `clear_error` | 3 | `dreame/device.py:684`; status 0 while docked (notes) | code stays set | n/a |
| Mow despite rain (task 11 `fault` 56, then 5:1) | Mow despite rain button | 3 | `dreame/device.py:684`, `services.yaml:623` | mower starts in rain, or does not start | yes: pause or dock |
| All-area start with a stop-point flag (task 100) | JSON `task` `{"o": 100, "d": {"need_bp": true}}` (`commands`); the Start button still uses 5:1 | 4 | vendor plugin; the cloud integration's frame (`dreame/device.py:5365`) not compared | mower starts unexpectedly | yes: pause or dock |
| Zone mowing (task 102) | JSON `mow_zones` | 3 | `dreame/device.py:5409` | wrong zones mowed, or none | yes: pause or dock |
| Edge mowing (task 101) | JSON `mow_edges` | 3 | `dreame/device.py:5629` | wrong edges mowed | yes: pause or dock |
| Spot mowing (task 103) | JSON `mow_spots` | 3 | `dreame/device.py:5463` | wrong spot mowed | yes: pause or dock |
| Go to a maintenance point (task 109) | JSON `go_to_point` | 3 | `dreame/device.py:5452` | mower drives somewhere else | yes: pause or dock |
| Switch map (task 200) | JSON `switch_map` | 5 | only one map on this mower. Reachable | wrong map active | yes: switch back |
| Stop and pause as tasks (task 3, task 4, p 2) | JSON `task` (`commands`); the Stop and Pause buttons still use 5:2 and 5:4 | 4 | the vendor plugin names 3 stop and 4 pause; the app sent task 3 p 2 over relay, followed by code 48 "task finished" (notes); no test pins that frame | the mower stops; whether task 3 locks it as 5:2 does is not known | not known |
| Any allowlisted task by opcode | JSON `task` `{"o", "d"}`, the answer on the Device code event (`event_type` `reply`) by its shape only (key names and types); each opcode still needs its own option | 4 | `tests/test_json_any.py::test_a_task_goes_out_as_listed_and_its_answer_is_an_event`, `::test_dedicated_flows_and_unknown_keys_are_refused` (map edits, the 3D map and voice packs keep their own actions) | as the opcode's own row | as the opcode's own row |
| Any allowlisted read by key | JSON `read` `{"key", "d"}`, the answer on the Device code event: the answer comes whole only for `PIN`, `MISTA`, `CHECKI` and `SCHDTV3` (answers over 2000 characters are only announced); `DEV`, `NET`, `LOCN` and `REMOTE` answers carry no data; every other read, and every task answer, carries only its shape (key names and types) | 4 | `tests/test_json_any.py::test_a_read_answers_on_the_event_and_private_reads_drop_their_data` | none | n/a (read only) |
| Self-check (`CHECK` write: half, auto, LiDAR, camera calibration, leave; `CHECKI` read), debug mode (`DBG`) | JSON `write` (`settings_write` and `maintenance`); JSON `read` | 4 | formats from the vendor plugin; `tests/test_guard.py::test_family_writes_need_settings_write_and_their_family` | the mower stays in a test mode | yes: `CHECK` mode -1 leaves, `DBG` false |
| Cutter calibration (task 503) | JSON `task` (`maintenance`) | 4 | vendor plugin; the app never sends it; `tests/test_guard.py::test_a_family_opcode_opens_only_with_its_own_option` | blade height or bias wrong | not known |
| Plan, obstacle and info tasks (104, 105, 106, 300, 301) | JSON `task` (`maintenance`) | 4 | in the vendor plugin's table, never sent by the app, meanings not known; same test as the row above | not known | not known |
| Reset (task 0) | none, refused by the guard whatever the options | 5 | in the vendor plugin's table, never sent by the app; what it resets is not known, and it could clear settings or the map | n/a | n/a |
| Patrol to points or along edges (tasks 107, 108, 223), its time estimate (111, 112), patrol items (`CRUISEI` read, `CRUISED` read and write) | JSON `task` (`camera`); JSON `read`; JSON `write` (`settings_write` and `camera`) | 4 | vendor plugin; same tests as the two rows above; no camera on the A1 Pro | mower drives somewhere else | yes: pause or dock |
| Video on or off (task 400), take a photo (task 401) | JSON `task` (`camera`) | 4 | vendor plugin; only the switch is ported: the stream goes through the vendor's P2P cloud service, so the video itself cannot be local; where a photo goes is not known; no camera on the A1 Pro | camera left on | yes: task 400 off |
| Person detection (`REC`) | JSON `write` (`settings_write` and `camera`); Camera on binary sensor | 4 | vendor plugin; `REC` is in the A1 Pro's `CFG` but it has no camera; `tests/test_guard.py::test_family_writes_need_settings_write_and_their_family` | alerts wrong | yes: write it back |

## Settings (`settings_write`)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Rain protection on/off (`WRP`) | switch | 1 | 11 Dec sweep (notes) | rain protection off | yes: switch back |
| Rain delay (`WRP` hours) | number | 1 | 11 Dec sweep (notes) | wrong delay | yes: set it back |
| Frost protection (`FDP`) | switch | 1 | 11 Dec sweep (notes) | frost protection off | yes |
| Do not disturb on/off (`DND`) | switch | 1 | 11 Dec sweep (notes) | mower starts at night | yes |
| Do not disturb window | text `HH:MM-HH:MM` | 3 | `coordinator.py:857`; same frame as the on/off write, times not changed live | wrong window, mower starts at night | yes: set it back |
| Low speed at night on/off (`LOW`) | switch | 1 | 11 Dec (notes) | speed setting wrong | yes |
| Low speed window | text | 3 | `coordinator.py:857`; times not changed live | wrong window | yes |
| Lights on/off (`LIT`) | switch; window and scenes written back as read | 1 | 11 Dec sweep (notes) | lights wrong | yes |
| Volume (`VOL`) | number | 1 | 11 Dec sweep (notes) | volume wrong | yes |
| Voice prompts, four switches (`VOICE`) | four switches | 1 | 11 Dec (notes); app frame recorded too | prompts wrong | yes |
| Message types to the app (`MSG_ALERT`): anomaly, error, task, consumables | four switches | 2 | vendor app frames recorded 12 Dec (Task messages off then on: `[1, 1, 0, 1]`, then `[1, 1, 1, 1]`); pinned in `test_message_switches_are_the_apps_msg_alert_write`. What the mower does with it without the vendor's push service is not known | messages filtered wrongly | yes |
| Daylight saving (`DLS`) | Set daylight saving time switch, offered only when the mower's `CFG` holds `DLS` | 4 | in `CFG` (`DLS` 0) and the vendor plugin's table (`s DLS {value}`); its meaning is not known, the app never writes it and no A1 Pro screen shows it; `tests/test_discovery.py::test_an_entity_that_needs_a_cfg_key_waits_for_the_mower_to_report_it` | not known | yes: switch back |
| Weather adaptation (`WRF`) | Set weather adaptation switch, offered only when the mower's `CFG` holds `WRF` | 4 | in `CFG` (`WRF` 1) and the vendor plugin's table; no A1 Pro screen; same test as the row above | mower ignores or follows the forecast wrongly | yes: switch back |
| Rain sensitivity (`WRP` slot 2) | Set rain sensitivity select (low, medium, high), offered on q2501 > 261, g2541 > 407, g2422 > 568, p2255 > 1770 (firmware build) | 4 | vendor plugin model gate; `tests/test_capabilities.py`; the A1 Pro (g2540) has no such control | rain hold wrong | yes: write it back |
| Text language (`LANG` text) | select | 1 | 11 Dec (notes) | app text in another language | yes |
| Voice language (`LANG` voice) | select | 1 | 11 Dec: French fetched by the mower from the vendor host (0 to 100 % in 4 s), then from the add-on's own copy over LAN HTTP with China blocked (1 s), `LANG` read back French each time. Flow as the vendor app: task 16 `{url, type: 0}`, wait for 2:53 = 100, then `LANG`. English and Chinese are built in. A fetch stuck at 0 % fails after 30 s and leaves the language as it was | mower stays silent | yes: set it back |
| Child lock (`CLS`) | switch | 1 | A1 Pro 11 Dec: turned on and off, each read back from `CFG`, left as it was | panel locked or unlocked | yes |
| Obstacle avoidance on paths (`PATH`) | switch | 1 | 11 Dec sweep (notes) | avoidance off on paths | yes |
| Navigation path (`PROT`) | select | 1 | 11 Dec sweep (notes) | other route | yes |
| Back to the station when idle (`STUN`) | switch | 1 | 11 Dec sweep (notes) | mower stays out when idle | yes |
| AI obstacle photos (`AOP`) | binary sensor and switch, new | 1 | A1 Pro 11 Dec: on and off, each read back; no camera on the A1 Pro, so no effect expected | none known | yes |
| Lift alarm (`ATA` slot 0) | switch; whole record read first, read back | 1 | A1 Pro 11 Dec: turned on and off, each read back from `CFG`, left as it was; app frames `[1,0,0]` and `[0,0,0]` recorded | the wrong anti-theft switch moves (upstream issue #198); read-back raises `write_mismatch` | yes: write again |
| Off-map alarm (`ATA` slot 1) | Set off-map alarm switch, only with a 4G module; the other ATA slots are kept as read | 4 | vendor plugin; `tests/test_formats_040.py`, `tests/test_capabilities.py`; the A1 Pro has no module and is refused | alarm wrong | yes: write it back |
| Real-time location (`ATA` slot 2) | Set real-time location switch, only with a 4G module; the position itself (`LOCN`) stays private | 4 | vendor plugin; same tests | location reported or not | yes: write it back |
| PIN (`PIN` write: `auth`, `update`, `forget`; `PIN` read) | JSON `write` (`settings_write` and `security`); JSON `read` gives the lockout seconds left; PIN locked binary sensor | 4 | vendor plugin: 4 digits sent as a number (the guard takes 1 to 9999), results 0 OK, 1 no match, 4 retry limit reached (with a lockout time), 5 not in reset mode; `forget` needs the knob held on the mower; `tests/test_guard.py::test_family_writes_need_settings_write_and_their_family` | owner locked out of the mower | partly: update again with the old PIN; otherwise at the mower |
| Lock the robot (task 12, p 2) | JSON `task` (`security`) | 4 | vendor plugin; the app never sends it; `tests/test_formats_040.py::test_pin_arm_lock_and_location_stay_closed_without_their_family` | mower locked until the PIN is typed on it | no |
| Robotic arm (`ARM`) | JSON `write` (`settings_write` and `maintenance`): start, stop | 4 | the vendor plugin uses it for the arm of one MOVA model (g2421) only, not for an alarm; the A1 Pro has no arm; `tests/test_guard.py::test_family_writes_need_settings_write_and_their_family` | none known on the A1 Pro | yes: write 0 |
| Continue from the stop point (`BP`) | switch | 1 | 11 Dec sweep (notes); app frame recorded too | stop points cleared when it goes off | no for the cleared points; yes for the switch |
| Charging window on/off (`BAT` charging) | switch | 1 | 11 Dec (notes) | window wrong | yes |
| Charging window times (`BAT` charging) | text | 2 | app frame recorded (notes); pinned `tests/test_relay_formats.py` | wrong charging hours | yes: set them back |
| Return to charge at, resume at (`BAT` power) | two numbers | 1 | 11 Dec, read back with no mismatch (notes) | mower returns too late or too early | yes |
| Resume after charging (`BAT` power slot 2) | switch, still offered | 5 | does not work on the A1 Pro (status 0, old value kept, `write_mismatch`, notes); no model's app has a control for it (vendor plugin, 12 Dec) | none (the mower ignores it) | n/a |
| Weather forecast to the mower (`WINFO`) | JSON `write` (`settings_write`) | 4 | vendor plugin; the app never sends it; on the allowlist, no test sends it yet | wrong forecast kept by the mower | yes: write again |
| Consumable reset (`CMS` write) | three Reset buttons, JSON `reset_consumable` | 5 | never-list. Reachable | counter lost | no |

## Mowing preferences (`settings_write`)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Cutting height (`PRE` slot 4) | number, sensor | 1 | 11 Dec sweep (notes); app frame recorded too | wrong height | yes |
| Mowing mode (slot 3) | select | 1 | 11 Dec sweep (notes) | wrong mode | yes |
| Direction mode and angle (slots 5, 6) | select, number | 1 | 11 Dec sweep (notes) | wrong pattern | yes |
| Edge mowing after a task (slot 7) | switch | 1 | 11 Dec sweep (notes) | edges skipped or added | yes |
| LiDAR obstacle avoidance, lowest obstacle, obstacle distance, edge avoidance (slots 12, 13, 14, 9) | switches, selects | 1 | 11 Dec sweep (notes) | avoidance off or weaker | yes |
| Safe edge mowing (slot 16) | switch | 1 | 11 Dec sweep (notes) | edge buffer wrong | yes |
| Turning method (slot 19) | select | 1 | 11 Dec sweep (notes) | other turns | yes |
| Map-wide or per-zone settings (`PREP`), per-zone records | JSON `write PREP`, `set_preference` with a zone | 1 | 11 Dec (notes) | settings mode switched | yes |
| Edge laps (slot 11) | read only (per-zone attribute) | 5 | no model's app has an edge-laps control; turning EdgeMaster on sets it from 1 to 2 (vendor plugin, 12 Dec) | n/a | n/a |
| EdgeMaster (slot 10), AI obstacle types (slot 15), obstacle sensitivity (17), trimmer (18), rush mode (slot 3 = 3), heights to 10 cm | Set EdgeMaster switch, Set obstacle sensitivity and Set trimmer attachment selects, JSON `set_preference` for `ai_obstacles` (bits humans, animals, objects), `rush` and heights; each only on the models that have it (camera models but two-eye; camera models; g2541, g2566, q2501; q2501; four-wheel drive q2501, g2541) | 4 | vendor plugin model gates; `tests/test_capabilities.py`; refused on the A1 Pro | mowing changes | yes: write it back |

## Schedules

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Read plans and tasks (`SCHDIV3`, `SCHDDV3`) | Schedules on sensor, `plans` attribute | 1 | a task made in the vendor app read back as Tuesday, all area, 08:00 (README, 11 Dec) | wrong plan shown | n/a (read only) |
| Schedule read `SCHDTV3` | JSON `read` `{"key": "SCHDTV3", "d": {"t": 1}}` | 4 | the vendor app reads `{"t": 1}` and the A1 Pro answers 0 (relay 12 Dec); the vendor plugin says a scheduled task left unfinished today; the add-on has not read it | none | n/a (read only) |
| Plan on/off (`SCHDSV3`) | Set schedule 1 and 2 switches | 1 | 11 Dec (notes) | a plan turns on and the mower starts by itself later | yes: switch off |
| Move a task's start time (`SCHDIV3` + `SCHDDV3` + `SCHDSV3`) | JSON `set_schedule_start` (`schedule_edit`) | 1 | 08:00 to 10:30, seen in the vendor app (notes); app frames recorded too | plan document damaged | partly: a copy is kept in the add-on's storage, not restored by itself |
| Create tasks, change days, start, zones or edges; delete tasks | JSON `set_schedule_tasks` (`schedule_edit`): replaces one plan's task list | 1 | 11 Dec: plan 2 (off) got Monday 08:00 zone 1 and Saturday 07:30 all area, read back exactly, then emptied and read back empty. Encoder checked byte for byte against the vendor app's `encodeScheduleTask` | plan document damaged | partly: a copy is kept in the add-on's storage, not restored by itself |

## Map edits (`map_edit`)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Rename map (task 210) | JSON `rename_map` | 2 | app frame recorded (notes); pinned `tests/test_relay_formats.py` | wrong name; map hash changes | yes: rename again (a never-named map then stores its default name) |
| Rename zone (task 219 between 204 and 201) | JSON `rename_zone` | 2 | app frames recorded (notes); pinned `tests/test_relay_formats.py` | wrong name | yes: rename again |
| No-go area, line, circle (task 215) | JSON `set_nogo` | 1 | A1 Pro 11 Dec: a rectangle added (TASK push id 102), seen on the map, deleted, map identical to before; the vendor plugin's builder (`dreame.mower.g2540d` bundle) matches, `radius` always sent | wrong no-go area, the mower skips or enters a zone | yes: delete the item |
| Spot area (task 214) | JSON `set_spot_area` | 1 | A1 Pro 11 Dec: added (id 1, 4 corners in `spots`), deleted, map identical to before; the vendor plugin's builder (`dreame.mower.g2540d` bundle) matches | wrong spot area | yes: delete the item |
| Maintenance point (task 224) | JSON `set_maintenance_point` | 1 | A1 Pro 11 Dec: set inside point mode (222 `clean_point`, wait for its push, 224, 201) at the requested spot (0 mm off), then deleted the same way. Inside edit mode (204) the mower answers but keeps nothing. Heading 0 to 2 half turns, as the plugin | point in the wrong place or facing the wrong way | yes: delete or set it again |
| Delete an item (task 218) | JSON `delete_item` | 1 | A1 Pro 11 Dec: a no-go area and a spot area deleted inside edit mode, a maintenance point inside point mode; each read back from the map | the wrong item deleted | partly: draw it again; a deleted zone cannot be put back |
| Split a zone (task 220) | JSON `split_zone` | 3 | `dreame/map_edit.py:154-156` | zone split along the wrong line | partly: merge the halves |
| Merge zones (task 221) | JSON `merge_zones` | 3 | `dreame/map_edit.py:159-163` | wrong zones merged | partly: split again, names and settings lost |
| Ignore-obstacle area (task 234) | JSON `set_ignore_area` | 5 | never-list. Reachable | the mower drives into obstacles there | yes: delete the item |

## Map management (`map_manage`)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Delete a map (task 207), clear a map (205) | JSON `task` `{"o": 207, "d": {"idx"}}` (`map_manage`) | 4 | vendor plugin and the cloud integration's list; `tests/test_guard.py::test_map_delete_backup_and_restore_open_only_with_map_manage` | map lost | only with task 209, if a backup was made first |
| Back up a map on the mower (208), restore it (209) | JSON `task` (`map_manage`); the backup reads as `MAPBI`, `MAPBD` | 4 | same test as the row above | map replaced by an older one | partly: restore again |
| Expand the map (206), learn the map (110, two-camera models) | JSON `task` (`map_manage`) | 4 | vendor plugin; the robot drives; the shape of 110's `region` was not seen; `tests/test_guard.py::test_a_family_opcode_opens_only_with_its_own_option` | mower drives off to map | yes: pause or dock |
| Building steps over Wi-Fi (216, 217, 225, 231, 233, 250-254, 256, 257) | JSON `task` (`map_manage`) | 4 | vendor plugin; same test as the row above; the A1 Pro maps with the phone over Bluetooth | a half-built map | not known |
| Mapping steps over Bluetooth (202, 203, 211-213, 226-230, 232, 255) | JSON `task` over the Bluetooth link (`ble` and `map_manage`) | 4 | vendor plugin; `tests/test_ble.py::test_bluetooth_only_tasks_need_their_option`; no byte sent over Bluetooth yet | a half-built map | not known |

## Cloud only

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Firmware update, auto-update (task 8) | none, refused by the guard whatever the options; relay mode drops firmware updates | 5 | never-list: the firmware comes from the vendor's servers, and an update could end local control | n/a | n/a |
| Phone push notifications | none; the Device code event and alerts stand in | 5 | the vendor's push service | n/a | n/a |
| Account, sharing, remote access | none | 5 | vendor cloud | n/a | n/a |
| Log reports to support (99:10, 99:20) | none | 5 | uploaded to the vendor cloud | n/a | n/a |
| Area unit (m² or ft²), the app's Bluetooth connection switch | none | 5 | app-side: changing either sent nothing to the mower over relay (12 Dec) | n/a | n/a |

## Bluetooth link (`ble`)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Link to the mower (framing, sequence numbers, keep-alive) | the add-on's loopback server on `ble_port` and the companion integration (docs/BLE.md); reads and tasks with `"via": "ble"` | 1 | frame format from the vendor plugin; `tests/test_ble.py`, `tests/test_ble_link.py`, `tests/test_ble_integration.py`; live 12 Dec through an ESPHome proxy at -80 dBm: `CFG` read over Bluetooth returned the same 24 keys as over Wi-Fi (PROTOCOL.md), `DEV` and `PIN` status 0; reads only, no task or write sent this way | nothing reaches the mower | n/a |
| Wi-Fi setup: add, switch or delete a network (task 14) | JSON `task` over the Bluetooth link (`ble` and `wifi_setup`); the reply carries no data, the password is never logged | 4 | vendor plugin; `tests/test_ble.py::test_bluetooth_only_tasks_need_their_option`; refused over MQTT whatever the options (`tests/test_map3d_wifi.py::test_wifi_change_and_remote_control_are_always_refused_over_mqtt`) | mower off the network | only over Bluetooth again, from within range |
| Remote control: start (task 2), blade settings (task 15), end (task 3), joystick frames | JSON `task` over the Bluetooth link and JSON `joystick` `{"v", "w", "cut"}` (`ble`, `remote_control` and `commands`); speeds capped at what the app sends; frames go only while the link is up, and the add-on sends the zero frame itself when no new frame follows within 300 ms. Tasks 3 and 15 also go over MQTT with `commands` alone | 4 | vendor plugin; `tests/test_ble.py::test_remote_control_and_the_joystick_need_remote_control_and_commands`, `tests/test_ble_link.py::test_joystick_needs_the_link_up_and_the_dead_man_stops_the_mower`; not usable through a far proxy | mower drives the wrong way | yes while the link holds: a zero frame (sent by itself after 300 ms without a new one) or task 3; otherwise the STOP button |

## Counts

| Class | Rows |
|---|---|
| 1 | 47 |
| 2 | 6 |
| 2b | 0 |
| 3 | 29 |
| 4 | 45 |
| 5 | 14 |
| All | 141 |
