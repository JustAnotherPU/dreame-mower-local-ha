<div align="center">

<img src="docs/media/dashboard.gif" alt="A Dreame A1 Pro dashboard in Home Assistant: the mower on the left, the garden map on the right" width="820">

# Dreame Mower Local for Home Assistant

**Your Dreame or MOVA robot mower in Home Assistant, without the vendor cloud.**<br>
The mower talks to an add-on on your own network instead of Dreame's servers. Stock firmware, no root.

[![Add-on version](https://img.shields.io/badge/dynamic/yaml?url=https%3A%2F%2Fraw.githubusercontent.com%2FJustAnotherPU%2Fdreame-mower-local-ha%2Fmain%2Faddon%2Fconfig.yaml&query=%24.version&label=add-on&color=41BDF5)](CHANGELOG.md)
[![Home Assistant add-on](https://img.shields.io/badge/Home%20Assistant-add--on-41BDF5?logo=homeassistant&logoColor=white)](#install)
[![Python 3.12, standard library only](https://img.shields.io/badge/python-3.12%2B%20%C2%B7%20stdlib%20only-3776AB?logo=python&logoColor=white)](#development)
[![MIT licence](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Install](#install) · [How it works](#how-it-works) · [Features](#features) · [FAQ](#faq) · [Docs](#documentation)

</div>

---

Dreame mowers need the vendor's cloud for almost everything, and the Home Assistant integrations reach them through
that same account. This add-on stands in for the cloud on your own network. The mower connects to it as if it were
Dreame's server, and Home Assistant gets about 50 entities over MQTT discovery, plus the garden map for cards. You
don't install a custom integration.

The add-on starts read-only. Commands, settings changes, schedule edits and map edits each have their own option, and
all four are off until you turn them on. The mower stays on its stock firmware. To go back to the vendor cloud, you
remove the DNS override and power-cycle the mower.

> [!IMPORTANT]
> You need a TLS certificate chain and key the mower accepts. The mower only trusts chains under the vendor's root,
> and a certificate authority of your own is refused. This repository does not include one and does not say how to
> get one. The setup page tells you whether the chain you have works.

## Highlights

- **Mowing:** start, pause, dock, find, and zone, edge and spot mowing, behind the `commands` option. A Mow despite
  rain button does what the app's button does.
- **Garden map:** zones, no-go areas, paths, spot areas, maintenance points, the trail of the running task and the
  Wi-Fi coverage map the mower measures, in millimetres for your own cards (`/api/garden`).
- **Every setting the app shows:** rain and frost protection, do not disturb, cutting height, mowing mode and
  direction, edge mowing, LiDAR obstacle avoidance, lights, volume, child lock, lift alarm, charging window, battery
  levels. Each write is read back from the mower.
- **Schedules:** plans on and off, a task's start time, and whole plans with days and zones, written the way the
  vendor app writes them.
- **Map edits:** no-go areas, spot areas and maintenance points, each run inside the mower's edit mode and read back.
- **Alerts:** battery too cold to charge, battery low, battery dropping fast and offline away from the station, as
  binary sensors and a Device code event for phone notifications.
- **Voice packs served locally:** the add-on keeps its own copy and the mower fetches it over your LAN.
- **Relay mode:** pass the mower's session to the real cloud byte for byte and record what the app sends, so new
  formats are copied from the app instead of guessed.

Developed and tested on a Dreame A1 Pro (`dreame.mower.g2540d`), firmware 4.3.6. Other Dreame mowers and MOVA mowers
are expected to speak the same protocol but have not been tried yet: see "Does it work with my mower?" in the FAQ.

## Screenshots

<table>
<tr>
<td width="55%"><img src="docs/media/mowing.gif" alt="The mower drives across the map, the mowed lanes fill in and a percentage rides above it"></td>
<td><img src="docs/media/wifi.gif" alt="A wave from the station reveals the Wi-Fi coverage map over the garden"></td>
</tr>
<tr>
<td>A run in progress: position, mowed lanes, task percentage.</td>
<td>The Wi-Fi coverage map, behind a button.</td>
</tr>
</table>

The clips show my own dashboard card in a browser demo with simulated states and a made-up garden. The card is not in
this repository yet. Everything it shows comes from the entities and the garden data this add-on publishes.

## How it works

```mermaid
flowchart LR
    M["Dreame or MOVA mower<br>stock firmware"] -- "MQTT over TLS<br>map, uploads" --> A["Dreame Mower Local add-on"]
    A -- "MQTT discovery" --> HA["Home Assistant"]
    HA -- "commands (when allowed)" --> A
    M -. "not contacted" .-> C["Dreame cloud"]
```

1. Your DNS (or the add-on's built-in server) points the mower's broker name at your Home Assistant host.
2. The mower opens its usual MQTT connection to the add-on, which answers the way the vendor broker would.
3. The add-on publishes the mower to Home Assistant over MQTT discovery and turns allowed entity changes into mower
   commands.
4. A router rule keeps the mower off the internet, so it cannot fall back to the vendor cloud.

The protocol notes are in [docs/PROTOCOL.md](docs/PROTOCOL.md).

## Features

| Area | What you get | On the mower |
| --- | --- | --- |
| State | Battery, status, charging, firmware, Wi-Fi signal, device codes, consumables, totals | Tested |
| Garden map | Zones, no-go areas, paths, dock, Wi-Fi coverage map, `/api/garden` | Tested |
| Live run | Position, trail, task progress, mowed area, current zone | Only against a fake mower so far (no mowing in December) |
| Commands | Start, pause, find; dock, stop returning and clear error while docked | Tested. Zone, edge and spot mowing not sent yet |
| Settings | Every setting the app shows, each read back | Tested on 11/12, each changed and restored |
| Schedules | On and off, start time, whole plans with days and zones | Tested on 11/12 |
| Map edits | No-go area, spot area, maintenance point, delete | Tested, each added, read back and deleted |
| Voice | Voice packs from the add-on's own copy | Tested with the internet blocked |
| Uploads | The mower's file uploads answered locally, per-run log | Wi-Fi map tested; run detail not seen yet |
| Setup page | Certificate, ports, DNS and MQTT checks | Tested on the test install |

The full log of what was tried, how it was read back and what failed is in [docs/TESTED.md](docs/TESTED.md).
[docs/FEATURES.md](docs/FEATURES.md) lists every function of the mower with what the add-on offers and how strong
the evidence is.

## Install

[![Add the repository to your Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJustAnotherPU%2Fdreame-mower-local-ha)

Or by hand:

1. In Home Assistant, open Settings > Add-ons > Add-on store.
2. Open the menu (three dots), choose Repositories, and add `https://github.com/JustAnotherPU/dreame-mower-local-ha`.
3. Install Dreame Mower Local and start it. With no certificate it starts in setup mode, where only the setup page
   runs.
4. Open the add-on's Web UI. The setup page checks each step and says what is missing.

You need:

1. A certificate chain and key the mower accepts (see above).
2. A DNS override for the mower's broker name, or the add-on's own DNS server (option `dns`). The A1 Pro in Europe
   asks for `10000.mt.eu.iot.dreame.tech` ([addon/README.md](addon/README.md#dns)).
3. A router rule that blocks the mower's internet access but keeps its DNS working
   ([addon/README.md](addon/README.md#firewall)).
4. Home Assistant OS or Supervised, and an MQTT broker. The add-on finds the Mosquitto add-on by itself.

Step-by-step setup, DNS, relay mode and every option: [addon/README.md](addon/README.md).

## Safety

A mower has blades and moves on its own, so everything sent to it goes through one allowlist
([`mower_local/guard.py`](mower_local/guard.py)):

- With all options off, only reads, the time answer and the upload address answer get through, and the Home Assistant
  side subscribes to nothing.
- `commands`, `settings_write`, `schedule_edit` and `map_edit` each unlock one part. `settings_write` can turn off
  the child lock, the lift alarm and LiDAR obstacle avoidance.
- Stop locks the A1 Pro until someone types the PIN on the mower. Use pause or dock in automations.
- No code at all for deleting, backing up or restoring a whole map, and no writes of the PIN, the alarm or the lock
  task.
- Schedule changes keep a copy of the schedule first, and are refused while a task runs. Map edits are refused while a
  task runs.
- In relay mode, firmware updates from the vendor are dropped by default (`relay_block_ota`).

Once the mower's internet is blocked, the vendor app cannot reach it either. If the add-on stops while the mower is
mowing, the STOP button on the mower is the way to stop it.

## Known limits

- One mower and one firmware tested (A1 Pro, 4.3.6). MOVA mowers are untested.
- No firmware updates while the mower is local. Switch back to the cloud for one.
- The battery percentage can be wrong in the cold. It read 100 % on the station and 4 % a minute and a half later.
- Remaining time stays unknown, the obstacle list stays empty, and weekly statistics are passed on raw.
- The 3D map, the app's push notifications and remote access need the vendor cloud. The joystick and Wi-Fi setup
  work over Bluetooth only.

More in [addon/README.md](addon/README.md#what-does-not-work-yet) and [docs/TESTED.md](docs/TESTED.md).

## FAQ

<details>
<summary><b>Where do I get the certificate chain?</b></summary>

This project doesn't provide one or explain how to get one. The setup page tells you whether the chain you have works.
</details>

<details>
<summary><b>Why not the Dreame cloud integration?</b></summary>

It works through Dreame's cloud, so the mower depends on the vendor's servers and your internet connection. This
add-on doesn't need them.
</details>

<details>
<summary><b>Does it work with my mower?</b></summary>

The project is developed and tested on a Dreame A1 Pro (`dreame.mower.g2540d`, firmware 4.3.6). Other Dreame mowers
and MOVA mowers likely use the same protocol. Set `vendor: mova` for a MOVA mower: its broker name is assumed to be
`20000.mt.<region>.iot.mova-tech.com`, which was not measured. With `dns: on` the add-on shows the name your mower
really asks for.

Start read-only. If you try another model, please open an issue with the result, good or bad, and the model name.
</details>

<details>
<summary><b>Where is the dashboard card from the screenshots?</b></summary>

It isn't public yet. The add-on works with any Home Assistant card in the meantime, and `/api/garden` gives a card
the map in millimetres.
</details>

<details>
<summary><b>Can I still use the Dreamehome app?</b></summary>

Not while the mower is local: the app goes through the cloud. Relay mode passes the mower's session to the cloud, so
the app works again while the add-on records what it sends. To leave for good, remove the DNS override and
power-cycle the mower ([addon/README.md](addon/README.md#rollback)).
</details>

## Documentation

| File | What's in it |
| --- | --- |
| [addon/README.md](addon/README.md) | Setup, DNS, firewall, relay mode, commands over MQTT, garden data, options |
| [docs/TESTED.md](docs/TESTED.md) | What was tested on the mower, what wasn't |
| [docs/FEATURES.md](docs/FEATURES.md) | Every function of the mower, what the add-on offers and the evidence |
| [docs/PROTOCOL.md](docs/PROTOCOL.md) | What the mower sends and expects |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each version |

## Development

Python 3.12+, standard library only. 515 tests.

```
python -m venv .venv
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest -q
```

`tests/test_no_private.py` fails the build if a certificate, a private address, a MAC address or an e-mail address
gets into the tree. Issues and pull requests are welcome, especially results from other mower models.

## Credits

- [dwyschka/Dreame-local](https://github.com/dwyschka/Dreame-local) showed that Dreame devices on stock firmware can
  run against a local server.
- [antondaubert/dreame-mower](https://github.com/antondaubert/dreame-mower),
  [TA2k/ioBroker.dreame](https://github.com/TA2k/ioBroker.dreame) and
  [EvotecIT/homeassistant-dreamelawnmower](https://github.com/EvotecIT/homeassistant-dreamelawnmower) for what they
  documented about the mower's protocol. No code from them is copied here.
- Most of the plumbing (MQTT codec, broker, DNS responder, HTTP server, setup page) comes from
  [MOVA Local](https://github.com/JustAnotherPU/mova-local-ha). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licence

MIT. Not affiliated with Dreame or MOVA. Use it at your own risk.
