# Third-party notices

## Protocol references (no code copied)

The mower's protocol (property ids, 2:50 keys, task opcodes, device codes, record layouts) was learned by reading the
projects below and by measuring one A1 Pro. No code, table or text from them is in this repository; `codes.py` and
the entity names use this project's own wording. The 0.4.0 formats (battery levels, rain override, language,
schedule start time) and the anti-theft read-back come from the same projects and from antondaubert/dreame-mower
issue #198.

- antondaubert/dreame-mower (Home Assistant cloud integration), MIT licence.
- TA2k/ioBroker.dreame, `docs/mower-protocol.md`, MIT licence.
- EvotecIT/homeassistant-dreamelawnmower, MIT licence.
- andiwirz/com.mova-dreame.mower (Homey app): no licence file found; read for facts only.
- dwyschka/Dreame-local: no licence file found. Its README says where a certificate chain the mower accepts can
  come from. No certificate or key from it is included here.

## MOVA Local

Source: https://github.com/JustAnotherPU/mova-local-ha, commit b7eebcf ("Docs: block the robot's traffic but keep
its DNS working", version 0.3.13). Licence: MIT (text below). Same author as this project.

Copied with only the package name changed:

- `mower_local/mqtt_codec.py`
- `mower_local/broker.py`
- `mower_local/httpd.py`
- `tests/test_mqtt_codec.py`, `tests/test_broker.py`
- `mower_local/ui/setup.css`

Copied and changed:

- `mower_local/dnsd.py` (the private-range table written as numbers), `tests/test_dnsd.py`
- `mower_local/preflight.py` and `tests/test_preflight.py` (hub, TLS-PSK and video checks removed, mower ports)
- `mower_local/store.py`, `mower_local/config.py`, `mower_local/onboard.py`, `mower_local/web.py` (trimmed
  to what the mower add-on needs)
- `mower_local/supervisor.py` (the HTTP helper from `mova_local/say.py`)
- `mower_local/ui/setup.py`, `mower_local/ui/setup.html`, `mower_local/ui/setup.js` (setup page without the
  licence and camera sections)
- `mower_local/__main__.py` (helpers: Supervisor MQTT service, network info, broker stats, MQTT probe, restart)
- `tests/conftest.py`, `tests/test_addon_packaging.py`, `tools/pack_addon.sh` (from `tools/release.sh`)
- `addon/Dockerfile`, `addon/build.yaml`, `addon/config.yaml` (structure)

None of the files above derive from the Tasshack dreame-vacuum files listed in MOVA Local's own notices.

The mower protocol facts in `mower_local/tables.py` and `docs/PROTOCOL.md` were measured on a mower. No code of
any mower integration was copied.

Licence text (verbatim):

```
MIT License

Copyright (c) 2026 JustAnotherPU

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
