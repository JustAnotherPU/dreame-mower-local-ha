# Feature matrix: Dreame A1 Pro (dreame.mower.g2540d, firmware 4.3.6)

One row per function of the mower, from four sources: this repository's README and PROTOCOL.md, an inventory of the
vendor app's functions, the cloud integration (antondaubert/dreame-mower 2.0.8 as installed on Home Assistant, read for
this table), and the live
sessions of 10 and 11 Dec. For each row: what the add-on offers, how strong the evidence is, what could go wrong if
the format were wrong, and how to undo it from a distance. State of 11 Dec, version 0.5.19.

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
(`custom_components/dreame_mower/`). Option names: `commands`, `settings_write`, `schedule_edit`, `map_edit`, all off
by default.

## State and device (reads)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Connection, time answer | broker on 19973, `local.time` reply, Online binary sensor | 1 | live 10 Dec (docs/TESTED.md) | mower offline | n/a (read only); rollback via DNS |
| Battery percent (3:1) | Battery sensor | 1 | live; 99 to 4 % seen 10 Dec (docs/TESTED.md) | wrong value shown | n/a (read only) |
| Status and activity (2:1) | Status sensor, `lawn_mower` activity | 1 | live: `charged` while docked (docs/TESTED.md) | wrong state shown | n/a (read only) |
| Charging state (3:2) | Charging state sensor (raw) | 3 | `dreame/const.py:87`; only value 2 seen live, its meaning not known | wrong value shown | n/a (read only) |
| Firmware version (`DEV`) | Firmware sensor | 1 | live, 4.3.6 | wrong version shown | n/a (read only) |
| Task, location, docking (heartbeat 1:1) | Task sensor, attributes | 3 | `dreame/property/property_misc.py:64-73`; only `idle` (the value whenever no task runs) and `in_station` seen live | wrong task shown | n/a (read only) |
| Wi-Fi signal (heartbeat byte 17) | Wi-Fi signal sensor (dBm), new | 3 | `dreame/property/property_misc.py:97-100`; the byte read live gives -85 dBm, not compared with the app; the new sensor has not run on Home Assistant. The `NET` read is not ported | wrong dBm shown | n/a (read only) |
| Cellular signal (heartbeat byte 18) | none | 5 | no 4G module: byte 18 reads 127 | none | n/a |
| Remaining time | Remaining time sensor, always unknown | 5 | no field for it found on this mower | none | n/a |
| Device codes (heartbeat bitmask, 2:2) | Error, Error code sensors, Device code event | 1 | codes 50 and 24 seen live 10 Dec, event fired (docs/TESTED.md) | wrong or missed alert | n/a (read only) |
| Alerts: too cold to charge, battery low, dropping fast, offline away | four binary sensors and events | 4 | add-on logic on the codes and readings above | missed or false alert | n/a (read only) |
| Rain hold and its end time (`RPET`, codes 56-58) | Rain hold binary sensor, `hold_until` | 3 | `dreame/device.py:3583-3588`; only 0 (no hold) read live | rain hold not shown | n/a (read only) |
| Bluetooth connected (1:53), power-off notice (2:57) | Phone on Bluetooth sensor, `powered_off` alert | 3 | `dreame/const.py:64,77`, `dreame/device.py:2417-2422,2524-2529`; `tests/test_features.py::test_bluetooth_and_power_off_pushes`; not seen live yet | wrong sensor or a missed alert | n/a (read only) |
| Time zone (`CFG` `TIME`) | none; the mower's clock comes from the time answer | 5 | gap: read by the mower, not shown (`dreame/const.py:419`) | none | n/a |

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
| 3D map (LiDAR point cloud) | received if the mower uploads it (`GET /api/uploads`) | 5 | gap: the app asks the mower to make it (task 10 `{idx}`, a new command not offered); the upload path it would use works (row below) | none | n/a |
| Camera-recognised obstacles and ignoring one (`AIOBS`, the cloud's `ignore_obstacle` service) | none, refused by the guard | 5 | no camera on the A1 Pro (`dreame/const.py:581`, `services.yaml:960`) | n/a | n/a |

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

## Commands (`commands`)

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Start (5:1) | `lawn_mower` start, JSON `start` | 1 | short run 10 Dec (docs/TESTED.md) | mower starts unexpectedly | yes: pause or dock |
| Pause (5:4) | `lawn_mower` pause, JSON `pause` | 1 | same run | mower keeps mowing | yes: dock, or Stop on the mower |
| Dock (5:3) | `lawn_mower` dock, JSON `dock` | 3 | `dreame/const.py:162`; status 0 while docked, no movement (notes) | mower keeps mowing | yes: pause |
| Stop (5:2) | Stop button, JSON `stop` | 5 | never-list: locks the mower until the PIN is typed on it. Reachable | mower locked, needs someone at the mower | no |
| Resume (task 5) | Resume button | 3 | `dreame/const.py:167` | mower starts unexpectedly | yes: pause or dock |
| Find (task 9, p 1) | Find button | 2 | app frame recorded (notes); pinned in `test_all_options_on_the_code_sends_exactly_the_allowlist` (`tests/test_guard.py`); status 0 while docked, beep not heard (notes) | no sound | n/a (no lasting effect) |
| Stop returning (task 13, p 2) | Stop returning button | 3 | `dreame/const.py:169`; status 0 while docked (notes) | mower keeps driving home | yes: dock |
| Clear error (task 11 `fault`) | Clear error button, JSON `clear_error` | 3 | `dreame/device.py:684`; status 0 while docked (notes) | code stays set | n/a |
| Mow despite rain (task 11 `fault` 56, then 5:1) | Mow despite rain button | 3 | `dreame/device.py:684`, `services.yaml:623` | mower starts in rain, or does not start | yes: pause or dock |
| All-area start with a stop-point flag (task 100) | none (start uses 5:1) | 5 | gap: `dreame/device.py:5365` has the frame; 5:1 already starts | none | n/a |
| Zone mowing (task 102) | JSON `mow_zones` | 3 | `dreame/device.py:5409` | wrong zones mowed, or none | yes: pause or dock |
| Edge mowing (task 101) | JSON `mow_edges` | 3 | `dreame/device.py:5629` | wrong edges mowed | yes: pause or dock |
| Spot mowing (task 103) | JSON `mow_spots` | 3 | `dreame/device.py:5463` | wrong spot mowed | yes: pause or dock |
| Go to a maintenance point (task 109) | JSON `go_to_point` | 3 | `dreame/device.py:5452` | mower drives somewhere else | yes: pause or dock |
| Switch map (task 200) | JSON `switch_map` | 5 | only one map on this mower. Reachable | wrong map active | yes: switch back |
| App task 3 with p 2 | none | 5 | recorded from the vendor app, meaning unknown, followed by code 48 "task finished" (notes) | none | n/a |
| Remote control (joystick) | none | 5 | Bluetooth only | none | n/a |
| Self-check, cutter calibration (task 503, `CHECK`) | none, refused by the guard | 5 | format from another model's app only | none | n/a |
| Patrol, live video, photos (tasks 107, 108, 400, 401) | none, refused by the guard | 5 | no camera on the A1 Pro | none | n/a |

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
| Text language (`LANG` text) | select | 1 | 11 Dec (notes) | app text in another language | yes |
| Voice language (`LANG` voice) | select | 1 | 11 Dec: French fetched by the mower from the vendor host (0 to 100 % in 4 s), then from the add-on's own copy over LAN HTTP with China blocked (1 s), `LANG` read back French each time. Flow as the vendor app: task 16 `{url, type: 0}`, wait for 2:53 = 100, then `LANG`. English and Chinese are built in. A fetch stuck at 0 % fails after 30 s and leaves the language as it was | mower stays silent | yes: set it back |
| Child lock (`CLS`) | switch | 1 | A1 Pro 11 Dec: turned on and off, each read back from `CFG`, left as it was | panel locked or unlocked | yes |
| Obstacle avoidance on paths (`PATH`) | switch | 1 | 11 Dec sweep (notes) | avoidance off on paths | yes |
| Navigation path (`PROT`) | select | 1 | 11 Dec sweep (notes) | other route | yes |
| Back to the station when idle (`STUN`) | switch | 1 | 11 Dec sweep (notes) | mower stays out when idle | yes |
| AI obstacle photos (`AOP`) | binary sensor and switch, new | 1 | A1 Pro 11 Dec: on and off, each read back; no camera on the A1 Pro, so no effect expected | none known | yes |
| Lift alarm (`ATA` slot 0) | switch; whole record read first, read back | 1 | A1 Pro 11 Dec: turned on and off, each read back from `CFG`, left as it was; app frames `[1,0,0]` and `[0,0,0]` recorded | the wrong anti-theft switch moves (upstream issue #198); read-back raises `write_mismatch` | yes: write again |
| Off-map alarm (`ATA` slot 1) | always written 0 | 5 | needs the 4G Link Module, which this mower lacks | none | n/a |
| Real-time location (`ATA` slot 2, `LOCN`) | always written 0; `LOCN` refused | 5 | needs the 4G Link Module | none | n/a |
| PIN (`PIN`, `ATA` slot 3) | none, refused by the guard | 5 | format from another model's app only; a wrong write could lock the owner out | n/a | n/a |
| Alarm, lock robot (`ARM`, task 12) | none, refused by the guard | 5 | another model's app only | n/a | n/a |
| Continue from the stop point (`BP`) | switch | 1 | 11 Dec sweep (notes); app frame recorded too | stop points cleared when it goes off | no for the cleared points; yes for the switch |
| Charging window on/off (`BAT` charging) | switch | 1 | 11 Dec (notes) | window wrong | yes |
| Charging window times (`BAT` charging) | text | 2 | app frame recorded (notes); pinned `tests/test_relay_formats.py` | wrong charging hours | yes: set them back |
| Return to charge at, resume at (`BAT` power) | two numbers | 1 | 11 Dec, read back with no mismatch (notes) | mower returns too late or too early | yes |
| Resume after charging (`BAT` power slot 2) | switch, still offered | 5 | does not work: status 0, the old value kept, `write_mismatch` raised (notes); the app has no control for it and always sends 1 | none (the mower ignores it) | n/a |
| Human presence alert (`REC`) | none, refused | 5 | no camera | n/a | n/a |
| Weather forecast to the mower (`WINFO`) | none, refused | 5 | another model's app only | n/a | n/a |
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
| Edge laps (slot 11) | read only (per-zone attribute) | 5 | gap: not offered as an entity | n/a | n/a |
| Blade offset (EdgeMaster, slot 10), AI obstacle mask (slot 15) | written back as read | 5 | no effect on the A1 Pro: fixed blade disc, no camera | n/a | n/a |

## Schedules

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Read plans and tasks (`SCHDIV3`, `SCHDDV3`) | Schedules on sensor, `plans` attribute | 1 | a task made in the vendor app read back as Tuesday, all area, 08:00 (README, 11 Dec) | wrong plan shown | n/a (read only) |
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
| Delete, back up or restore a whole map (tasks 205-209) | none, refused by the guard, no code | 5 | never-list | n/a | n/a |
| Mapping run, expand map, create paths (task 110, Bluetooth driving) | none | 5 | driven over Bluetooth with the phone | n/a | n/a |

## Cloud only

| Function | Add-on support | Class | Evidence | Worst case if the format is wrong | Remote undo |
|---|---|---|---|---|---|
| Firmware update, auto-update | none; relay mode drops firmware updates | 5 | never-list: an update could end local control | n/a | n/a |
| Phone push notifications | none; the Device code event and alerts stand in | 5 | the vendor's push service | n/a | n/a |
| Account, sharing, remote access | none | 5 | vendor cloud | n/a | n/a |
| Log reports to support (99:10, 99:20) | none | 5 | uploaded to the vendor cloud | n/a | n/a |
| Wi-Fi setup | none | 5 | Bluetooth from the phone | n/a | n/a |

## Counts

| Class | Rows |
|---|---|
| 1 | 35 |
| 2 | 5 |
| 2b | 0 |
| 3 | 32 |
| 4 | 4 |
| 5 | 36 |
| All | 112 |
