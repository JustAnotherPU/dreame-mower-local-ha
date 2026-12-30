# Dreame Mower Local: setup and reference

This page is the full reference for the add-on: what each feature does, setup, DNS, firewall, relay mode, commands
over MQTT, the garden data and every option. The overview, screenshots and FAQ are in the
[main README](../README.md).

Version 0.6.1. Commands, settings changes, schedule edits and map edits stay off until you turn on the `commands`,
`settings_write`, `schedule_edit` or `map_edit` option. The four families (`security`, `map_manage`, `camera`,
`maintenance`) and the Bluetooth link (`ble`, `wifi_setup`, `remote_control`) are off too. Start, pause, most
settings, schedule edits, no-go areas, spot areas and maintenance points have been sent to a real mower and checked.
The rest has only run against a fake mower (see What works).

> You need a TLS certificate chain and key the mower accepts. The mower only trusts chains under the vendor's root,
> and a certificate authority of your own is refused. This repository does not include one and does not say how to
> get one. The setup page tells you whether the chain you have works.

## What works

"Live" means checked on one Dreame A1 Pro (firmware 4.3.6) and a real Home Assistant on 10 and 11 Dec.
"Mock" means unit tests against a fake mower only.

| Feature | Tested |
|---|---|
| Mower connects over TLS on port 19973, time answer, stays online | live |
| Battery, status, charging state, online, `lawn_mower` activity | live |
| Firmware (from the `DEV` read) | live |
| Task, location, docking state and Wi-Fi from the heartbeat | live (docked only: `idle`) |
| Wi-Fi signal sensor (dBm, from the heartbeat) | the heartbeat byte read live gives -85 dBm (docked), not compared with the app; the sensor has not run on Home Assistant yet |
| Wi-Fi network sensor (`NET`: the current SSID, attribute `networks` with SSID and signal strength) | mock, format from the vendor app, not seen on this mower yet |
| AI obstacle photos (`AOP`): sensor, and a switch with `settings_write` | live, 11 Dec: switched on and off, each read back. The A1 Pro has no camera, so it changes nothing there |
| Device codes from the heartbeat: Error code and Error sensors, Device code event | live (no code set: `0`, `none`); events mock |
| Garden map: read, md5 check, `GET /api/garden`, a copy of each new map in the add-on's storage | live |
| Map read again only when its hash changes | mock |
| `tools/garden_card.py` (YAML block for a card's `garden:` key) | live map (output parsed back equal) |
| Position sensor (`x,y`): dock position while docked | live |
| Position, task progress, mowed area, current zone while mowing (1:4 push), trail (MITRC), zone status | mock (the mower was docked) |
| Obstacles (OBS) | live read gets no answer; the vendor app gets none either (11 Dec); mock |
| Rain protection, frost protection, do not disturb, cutting height, mowing mode | live |
| Mowing direction, edge mowing, LiDAR obstacle avoidance, turning, map-wide or per-zone settings | live |
| Lift alarm, child lock, path obstacle avoidance, navigation path, back to the station when idle, low speed at night, lights, volume, voice prompts, voice language, charging window, continue from the stop point | live |
| Consumables (blades, station brush, maintenance) and maintenance due | live; same percentages and hours left as the vendor app (11 Dec) |
| Totals (area, time, tasks) | live |
| Work log from the task-finished event, Last task sensor | mock (no task ran) |
| Weekly statistics (2:64 push, raw) | not seen yet |
| Schedules (read, plans as an attribute) | live; task decoding live, 11 Dec: a task made in the vendor app read back as Tuesday, all-area, 08:00 |
| Start and pause (`commands: true`) | live, one short run on 10 Dec |
| Alerts: battery too cold to charge, battery low, battery dropping fast, offline away from the station | mock (see Alerts) |
| Find (`commands: true`) | live, 11 Dec: mower answered status 0 |
| Dock, stop returning, clear error (`commands: true`) | live, 11 Dec, sent while docked: status 0, nothing moved |
| Other commands (`commands: true`): stop, resume, zone, edge and spot mowing, go to a maintenance point, switch map | mock, never sent to a mower |
| Settings writes (`settings_write: true`): rain and frost protection, rain delay, do not disturb, obstacle avoidance on paths and edges, navigation path, back to the station when idle, low speed at night, lights, volume, continue from the stop point, cutting height, mowing mode, direction and angle, edge mowing, LiDAR obstacle avoidance, lowest obstacle, obstacle distance, safe edge mowing, turning method, charging window, the four voice prompt switches | live, 11 Dec: each changed, read back from the mower and restored |
| Schedules on/off, mowing settings per zone (`settings_write: true`) | live, 11 Dec: changed, read back and restored |
| Lift alarm, child lock (`settings_write: true`) | live, 11 Dec: each turned on and off, read back, left as it was |
| Consumable resets (`settings_write: true`) | mock, never sent |
| Battery levels (`settings_write: true`): return to charge at, resume mowing at | live, 11 Dec: changed and restored, read back with no mismatch |
| Resume after charging (`settings_write: true`) | does not work: the mower answers 0 but keeps the old value (the add-on raises write_mismatch). The vendor app has no control for it and always sends 1 |
| Text language (`settings_write: true`) | live, 11 Dec: changed and restored |
| Voice language (`settings_write: true`) | live, 11 Dec: French fetched from the add-on's own copy over the LAN with the internet blocked, then switched; read back French |
| Mow despite rain button (`commands: true`) | mock, never sent |
| Make 3D map button, 3D map progress sensor (`commands: true` for the button) | mock, format from the vendor app, never sent; whether the mower drives for it is not known |
| Schedule start time (`settings_write` and `schedule_edit`) | live, 11 Dec: a vendor-app task moved from 08:00 to 10:30, mower answered 0, the vendor app then showed 10:30 |
| Schedule tasks with days and zones (`settings_write` and `schedule_edit`) | live, 11 Dec: an empty plan got a Monday zone task and a Saturday all-area task, read back exactly, then emptied |
| Vendor app writes recorded over relay mode (11 Dec): charging window, battery levels, voice prompts, mowing settings (PRE), schedules, continue from the stop point, anti-theft, Find | each has the format the add-on sends |
| Map edits (`map_edit: true`): no-go area (rectangle), spot area, maintenance point, delete an item | live, 11 Dec: each added, read back from the map, then deleted |
| Map and zone rename (`map_edit: true`) | never sent by the add-on; the vendor app's renames (relay mode, 11 Dec) use the add-on's format: 210 `{"name", "idx"}` and 219 `{"name", "region"}` inside 204/201 |
| Other map edits (`map_edit: true`): no-go lines and circles, ignore areas, split and merge zones | mock, never sent |
| Phone on Bluetooth sensor (1:53), `powered_off` alert (2:57) | mock, not seen live yet |
| Log per run (`runs/<unix s>.json`, `GET /api/runs`) | mock |
| Mower file uploads answered locally (`GET /api/uploads`) | live, 11 Dec: the mower uploaded its Wi-Fi coverage map right after connecting |
| Setup page | live (the page answers through ingress) |
| Built-in DNS | mock |
| PIN locked and Camera on binary sensors (heartbeat byte 14, bits 5 and 7) | mock; Camera on is offered only when the mower's `CFG` holds `REC` |
| Set daylight saving time and Set weather adaptation switches (`settings_write: true`, `DLS` and `WRF`) | mock, never sent; offered only when the mower's `CFG` holds the key. What `DLS` does is not known |
| JSON `task` and `read` actions, the reply event | mock, never sent |
| The four families (`security`, `map_manage`, `camera`, `maintenance`) | mock, never sent |
| Bluetooth link (`ble`): reads, Wi-Fi setup, remote control, joystick, mapping steps | mock; the mower was seen advertising and accepting a connection through an ESPHome proxy, no byte sent to it |

Over MQTT discovery, Home Assistant gets about 50 read-only entities: sensors, binary sensors, the `lawn_mower` and
a Device code event. `commands` adds the `lawn_mower`'s start, pause and dock, plus Stop, Find, Resume, Stop
returning, Clear error, Mow despite rain and Make 3D map buttons. `settings_write` adds a switch, number, select or text for each
setting, and Reset buttons for the consumables. The Device code event fires once per change, with `event_type`
`error`, `warning`, `maintenance`, `info` or `cleared` and the code, name and level as attributes. It also carries
the answers to the JSON `task` and `read` actions, with `event_type` `reply`. You can use it in
an automation to send a phone notification.

### Alerts

Four binary sensors, each with a matching Device code event (`event_type: alert`, the sensor's name in `alert`) when
it turns on and a `cleared` event when it turns off:

| Entity | On when |
|---|---|
| Charging paused: battery too cold | device code 43 or 59 is set or announced, or the status or charging state is 16 |
| Battery low | battery at 20 % or less, or device code 54 |
| Battery dropping fast | off the station, the battery loses 20 points or more within 5 minutes; stays on until docked |
| Offline away from the station | the mower disconnects while its last status was not charging or charged |

These alerts come from a real case. A cold battery stopped charging for days while the gauge kept reading 100 %. Off the
station the reading fell from 99 % to 4 % in 77 seconds, and the mower drove home and shut down. Code 43 and status 16
are taken from the cloud integration's code tables and have not been seen on this mower yet, so the drop and offline
alerts are the ones that would have caught that evening.

The Device code event also fires with `alert: powered_off` when the mower announces it is turning off (2:57). That
format comes from the cloud integration and has not been seen live.

The two alert entities that matter when the mower is gone (Device code and Offline away from the station) stay
available while it is disconnected. An automation that sends a phone notification:

```yaml
automation:
  - alias: Mower alert
    triggers:
      - trigger: state
        entity_id: event.dreame_mower_device_code
    conditions:
      - condition: template
        value_template: "{{ trigger.to_state.attributes.event_type in ['alert', 'error'] }}"
    actions:
      - action: notify.mobile_app_your_phone
        data:
          message: "Mower: {{ trigger.to_state.attributes.alert or trigger.to_state.attributes.name }}"
```

The entity id depends on the device name you set.

Info codes (task started, rain hold, do not disturb and so on) go to the Device code event only. The Error and
Error code sensors show `none` and `0` for them.

After a write of the battery levels, the language or the lift alarm, the add-on reads the settings again and
compares the whole record with what it meant to write. If any slot differs, the Device code event fires with `event_type: alert`,
`alert: write_mismatch`, the key and the slots. On one A1 Pro a write changed the wrong anti-theft switch
(antondaubert/dreame-mower issue #198).

### Rain, Stop and the PIN

The Rain hold sensor is on while the mower reports a rain code (56, 57 or 58) or a rain hold end time still ahead.
The Mow despite rain button (`commands`) does what the app's button does: it clears code 56 and then starts a task.
Home Assistant shows it as unavailable when there is no rain hold, and the add-on refuses it then too.

Stop leaves the mower locked until someone types the PIN on the mower itself (A1 Pro manual). Pause and dock do not.
Use pause or dock in automations, and keep Stop for when you are standing next to the mower. The PIN locked binary
sensor shows the lock from the heartbeat.

### Commands over MQTT

With any option on, the add-on also listens on `mower_local/command` for JSON such as:

```json
{"action": "mow_zones", "zones": [1, 2]}
```

The guard refuses an action unless its option is on, and every command is logged with the mower's answer. Points are
millimetres in the garden frame; the add-on converts them to the metres the mower takes.

The add-on does not check who published a command. Once `commands` is on, anyone who can publish on Home Assistant's
MQTT broker can start the mower. Give each MQTT user only the topics it needs (Mosquitto ACLs) and do not share the
broker login with other devices.

| Option | Actions |
|---|---|
| `commands` | `start`, `pause`, `dock`, `stop`, `find`, `resume`, `stop_returning`; `mow_zones` `{"zones": [ids]}`; `mow_edges` `{"edges": [[zone, contour], ...]}`; `mow_spots` `{"spots": [ids]}`; `go_to_point` `{"points": [ids]}`; `switch_map` `{"map_id": n}`; `clear_error` `{"code": n}`; `make_3d_map` `{"map_id": n}` (leave `map_id` out for the current map) |
| `settings_write` | `write` `{"key": "VOICE", "d": {...}}` (any write on the allowlist, checked field by field; the anti-theft record and the battery levels have their own paths); `set_preference` `{"field": "cutting_height", "value": 50, "zone": 0}` (zone 0 is the whole map); `set_schedule` `{"slot": 1, "on": true}`; `set_power` `{"recharge": 15, "resume": 100, "resume_after": 1}` (each field optional); `reset_consumable` `{"name": "blades"}` |
| `settings_write` and `schedule_edit` | `set_schedule_start` `{"slot": 1, "task": 2, "start": "10:30"}` (task numbers in the order the Schedules sensor's `plans` attribute lists them) |
| `settings_write` and `schedule_edit` | `set_schedule_tasks` `{"slot": 2, "tasks": [{"days": ["monday", "thursday"], "start": "08:00", "mode": "zones", "zones": [1]}, {"days": ["saturday"], "start": "07:30"}]}` replaces every task of the plan; `mode` is `all_area` (default), `zones` or `edges` (`"edges": [[zone, side], ...]`); at most 2 tasks a day at different times, as the app; `"tasks": []` empties the plan |
| any option | `task` `{"o": opcode, "d": {...}, "via": "ble"}`: any task on the allowlist (`tables.TASKS`, `tables.BLE_TASKS`) except those with their own action (map edits, the 3D map, voice packs); the opcode still needs its own option, and `via` (optional) sends it over the Bluetooth link. `read` `{"key": "MISTA", "d": {...}, "via": "ble"}`: any read on the allowlist. The answer comes on the Device code event with `event_type` `reply`: the answer comes whole only for `PIN`, `MISTA`, `CHECKI` and `SCHDTV3` (answers over 2000 characters are only announced); `DEV`, `NET`, `LOCN` and `REMOTE` answers carry no data; every other read, and every task answer, carries only its shape (key names and types) |
| `ble`, `remote_control` and `commands` | `joystick` `{"v": linear, "w": angular, "cut": 0/1}`, one frame over Bluetooth (at most 80 and 36, as the app), sent only while the link is up and never queued behind other calls. Keep sending while the stick is off centre, and send `0, 0` to stop; if no new frame comes within 300 ms, the add-on sends the zero frame itself |
| `map_edit` | `rename_map` `{"name"}`; `set_nogo` `{"shape": "line"/"rectangle"/"circle", "points", "radius", "id"}`; `set_spot_area` `{"points", "id"}`; `set_ignore_area` `{"points", "id"}`; `set_maintenance_point` `{"point", "heading", "id"}`; `delete_item` `{"id", "type": "zone"/"nogo"/"path"/"spot"/"point"/"ignore_area"}`; `rename_zone` `{"zone", "name"}`; `split_zone` `{"zone", "start", "end"}`; `merge_zones` `{"zones": [a, b]}` |

Leave `id` out to create a new item. Map edits run one at a time inside the mower's edit mode. Maintenance points
are set and deleted in point mode instead, as the app does, because in edit mode the A1 Pro answers but keeps
nothing. After every edit, including a failed one, the add-on sends "leave edit mode" and reads the map again. If the
connection drops in between, the mower may stay in edit mode until it reconnects; check the app or restart the mower
if the map looks locked. Map edits are refused while a task runs. Deleting, clearing, backing up and restoring a
whole map go through the `task` action (opcodes 205 to 209) and need `map_manage`. Retained messages are ignored, so an old command is
never replayed when the add-on restarts.

### Garden map

`GET /api/garden` (in the add-on panel, or `/api/garden` through ingress) returns:

```json
{"units": "mm", "boundary": [[x, y], ...], "zones": [{"id": 1, "name": "...", "poly": [[x, y], ...], "area_m2": 12.3}],
 "nogo": [{"poly": [[x, y], ...]}], "paths": [{"poly": [[x, y], ...]}], "dock": {"x": 0, "y": 0, "a": 0}, "map_id": 1}
```

Millimetres in the mower's frame, x to the right, y up (see [docs/PROTOCOL.md](../docs/PROTOCOL.md)). The A1 Pro has no
separate boundary, so `boundary` is the zone outline (or the hull of all zones). A field the mower does not have is
an empty list. Turn it into a card block with `python3 tools/garden_card.py garden.json`.

### Card data

The fields below are new since 0.2. They only add keys, so a card written for the 0.2 contract keeps working. Everything is in
the garden's frame (millimetres, y up).

| Where | Field | Content |
|---|---|---|
| `/api/garden` | `trail` | `[{"poly": [[x, y], ...]}]`: the lanes of the running or last task, one entry per stretch between lifts, at most 20000 points in all |
| `/api/garden` | `obstacles` | `[{"id", "type", "poly": [[x, y], ...]}]`: obstacles the mower met on this map, at most 500 |
| `/api/garden` | `zone_status` | `[{"id", "state"}]`: per zone of the running task, `queued`, `mowing`, `done`, `paused` (or `code_N`) |
| `/api/garden` | `spots`, `points`, `id` on `nogo` and `paths` | spot areas and maintenance points with their ids, which spot mowing, go to point and delete need |
| `/api/garden` | `position` | `{"x", "y", "a", "source"}` or `null`; `source` is `live` (1:4), `mpos` or `dock` |
| Position sensor attributes | `trail`, `trail_points`, `obstacles` | the last 200 trail points, the total count, the obstacle count |
| Task progress attributes | `zones`, `stop_points` | zone status as above; `[{"zone", "progress"}]` where an unfinished task will go on |
| Last task attributes | the last entry, `history` | work log entries `{"mode", "duration_min", "area_m2", "result", "start", "scheduled", "at", ...}`, newest first, at most 20 |
| Error attributes | `active`, `last_announced` | `[{"code", "name", "level"}]` set now; the last code the mower announced |

### Runs and uploads

Each finished task keeps its trail and battery curve in `runs/<unix s>.json` in the add-on's storage (the 100
newest). `GET /api/runs` lists them and `?at=<unix s>` returns one.

When the mower asks where to upload a file, the add-on answers with an address on its own `voice_port`, and the file
lands in its storage. `GET /api/uploads` lists the files and `?name=` returns one. The Wi-Fi coverage map arrives
this way right after the mower connects: the add-on reads it and puts it on the Wi-Fi signal sensor
(attribute `coverage_map`, also `wifi_map` in `/api/garden`), as a grid in the garden's frame (mm) with one dBm
value per 2 m cell. When the mower uploads a task's detail file here, the add-on attaches it to that run; this has
not been seen yet.

The Make 3D map button (or `make_3d_map`) asks the mower to build the 3D map of a map. The 3D map progress sensor
follows it in percent. Its attributes give `state` (`running`, `done`, `timeout` after 15 min, `failed`, or
`interrupted` when the mower reconnected meanwhile), `on_mower` (whether the mower reports a stored 3D map) and
`file_received`. The file itself comes in as an upload and is listed by `GET /api/uploads`. Its format is unknown,
so any upload after the job, except the `.txt` log, counts as received. None of this has been seen on a mower yet.

## What does not work (yet)

- Remaining time stays unknown: the mower sends no such value that we know of.
- The battery percentage can be wrong when the battery is cold (it read 100 % and then fell to 4 % within a
  minute and a half of leaving the station). The add-on shows what the mower reports.
- The obstacle read (OBS) gets no answer from the A1 Pro; the list stays empty.
- Weekly statistics are passed on raw: the 2:64 fields and units are not known.
- Language: the 16 names come from the voice table. Whether the text language uses the same list is a guess, so
  the Set text language select may show the wrong name.
- Voice packs: a voice language other than English or Chinese needs its pack on the mower first. The add-on serves
  its own copy over plain HTTP on `voice_port` (19977) from `/share/mower_local/voice/<folder>/<CODE>.tar.gz`
  (`p2255` for Dreame, `g2405` for MOVA, untested). A missing pack is fetched once from the vendor host
  (`static.tsingting.tech`, hosted in China) while it is reachable; otherwise copy the files there by hand. Without a
  copy the mower is sent the vendor URL and needs the internet. The packs are Dreame's files and are not in this
  repository.
- Schedules: plans can be turned on and off, a task's start time moved, and a plan's tasks replaced with
  `set_schedule_tasks` (days, start, all area, zones or edges). The task encoder follows the vendor app's byte for
  byte. Patrol and cyclic tasks are not written: a plan holding one is left alone.
- Lift alarm: the add-on always writes the off-map and location alarms as off, because they need the Link Module
  (GPS and 4G), which the tested mower does not have. On a mower with a Link Module, turning the lift alarm on or
  off from Home Assistant turns those two off; set them again in the app.
- The PIN (`PIN`, with `settings_write` and `security`), the lock task (op 12, `security`), the garden location
  (`LOCN`, with `settings_write` and `map_manage`) and the robotic arm (`ARM`, with `settings_write` and
  `maintenance`) follow the vendor plugin's formats and have never been sent to a mower. A wrong PIN write could lock
  you out of the mower. `ARM` drives the arm of one MOVA model; it is not an alarm.
- Map management, the camera family and maintenance (`map_manage`, `camera`, `maintenance`) have only run against a
  fake mower. The camera tasks need a camera, which the A1 Pro does not have. Video streams go through the vendor's
  P2P cloud service, so the add-on can only turn the camera on or off.

Some app features need the vendor cloud, and the add-on cannot replace them:

- firmware updates (switch back to the cloud for one, see Rollback, and turn auto-update off in the app first);
- phone push notifications from the app (use the Alerts above instead);
- log reports, account sharing and access from outside your home (use Home Assistant's own remote access).

Others only work over Bluetooth: the remote control (joystick), changing the mower's Wi-Fi network and the mapping
steps. The add-on carries them over its Bluetooth link, which needs the companion integration
(`custom_components/mower_local_ble`, see [docs/BLE.md](../docs/BLE.md)) and a Bluetooth adapter or ESPHome proxy
within range of the mower. The integration has only run in its unit tests, never inside Home Assistant. The joystick is not usable through a far proxy. No byte has been sent to a mower over this
link yet. A failed Wi-Fi switch would leave the mower off the network, so test it standing next to the mower.

## How it works

The mower looks up its broker by DNS name and connects with MQTT over TLS. You point that name at your Home
Assistant host. The add-on listens on that address and `advertise_host` only (or `bind_host` when you set it). It
learns the mower's device id (DID, which can be negative) and its network address from its first session and from
then on accepts only that id from that address. A second connection with the same id from another address is
refused and never replaces the mower's session. If the mower gets a new address, set `device_ip` to it, or to `any`
to pin it again from the next session. The add-on never forwards anything from the mower to the vendor cloud; the
only thing it fetches from outside is a missing voice pack, once.

The add-on's web pages (`/api/state`, `/api/garden`, `/api/runs`, `/api/uploads` and the setup page) listen on
127.0.0.1 and on the Supervisor's ingress gateway only, and ask for no login there: Home Assistant's ingress does
the login. The add-on runs on the host network, so any program on the Home Assistant host itself can read them. They
hold the garden map, the mower's position and its uploads, no password or key. A second listener on `voice_port`
(19977, plain HTTP, all addresses, LAN peers only) serves voice packs and takes the mower's uploads.

Every message to the mower goes through one allowlist (`mower_local/guard.py`). With all options off it allows
`get_properties` on the properties the A1 Pro answered, a fixed list of reads (info, settings, map, dock, position,
preferences, schedules) with their arguments in range, the answer to the time query, and the answer to the mower's
upload address request (an address on this network only). `commands: true` adds the command tasks listed above.
`settings_write: true` adds the settings writes, each record checked slot by slot against its allowed values.
`schedule_edit: true` together with `settings_write` adds the schedule content writes, and `map_edit: true` adds the
map edit tasks. Each family option adds its own tasks, and with `settings_write` its own writes. Anything else is
refused before it is sent. Requests over the Bluetooth link go through the same allowlist (`guard.check_ble`), which
also holds the Bluetooth-only opcodes; the MQTT path never accepts those. With every option off the Home Assistant
side subscribes to nothing, so nothing from Home Assistant can reach the mower.

## Install

1. Get a certificate chain and key the mower accepts (see the box above).
2. Install the add-on:
   - from this repository: Settings > Add-ons > Add-on store > menu (top right) > Repositories, add
     `https://github.com/JustAnotherPU/dreame-mower-local-ha`, then install "Dreame Mower Local"; or
   - locally: run `tools/pack_addon.sh`, unpack `dist/mower_local.tar.gz` into Home Assistant's `/addons` folder,
     then Add-on store > menu > Check for updates.
3. Start the add-on and open its panel. With no certificate it starts in setup mode: only the page runs.
4. On the setup page:
   1. Run the checks.
   2. Confirm the address of this machine.
   3. Give the certificate (upload, or paths under `/ssl`).
   4. Restart the add-on from the banner.
5. Set up DNS (next section), then press "Watch for the mower".

The entities need Home Assistant's MQTT broker. The add-on finds the Mosquitto add-on by itself.

## DNS

The mower finds its broker by name. You answer that one name with your Home Assistant host's address, so the
mower connects to the add-on instead of the vendor. The A1 Pro in Europe asks for `10000.mt.eu.iot.dreame.tech`
(port 19973); other regions put their own code in place of `eu`. On a MOVA 600 (`mova.mower.g2405b`, firmware
`4.3.6_0520`) in Europe, the broker is `20000.mt.eu.iot.mova-tech.com` on port 19974 (`vendor: mova`,
`broker_port: 19974`). To see what your mower really asks for, turn on `dns: on`, point the mower's DNS at the add-on,
and read `dns_seen` on the pre-flight answer or `/api/state`.

Set only that exact name in your router or DNS server. The setup page has copy-paste blocks for AdGuard Home,
Pi-hole, dnsmasq, OpenWrt, UniFi, OPNsense or pfSense, MikroTik and Technitium. Do not rewrite all of
`*.dreame.tech`: other Dreame devices may still need the real cloud.

If Home Assistant also runs the Dreame cloud integration, that integration looks up the same name, reaches the
add-on and is refused every 15 seconds (the log shows "CONNECT refused ... robot clients only"). Disable it once the
add-on works; it cannot reach the cloud broker any more.

## Firewall

Once the mower works locally, block its internet access so it cannot fall back to the vendor cloud. Keep its DNS
working, because it must still look up the broker name. The mower must reach the Home Assistant host on TCP 19973,
and on TCP 19977 (`voice_port`) for voice packs and uploads.

## Relay mode (learning what the app sends)

Local mode is the default and the normal way to run the add-on. Relay mode is a tool for testing: turn it on to see
what the app sends for a command, then set `mode` back to `local`.

The vendor app can do things the add-on has no format for: some settings, the PIN, patrol and cyclic schedule
tasks. Relay mode records what the app sends while it keeps working normally, so those formats can be read later.

In relay mode the add-on passes the mower's session to the vendor broker byte for byte, in both directions, except
firmware updates (below). The mower's CONNECT, with its credentials, goes to the vendor broker as it would without
the add-on, and is never logged or recorded. The add-on sends nothing of its own: no reads, no commands, no time
answer. Every option that sends something (`commands`, `settings_write`, `schedule_edit`, `map_edit`, the four
families and the Bluetooth options) is treated as off. Entities only change from
what passes by (the mower's property pushes and its replies to the app's reads), so many of them stay unknown.

Every PUBLISH, both ways, goes to `/data/relay/<date>.jsonl` in the add-on's storage, one JSON object per line. A
full file (20 MB) continues in `<date>.1.jsonl`, and the 30 newest files are kept. The DID (as a value, a number or a
key), the user id in topics, MAC addresses in any notation, URL query strings, and the value of any field whose name
contains `sn`, `serial`, `token`, `mac`, `did`, `uid`, `pwd`, `pass`, `pin`, `ssid`, `lat` or `lon` are masked, also
inside JSON carried in a string. Maps and schedules are kept as they are, so the recordings are still sensitive. They
are left out of Home Assistant backups (`backup_exclude`). Do not copy them anywhere public, and delete them when you
are done with the Clear recordings button on the recordings page. That page is linked at the bottom of the add-on's
setup page (Open Web UI) as "Commands recorded in relay mode" and lists the last 100 commands with their JSON. The
Relay last app command sensor shows only the newest command's method, siid:aiid and 2:50 key, and its time.

The vendor broker's address comes from DNS-over-HTTPS (Cloudflare at 1.1.1.1, then Google), with each resolver's
certificate checked, or from `upstream_host`. Plain DNS is never used: this host's resolver points the broker name at
the add-on, and on the network this was tested on even plain DNS sent to 1.1.1.1 or 8.8.8.8 was answered by the local
resolver with the Home Assistant address. An address of this host is refused, since relaying to itself would loop.
After a failure the add-on waits 2, 4, 8 and up to 300 seconds before it dials the vendor broker again, and closes
the mower's sessions in between.

With `relay_block_ota` on (the default), a message from the vendor broker that looks like a firmware update is
dropped instead of passed to the mower. The add-on acknowledges it to the vendor broker under its own packet id, so
neither side loses track of its ids. These count as a firmware update: a method name containing `ota`, `upgrade`,
`firmware` or `otc` (such as `miIO.ota`), task opcode 8, an http(s) URL ending in `.bin`, `.pkg`, `.img`, `.zip` or
`.tar.gz` or containing `/ota` or `firmware`, and a payload that is not JSON but contains `"ota` or `ota_`. Some
ordinary messages may be dropped by mistake; that costs a command, while a firmware update over a relay could
change how the mower talks and end local control. Each drop is logged as a warning, written to the recordings with
`"dropped": "ota"`, and fires the Device code event with `alert: ota_blocked`. Messages from the mower to the vendor
broker are never dropped. Turning `relay_block_ota` off lets the vendor push firmware to the mower, which can break
local mode for good. Leave it on.

Relay mode learns nothing. The mower's DID and address must already be pinned from a session in local mode, and a
mower that is not pinned yet is refused. The mower counts as online only once the vendor broker has accepted its
CONNECT.

The add-on checks the vendor broker's certificate against the system CAs and the broker name. On 10 Dec the Dreame
EU broker failed that check, because a CA outside the system store issued its certificate. When the check fails, the
add-on closes the mower's session and logs the certificate's sha256. To relay to that broker anyway, compare that
value with what you get yourself over DNS-over-HTTPS, then set `upstream_fingerprint` to it:

```sh
N=10000.mt.eu.iot.dreame.tech
IP=$(curl -s -H 'accept: application/dns-json' "https://1.1.1.1/dns-query?name=$N&type=A" \
  | python3 -c 'import json,sys; print([a["data"] for a in json.load(sys.stdin)["Answer"] if a["type"] == 1][0])')
echo | openssl s_client -connect "$IP:19973" -servername $N 2>/dev/null | openssl x509 -noout -fingerprint -sha256
```

`upstream_insecure: true` skips the check altogether, and the add-on accepts it only with a fixed `upstream_host`. Do
not use it: anyone on the path could then pose as the vendor broker and get the mower's credentials.

To switch to relay mode:

1. If the app lets you, turn automatic firmware updates off: in relay mode the mower talks to the vendor cloud
   again. `relay_block_ota` drops updates either way.
2. Check that the mower has had a session in local mode (the add-on pins it then). Set `mode` to `relay` and
   `upstream_fingerprint` as above. Leave your DNS as it is: the mower must still reach the add-on.
3. Restart the add-on. The log says "relay: mower session passed to the vendor broker" once the mower reconnects.
4. Use the app as usual. Each command appears on the sensor and on the recordings page.
5. When you are done, set `mode` back to `local` and press Clear recordings.

To switch back, set `mode` to `local` and restart the add-on. If the vendor broker cannot be reached, the add-on
closes the mower's session and logs why; the mower dials again. The DNS rollback is the same in both modes.

## Rollback

1. Remove the DNS override for the broker name (or turn `dns` off).
2. Remove the firewall block.
3. Power-cycle the mower. It connects to the vendor cloud again and the vendor app works as before.
4. Stop or uninstall the add-on. Its entities become unavailable; delete them in Home Assistant if you like.

With all options off the add-on only reads, so there is nothing to undo on the mower. Anything you changed while
another option was on (settings, schedules, the map, the PIN, the Wi-Fi network, consumable counters) stays on the
mower after a rollback; change it back in the app.

## Safety options

The add-on starts read-only. Each of these options unlocks one part of the rest, and all are off by default:

- `commands`: start, pause, dock, stop, resume and the other tasks that move the mower;
- `settings_write`: settings, schedules on/off, mowing preferences and consumable resets. This includes safety
  settings: it can turn off LiDAR obstacle avoidance, the child lock and the lift alarm, and turning a schedule on
  lets the mower start by itself later;
- `schedule_edit` (needs `settings_write` too): moves a schedule task's start time, or replaces a plan's tasks
  (days, start, all area, zones or edges; at most 2 tasks a day). Before each change the add-on keeps a copy of the
  schedule document in its storage (`schedules/`, the five newest per map). It does not restore that copy by itself.
  The change is refused while a task runs or is paused;
- `map_edit`: changes to the mower's map;
- `security`: the lock task, and with `settings_write` the PIN write;
- `map_manage`: map clear, delete, backup and restore, map expansion, learning and the building steps, and with
  `settings_write` the garden location. On its own it can delete the mower's map;
- `camera`: patrol, the video switch, photos and AI obstacles, and with `settings_write` person detection, patrol
  items and ignoring an AI obstacle;
- `maintenance`: plan tasks, cutter calibration, and with `settings_write` the self-check, debug mode and the
  robotic arm;
- `ble`: the Bluetooth link. `wifi_setup` adds the Wi-Fi change and `remote_control` (with `commands`) the remote
  control and the joystick.

With all of them off, the Home Assistant side subscribes to no command topic and the allowlist in
`mower_local/guard.py` only lets reads and the time and upload address answers through. A moving mower can hurt
people and pets, so check the garden before you start it from an automation, the same as with the app. A firmware
update (task 8) and reset (task 0) are never sent, whatever the options say, and the Bluetooth-only opcodes never go over MQTT.

Once the mower's internet access is blocked, the vendor app can no longer reach it either. If the add-on is then
stopped, crashed or unreachable while the mower is mowing, the only way to stop it is the STOP button on the mower.

## Options

| Option | Default | Meaning |
|---|---|---|
| `advertise_host` | empty | This host's address on your network. Empty: found from the Supervisor. |
| `bind_host` | empty | Address the broker and DNS listen on. Empty: the broker listens on `advertise_host`, on the local addresses the mower's broker name resolves to, and on the address the pinned mower used. `0.0.0.0`: every address. |
| `tls_cert_file`, `tls_key_file` | empty | Certificate chain and key under `/ssl`. Empty: set them on the setup page. |
| `device_id` | empty | The mower's DID. Empty: learned from its first connection. |
| `device_model` | `dreame.mower.g2540d` | Shown in Home Assistant's device info. |
| `region` | `eu` | Region in the broker name. |
| `vendor` | `dreame` | `dreame` or `mova`: the broker name and the manufacturer shown. |
| `device_name` | `Dreame Mower` | Device name in Home Assistant. |
| `device_ip` | empty | Only this address may connect as the mower. Empty: pinned from the mower's first session and kept. `any`: forget the pinned address and pin again from the next session. |
| `broker_port` | `19973` | The port the mower dials (`19973` for Dreame, `19974` for MOVA). |
| `voice_port` | `19977` | Plain HTTP port for voice packs and the mower's uploads (LAN only). |
| `mqtt_host`, `mqtt_port`, `mqtt_username`, `mqtt_password` | empty, 1883 | Home Assistant's MQTT broker. Empty: from the Supervisor. |
| `discovery_prefix` | `homeassistant` | MQTT discovery prefix. |
| `dns` | `off` | `on`: answer the mower's broker name on port 53 (only that name). |
| `commands` | `false` | `true`: Home Assistant may start, pause, dock, stop, resume and send the mower (see Commands). |
| `settings_write` | `false` | `true`: Home Assistant may change settings, schedules on/off and reset consumables. |
| `schedule_edit` | `false` | `true` (with `settings_write`): Home Assistant may move a schedule task's start time and replace a plan's tasks. |
| `map_edit` | `false` | `true`: Home Assistant may change the mower's map (no-go areas, zones, spot areas, names). |
| `security` | `false` | `true`: the lock task, and with `settings_write` the PIN write. |
| `map_manage` | `false` | `true`: map clear, delete, backup, restore, expansion, learning and building steps, and with `settings_write` the garden location. |
| `camera` | `false` | `true` (camera models): patrol, video switch, photos, AI obstacles, and with `settings_write` person detection and patrol items. |
| `maintenance` | `false` | `true`: plan tasks, cutter calibration, and with `settings_write` self-check, debug mode and the robotic arm. |
| `ble` | `false` | `true`: open the Bluetooth link for the companion integration (docs/BLE.md). |
| `wifi_setup` | `false` | `true` (with `ble`): add, switch or delete the mower's Wi-Fi network (task 14). |
| `remote_control` | `false` | `true` (with `ble` and `commands`): remote control (tasks 2, 3, 15) and joystick frames over Bluetooth. |
| `ble_port` | `19978` | Loopback port the companion integration connects to. |
| `ble_token` | empty | Secret the companion integration must give, at least 12 characters. Empty or shorter: no Bluetooth link. |
| `mode` | `local` | `relay`: pass the mower's session to the vendor broker and record it (see Relay mode). |
| `upstream_host` | empty | Relay mode: the vendor broker's IPv4 address. Empty: looked up over DNS-over-HTTPS (1.1.1.1, then Google). |
| `upstream_fingerprint` | empty | Relay mode: the sha256 of the vendor broker's certificate. When set, it replaces the system CA check. |
| `relay_block_ota` | `true` | Relay mode: drop firmware updates from the vendor broker. `false` is unsafe: an update can end local control. |
| `upstream_insecure` | `false` | Relay mode: `true` skips every check of the vendor broker's certificate (only with `upstream_host`). Unsafe: anyone on the path could read the mower's credentials. |

## Tested

Reads were checked live on one A1 Pro, start and pause once during a short run, and the writes marked live above on
11 Dec. Every other command and write has only run against a fake mower. See [docs/TESTED.md](../docs/TESTED.md).

[docs/FEATURES.md](../docs/FEATURES.md) lists every function of the mower with what the add-on offers and how strong
the evidence is.

## Development

Standard library only, Python 3.12 or newer. Run the tests (658) with `python -m pytest` from the repository root.
`tests/test_no_private.py` fails the build if a certificate, a private address, a MAC address or an e-mail address
gets into the tree.

## Licence

MIT. Most of the plumbing (MQTT codec, broker, DNS responder, HTTP server, pre-flight checks, setup page) comes
from the MOVA Local project; see [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
