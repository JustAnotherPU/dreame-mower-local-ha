"""Pure helpers for the relay (no Home Assistant import, so plain pytest can test them). See docs/BLE.md."""
import asyncio
import json
import re

ADVERT_UUID = "0000fe98-0000-1000-8000-00805f9b34fb"
CHARS = range(1, 9)
NOTIFY = (1, 3, 4, 5)  # an ESP32 proxy registers at most 5 notifications per connection (GATT error -3 past it)
MAX_DATA = 600
JOY_MARK = b'"m":"r"'
KEEPALIVE = b"\xc0\x00\x01\x00\xc0"
ZERO_BODY = b'{"m":"r","d":[0,0,0,0,0]}'
ZERO_FRAME = b"\xc0" + len(ZERO_BODY).to_bytes(2, "big") + ZERO_BODY + b"\xc0"  # the one frame we may write
_HEX = re.compile(r"(?:[0-9a-fA-F]{2})+")
_KEYS = {"connect": {"connect"}, "write": {"write", "data", "response", "op"}, "read": {"read", "op"}}


def char_uuid(n: int) -> str:
    return f"{n:08x}-164c-4b74-bd43-4372ea5dba32"


def advert_matches(service_data, did) -> bool:
    """True when the fe98 service data starts with "dreamebt" + did + "-"."""
    value = (service_data or {}).get(ADVERT_UUID)
    return isinstance(value, (bytes, bytearray)) and bytes(value).startswith(f"dreamebt{did}-".encode())


def parse(line):
    """One add-on line as ("connect", bool) | ("write", n, data, response, op) | ("read", n, op), or (None, reason)."""
    try:
        msg = json.loads(line)
    except (ValueError, UnicodeDecodeError):
        return None, "not json"
    if not isinstance(msg, dict):
        return None, "not an object"
    kind = next((k for k, keys in _KEYS.items() if set(msg) == keys), None)
    if kind is None:
        return None, "unknown keys"
    if kind == "connect":
        return ("connect", msg["connect"]) if type(msg["connect"]) is bool else (None, "bad connect")
    n, op = msg[kind], msg["op"]
    if type(n) is not int or n not in CHARS:
        return None, "bad characteristic"
    if type(op) not in (int, str):
        return None, "bad op"
    if kind == "read":
        return "read", n, op
    data = msg["data"]
    if not isinstance(data, str) or len(data) > 2 * MAX_DATA or not _HEX.fullmatch(data):
        return None, "bad data"
    if type(msg["response"]) is not bool:
        return None, "bad response"
    return "write", n, bytes.fromhex(data), msg["response"], op


def joystick_after(current, n: int, data: bytes):
    """Characteristic of the last joystick frame written, or None. Only frame starts count, and the keep-alive
    (sent every 5 s beside the joystick) neither starts nor ends it. Under 4 bytes is a frame's tail (a lone C0)."""
    if data[:1] != b"\xc0" or len(data) < 4 or data == KEEPALIVE:
        return current
    return n if JOY_MARK in data else None


def chunks(data: bytes, mtu_size: int):
    """Slices that fit one write without response (ATT MTU minus 3, at least 20)."""
    size = max(20, mtu_size - 3)
    return [data[i:i + size] for i in range(0, len(data), size)]


def line(obj) -> bytes:
    return json.dumps(obj, separators=(",", ":")).encode() + b"\n"


async def handshake(host: str, port: int, token: str, timeout: float = 5):
    """Open the add-on link: hello, then welcome. Returns (reader, writer, did as str).
    Raises OSError/TimeoutError when unreachable, PermissionError when the add-on refuses the token."""
    reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    try:
        writer.write(line({"hello": token, "version": 1}))
        await writer.drain()
        raw = await asyncio.wait_for(reader.readline(), timeout)
        if not raw:
            raise PermissionError("add-on closed the link")
        msg = json.loads(raw)
        if not isinstance(msg, dict) or set(msg) != {"welcome"} or msg["welcome"] in (None, ""):
            raise PermissionError("no welcome")
        return reader, writer, str(msg["welcome"])
    except BaseException:
        writer.close()
        raise
