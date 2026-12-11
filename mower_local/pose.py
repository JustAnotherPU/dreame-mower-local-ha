"""Where the mower stands and how far its task got: the 1:4 push, the MPOS read and the DOCK read.

Everything comes out in the map's frame: millimetres, y up, angles in degrees. The mower counts positions in
centimetres (x10 here), as its map document does.

1:4 (from the cloud integration's notes; not seen on this mower yet, which pushes 1:4 only while it drives):
  33 bytes  0xCE, pose 6, trail 15, task 10, 0xCE
  44 bytes  0xCE, pose 6, trail 15, task 10, trail 11, 0xCE
  22 bytes  0xCE, pose 6, trail 15
  13 or 8   0xCE, pose 6, ... (pose only)
  11 or 22  task 10, 0xCE, ... (no leading 0xCE: task only)
  pose: x is a signed 20-bit value in bytes 0-1 and the low nibble of byte 2, y one in the high nibble of byte 2 and
        bytes 3-4; byte 5 is the heading in 1/255 of a turn
  task: byte 0 zone id, byte 1 task id, bytes 2-3 percent x100, bytes 4-6 zone area and 7-9 mowed area in
        1/100 m2, all little-endian
The trail is not decoded.
"""
FRAME = 0xCE
SCALE = 10  # cm -> mm


def _signed20(v):
    return v - (1 << 20) if v & (1 << 19) else v


def _pose(b):
    x = _signed20(b[0] | b[1] << 8 | (b[2] & 0x0F) << 16)
    y = _signed20(b[2] >> 4 | b[3] << 4 | b[4] << 12)
    return {"x": x * SCALE, "y": y * SCALE, "a": round(b[5] * 360 / 255, 1)}


def _le(b):
    return sum(v << 8 * i for i, v in enumerate(b))


def _task(b):
    return {"zone": b[0], "task_id": b[1], "progress": min(100.0, _le(b[2:4]) / 100),
            "zone_area_m2": _le(b[4:7]) / 100, "mowed_m2": _le(b[7:10]) / 100}


def decode(value):
    """(position or None, task or None) from a 1:4 value; (None, None) for anything else."""
    if not (isinstance(value, list) and len(value) >= 8 and all(type(b) is int and 0 <= b <= 255 for b in value)
            and value[-1] == FRAME):
        return None, None
    if value[0] != FRAME:
        return None, _task(value[0:10]) if len(value) >= 11 else None
    position = _pose(value[1:7])
    return position, _task(value[22:32]) if len(value) in (33, 44) else None


def from_mpos(d):
    """Position from an MPOS read, or None. A mower that does not know where it is answers zeros (seen docked)."""
    if not isinstance(d, dict) or not all(type(d.get(k)) is int for k in ("x", "y", "yaw")) \
            or d["x"] == d["y"] == d["yaw"] == 0:
        return None
    return {"x": d["x"] * SCALE, "y": d["y"] * SCALE, "a": round(d["yaw"] * 360 / 255, 1)}


def from_dock(d):
    """The station from a DOCK read, or None. Its yaw counts tenths of a degree."""
    dock = d.get("dock") if isinstance(d, dict) else None
    if not isinstance(dock, dict) or not all(type(dock.get(k)) is int for k in ("x", "y", "yaw")):
        return None
    return {"x": dock["x"] * SCALE, "y": dock["y"] * SCALE, "a": dock["yaw"] / 10}


BREAK = (1 << 19) - 1  # a point with both values at the top of the 20-bit range marks a lift between two lanes


def trail(track):
    """Points of one MITRC page (base64, 5 bytes each, packed like the 1:4 pose) in mm, None for a break; or None
    when the page is not one. shortcut: the break marker is inferred from the 1:4 stream's sentinel, not seen yet."""
    import base64
    import binascii
    if not isinstance(track, str) or len(track) > 4096:
        return None
    try:
        raw = base64.b64decode(track, validate=True)
    except (binascii.Error, ValueError):
        return None
    out = []
    for i in range(0, len(raw) - len(raw) % 5, 5):
        b = raw[i:i + 5]
        x = b[0] | b[1] << 8 | (b[2] & 0x0F) << 16
        y = b[2] >> 4 | b[3] << 4 | b[4] << 12
        out.append(None if x == y == BREAK else [_signed20(x) * SCALE, _signed20(y) * SCALE])
    return out
