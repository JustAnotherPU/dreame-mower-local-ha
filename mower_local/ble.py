"""The mower's Bluetooth LE framing, as the vendor app uses it (read from its plugin, 12 Dec; see docs/PROTOCOL.md).

Pure functions only: no Bluetooth stack here. The companion integration moves bytes; everything it sends was built,
and checked by the guard, in the add-on.

One service, eight characteristics. 1 carries the 20-byte heartbeat (the same CE...CE frame as property 1:1) and the
app's keep-alive; 2 carries pose frames; 3 to 8 are a pool, one request in flight on each. A request is UTF-8 JSON
with a sequence number "q", framed as C0, a big-endian 16-bit length, the JSON, C0. There is no checksum and no
encryption. A reply is {"m": "r", "q", "r", "d"} and arrives whole: in one notification, or the characteristic
notifies a single 0x00 and the reply is read from it.
"""
import json

SUFFIX = "-164c-4b74-bd43-4372ea5dba32"
SERVICE = "00000004" + SUFFIX
HEARTBEAT, POSE = 1, 2
POOL = (3, 4, 5, 6, 7, 8)
ADVERT_SERVICE = "0000fe98-0000-1000-8000-00805f9b34fb"  # service data "dreamebt<did>-<mac>" (seen 12 Dec)
KEEPALIVE_S = 5
MTU_DEFAULT = 64
SEQ_MOD = 10000
END = 0xC0


def characteristic(n):
    """UUID of characteristic n (1..8)."""
    if n not in (HEARTBEAT, POSE) + POOL:
        raise ValueError("no such characteristic")
    return f"{n:08x}" + SUFFIX


def frame(data):
    """C0, length (16-bit big-endian), data, C0."""
    data = bytes(data)
    if len(data) > 0xFFFF:
        raise ValueError("frame too long")
    return bytes([END]) + len(data).to_bytes(2, "big") + data + bytes([END])


def unframe(raw):
    """The data inside one frame, or ValueError."""
    raw = bytes(raw)
    if len(raw) < 4 or raw[0] != END or raw[-1] != END or int.from_bytes(raw[1:3], "big") != len(raw) - 4:
        raise ValueError("not a frame")
    return raw[3:-1]


KEEPALIVE = frame(b"\x00")  # written to the heartbeat characteristic every KEEPALIVE_S, without response


def chunks(raw, mtu=MTU_DEFAULT):
    """Raw slices of at most mtu bytes; the frame header is the only thing that joins them again."""
    if not 20 <= mtu <= 515:
        raise ValueError("mtu out of range")
    return [raw[i:i + mtu] for i in range(0, len(raw), mtu)]


def request(item, q):
    """Frame for one checked request item (a 2:50 "in" item: {"m", "t" or "o", ...}) with sequence number q."""
    if not isinstance(item, dict) or "q" in item or not 0 <= q < SEQ_MOD:
        raise ValueError("bad request")
    return frame(json.dumps({**item, "q": q}, separators=(",", ":")).encode())


def classify(value):
    """What one notification or read value is: ("read", None) a lone 0x00, read the characteristic for the reply;
    ("reply", dict) an answer with "q"; ("push", dict) JSON the mower sent unasked; ("binary", bytes) heartbeat or
    pose; ("bad", None) anything unreadable."""
    value = bytes(value)
    if value == b"\x00":
        return "read", None
    if value[:1] == bytes([END]):
        try:
            value = unframe(value)
        except ValueError:
            return "bad", None
    if value[:1] == b"{":
        try:
            msg = json.loads(value.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return "bad", None
        if not isinstance(msg, dict):
            return "bad", None
        return ("reply", msg) if msg.get("m") == "r" and type(msg.get("q")) is int else ("push", msg)
    return ("binary", value) if value else ("bad", None)


def advert_matches(service_data, did):
    """True when an advert's service data (uuid -> bytes) names this mower: "dreamebt" + DID + "-"."""
    want = f"dreamebt{did}-".encode()
    return any(isinstance(v, (bytes, bytearray)) and bytes(v).startswith(want) for v in (service_data or {}).values())


class Sequencer:
    """Sequence numbers as the app gives them (0..9999, wrapping), and the requests waiting for their reply."""

    def __init__(self):
        self.next, self.waiting = 0, {}

    def take(self):
        for _ in range(SEQ_MOD):
            q, self.next = self.next, (self.next + 1) % SEQ_MOD
            if q not in self.waiting:
                self.waiting[q] = None
                return q
        raise RuntimeError("every sequence number is waiting")

    def answer(self, msg):
        """Store a reply; False when nobody waits for its q (late or foreign)."""
        q = msg.get("q")
        if q not in self.waiting:
            return False
        self.waiting[q] = msg
        return True

    def done(self, q):
        """The reply for q (None if none came) and q freed."""
        return self.waiting.pop(q, None)
