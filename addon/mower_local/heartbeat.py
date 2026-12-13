"""Decoder for the 1:1 heartbeat, a list of 20 byte values framed by 0xCE at both ends.

Layout, 0-based (from the cloud integration's notes for mowers; checked on the A1 Pro only while it sat docked):
  1-10  codes the mower reports right now, as a bitmask: bit n of byte 1+i is code 8*i+n (bit 79 is always set)
  11    battery percent, 0x80 set while charging
  12    low nibble: main state + 1; high nibble: a counter
  13    sub state; while the main state is 4 (mowing) the task status is TASK_STATUS[sub state - 33]
  14    bits 0-1 location, bits 2-4 docking, bit 6 leaving the station
  17    Wi-Fi signal, signed byte (dBm)
  18    cellular module signal, signed byte; 127 means no module

There is no remaining-time field in this layout: that sensor stays unknown. The fields are trusted only when byte 11
agrees with the 3:1 battery (consistent()); the recorded docked values (3:1 = 100) all do. The task status mapping is
taken from the cloud integration: only "idle" (docked) has been seen on this mower.
"""
from dataclasses import dataclass

# Firmware builds on which consistent() was seen true on a real mower: the offsets above are proved there, so the
# heartbeat is trusted while 3:1 is still unknown (relay mode reads nothing; after a restart 3:1 waits for a push).
# 4.3.6_0623: A1 Pro, RECORDED in tests/test_heartbeat.py and the task sensor live on 10 Dec.
CHECKED = frozenset({"4.3.6_0623"})

LENGTH = 20
FRAME = 0xCE
MOWING = 4  # main state while a task runs
TASK_BASE = 33
TASK_STATUS = ("idle", "starting", "mowing", "paused", "finished", "failed", "exit", "returning_to_dock")
LOCATION = ("idle", "relocating", "locating_failed", "located")
DOCKING = ("in_station", "out_of_station", "pause_docking", "finish_docking", "docking_failed", "docking_in_base")


@dataclass(frozen=True)
class Heartbeat:
    battery: int
    charging: bool
    main_state: int
    task: str | None  # None: a sub state outside the table
    location: str
    docking: str | None
    wifi_dbm: int | None
    pin_locked: bool = False  # byte 14 bit 5: the PIN lock is on (vendor plugin's parseRobotState)
    camera_on: bool = False  # byte 14 bit 7: camera models, the camera is open
    lte: int | None = None  # byte 18 as a signed byte: 127 no 4G module, 126 present but not usable, < 0 signal


def decode(value):
    """A Heartbeat from a 1:1 value, or None when it is not a 20-item list of bytes framed by 0xCE."""
    if not (isinstance(value, list) and len(value) == LENGTH
            and all(type(b) is int and 0 <= b <= 255 for b in value)
            and value[0] == FRAME and value[-1] == FRAME):
        return None
    main = (value[12] & 0x0F) - 1
    sub = value[13] - TASK_BASE
    task = (TASK_STATUS[sub] if 0 <= sub < len(TASK_STATUS) else None) if main == MOWING else "idle"
    dock = (value[14] >> 2) & 0x07
    return Heartbeat(battery=value[11] & 0x7F, charging=bool(value[11] & 0x80), main_state=main, task=task,
                     location=LOCATION[value[14] & 0x03], docking=DOCKING[dock] if dock < len(DOCKING) else None,
                     wifi_dbm=value[17] - 256 if value[17] > 128 else None, pin_locked=bool(value[14] & 0x20),
                     camera_on=bool(value[14] & 0x80), lte=value[18] - 256 if value[18] > 127 else value[18])


def consistent(hb, battery_percent):
    """True when the heartbeat's battery equals the 3:1 battery: the evidence that the offsets fit this firmware."""
    return hb is not None and type(battery_percent) is int and 0 < battery_percent == hb.battery  # 0 == 0 proves nothing
