# Bluetooth link

The vendor app talks to the mower over Bluetooth LE as well as over its cloud. Some commands go over Bluetooth only:
remote control and the joystick, the Wi-Fi change, and the mapping steps. Home Assistant reaches Bluetooth through
its own adapters and ESPHome Bluetooth proxies, which an add-on can not use. So the link has two halves:

- The add-on (`mower_local/ble.py`, `mower_local/ble_link.py`) builds every frame, checks it with the same guard
  as the MQTT path (`guard.check_ble`), and keeps the sequence numbers and the keep-alive.
- The companion integration (`custom_components/mower_local_ble`) only moves bytes between the add-on and the
  mower, through Home Assistant's Bluetooth stack. It has no service, entity or topic that takes a frame.

Status (12 Dec, A1 Pro, firmware 4.3.6): reads work over this link, through an ESPHome proxy at about -80 dBm.
`CFG` came back with status 0 and the same 24 keys as over Wi-Fi; `DEV` and `PIN` answered status 0, `MISTA` -1.
A reply took 2 to 10 s through that proxy. The proxy (an ESP32 that also drives a display) refused most
notification registrations with ESPHome's `GATT_ERR_NO_MEMORY` (-2) or -3, so the add-on reads the characteristic
after each write when no notification is on. The mower asked for no pairing. No task, write or joystick frame
has been sent over Bluetooth.

## The mower's side (from the vendor plugin)

- Advert: service data on `0000fe98-0000-1000-8000-00805f9b34fb` starting `dreamebt<DID>-`.
- Service `00000004-164c-4b74-bd43-4372ea5dba32`; characteristics `0000000N-164c-4b74-bd43-4372ea5dba32`, N = 1..8.
  1: the 20-byte heartbeat (the CE...CE frame of property 1:1) and the app's keep-alive `C0 00 01 00 C0`, written
  without response every 5 s. 2: pose frames. 3 to 8: a pool, one request in flight on each.
- Frame: `C0`, length (16-bit big-endian), UTF-8 JSON, `C0`. No checksum, no encryption, no app-level login.
- A request is a 2:50 item (`{"m": "g" | "s" | "a", ...}`) with `"q"`, a sequence number 0..9999. The reply is
  `{"m": "r", "q", "r", "d"}`; `r` -4 means the PIN lock is on. A reply arrives in one notification, or the
  characteristic notifies a single `00` and the reply is read from it.
- Joystick: `{"m": "r", "d": [v_lo, v_hi, w_lo, w_hi, cut]}`, v and w signed 16-bit little-endian (the app sends
  up to about ±80 and ±36), every ~10 ms while the stick is off centre, one zero frame on release, no `q`, written
  without response. Remote control starts with task 2 and the blade settings (task 15), and ends with task 3.
- Whether the firmware asks for Bluetooth pairing is not known.

## Between the add-on and the integration

An ESP32 Bluetooth proxy registers at most 5 notifications per connection (GATT error -3 past that), so the
integration listens on characteristics 1, 3, 4 and 5 only, and the add-on sends requests on 3, 4 and 5.

One TCP connection to the add-on on `127.0.0.1:<ble_port>` (the add-on runs on the host network), one JSON object
per line, UTF-8. The add-on accepts one integration at a time.

Integration to add-on:

| Message | Meaning |
|---|---|
| `{"hello": token, "version": 1}` | first line; the token is the add-on's `ble_token` option (12 characters or more). A wrong token closes the connection |
| `{"link": "up", "mtu": n}` | connected to the mower, notifications on for characteristics 1 to 8 |
| `{"link": "down", "why": text}` | not connected (out of range, refused, proxy busy) |
| `{"notify": n, "data": hex}` | characteristic n notified |
| `{"read": n, "data": hex}` | the value of a read the add-on asked for |
| `{"error": text, "op": id}` | a write or read failed |

Add-on to integration:

| Message | Meaning |
|---|---|
| `{"welcome": did}` | the token was right; did names the mower (the integration matches it in the advert) |
| `{"connect": true}` / `{"connect": false}` | connect to the mower, or let it go |
| `{"write": n, "data": hex, "response": bool, "op": id}` | write the bytes (already chunked to the MTU) |
| `{"read": n, "op": id}` | read characteristic n |

Joystick frames are sent only while the link is up (they never start a connection), and the add-on itself writes the
zero frame when no new frame follows within 300 ms. The integration never builds a frame and never writes anything the add-on did not send, with one exception: when the
TCP connection drops while the joystick is in use, it writes the zero joystick frame once and lets the mower go.

## Options

Off by default, each on top of the option its commands already need: `ble` (the link at all, reads over
Bluetooth), `wifi_setup` (task 14: add, switch or delete a network; the password is never logged or stored),
`remote_control` (tasks 2, 3, 15 and joystick frames). The mapping steps (202, 203, 211-213, 226-230, 232, 255)
need `map_manage`.
