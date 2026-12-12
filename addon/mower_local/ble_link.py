"""The add-on's half of the Bluetooth link (docs/BLE.md): a loopback TCP server the companion integration connects
to. Every request is checked by guard.check_ble and framed here; the integration only moves the bytes."""
import asyncio
import hmac
import json
import logging

from . import ble
from .guard import Denied, check_ble

log = logging.getLogger(__name__)

HELLO_TIMEOUT = 5.0
LINK_TIMEOUT = 20.0  # s to wait for the integration to reach the mower
REPLY_TIMEOUT = 15.0  # the app waits 3 to 5 s next to the mower; a far proxy took ~10 s (measured 12 Dec)
DEAD_MAN_S = 0.3  # a joystick frame not followed by another within this is followed by the zero frame
READS_MAX = 8
POLL_S = 0.25
IDLE_S = 60.0  # let the mower go after this long without a request (proxy slots are few; the phone may want it)
LINE_MAX = 4096


class LinkDown(Exception):
    pass


class BleLink:
    def __init__(self, token, did, opened, relay=False):
        self._token = token.encode()
        self._did = did  # () -> the mower's DID or None
        self.opened, self.relay = frozenset(opened), relay
        self._writer = None
        self.up, self.mtu, self.why = False, ble.MTU_DEFAULT, None
        self._up_event = asyncio.Event()
        self._seq = ble.Sequencer()
        self._futures = {}  # q -> future of the reply
        self._reads = {}  # op -> (characteristic, future of the value)
        self._ops = 0
        self._busy = set()  # pool characteristics with a request in flight
        self._last_use = 0.0
        self.notify = frozenset()  # characteristics that notify; on the others the add-on reads after a write
        self._wanted = False  # a connect was asked: a "link up" without one is ignored
        self._dead_man = None  # timer handle that sends the zero joystick frame
        self._tasks = set()
        self.server = None

    async def start(self, port, host="127.0.0.1"):
        self.server = await asyncio.start_server(self._client, host, port, limit=LINE_MAX * 2)
        self._spawn(self._housekeeping())

    def _spawn(self, coro):
        t = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)

    # ------------------------------------------------------------ the integration's connection

    async def _client(self, reader, writer):
        try:
            hello = json.loads(await asyncio.wait_for(reader.readline(), HELLO_TIMEOUT))
            token = hello.get("hello") if isinstance(hello, dict) else None
            if not isinstance(token, str) or not hmac.compare_digest(token.encode(), self._token):
                log.warning("Bluetooth link: a client gave a wrong token; closed")
                writer.close()
                return
        except (ValueError, TimeoutError, ConnectionError):  # ValueError: not JSON, or a line over the limit
            writer.close()
            return
        if self._writer is not None:  # one integration at a time: the newer one wins
            self._writer.close()
        self._writer = writer
        self._set_up(False, "integration connected")
        self._send({"welcome": self._did()})
        log.info("Bluetooth link: integration connected")
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break
                try:
                    self._on_message(json.loads(line))
                except (ValueError, TypeError, KeyError) as e:
                    log.debug("Bluetooth link: message dropped (%s)", type(e).__name__)
        except (ConnectionError, ValueError):  # ValueError: a line over the limit
            writer.close()
        finally:
            if self._writer is writer:
                self._writer = None
                self._set_up(False, "integration gone")
                log.info("Bluetooth link: integration disconnected")

    def _send(self, msg):
        if self._writer is None:
            raise LinkDown("no integration connected")
        self._writer.write(json.dumps(msg, separators=(",", ":")).encode() + b"\n")

    def _set_up(self, up, why=None):
        self.up, self.why = up, None if up else why
        (self._up_event.set if up else self._up_event.clear)()
        if not up:
            if self._dead_man is not None:
                self._dead_man.cancel()
                self._dead_man = None
            for f in list(self._futures.values()) + [f for _, f in self._reads.values()]:
                if not f.done():
                    f.set_exception(LinkDown(why or "link down"))
            self._busy.clear()

    def _on_message(self, msg):
        if not isinstance(msg, dict):
            return
        if msg.get("link") == "up":
            if not self._wanted:
                return
            mtu = msg.get("mtu")
            self.mtu = mtu - 3 if type(mtu) is int and 23 <= mtu <= 517 else ble.MTU_DEFAULT
            notify = msg.get("notify", (ble.HEARTBEAT,) + ble.POOL)
            self.notify = frozenset(n for n in notify if type(n) is int) if isinstance(notify, list | tuple) \
                else frozenset()
            self._set_up(True)
        elif msg.get("link") == "down":
            self._set_up(False, str(msg.get("why"))[:80])
        elif "notify" in msg:
            self._on_value(msg["notify"], bytes.fromhex(msg["data"]))
        elif "read" in msg:
            for op, (n, fut) in list(self._reads.items()):
                if n == msg["read"] and not fut.done():
                    fut.set_result(bytes.fromhex(msg["data"]))
                    del self._reads[op]
                    break
        elif "error" in msg:
            op = msg.get("op")
            if op in self._reads and not self._reads[op][1].done():
                self._reads.pop(op)[1].set_exception(LinkDown("read failed"))
            log.info("Bluetooth link: an operation failed on the mower side")

    def _on_value(self, n, value):
        kind, msg = ble.classify(value)
        if kind == "read" and n in ble.POOL:
            self._spawn(self._read_reply(n))
        elif kind == "reply":
            fut = self._futures.get(msg["q"])
            if fut is not None and not fut.done():
                fut.set_result(msg)

    async def _read_reply(self, n):
        try:
            self._on_value(n, await self._read(n))
        except (LinkDown, TimeoutError):
            pass

    async def _read(self, n):
        if len(self._reads) >= READS_MAX:
            raise LinkDown("too many reads pending")
        self._ops += 1
        op = self._ops
        fut = asyncio.get_running_loop().create_future()
        self._reads[op] = (n, fut)
        try:
            self._send({"read": n, "op": op})
            return await asyncio.wait_for(fut, REPLY_TIMEOUT)
        finally:
            self._reads.pop(op, None)

    def _write(self, n, raw, response):
        for part in ble.chunks(raw, max(20, min(self.mtu, 512))):
            self._ops += 1
            self._send({"write": n, "data": part.hex(), "response": response, "op": self._ops})

    # ------------------------------------------------------------ requests

    async def _ensure_up(self):
        if self.up:
            return
        self._wanted = True
        self._send({"connect": True})
        try:
            await asyncio.wait_for(self._up_event.wait(), LINK_TIMEOUT)
        except TimeoutError:
            raise LinkDown(self.why or "the mower was not reached over Bluetooth") from None

    async def request(self, item):
        """One checked request over Bluetooth: (r, d) of the reply; None for a joystick frame (no reply)."""
        safe = check_ble(item, self.opened, relay=self.relay)  # raises Denied before anything else
        self._last_use = asyncio.get_running_loop().time()
        if safe["m"] == "r":
            if not self.up:  # never connect for a steering frame: it would leave seconds late
                raise LinkDown("joystick: the Bluetooth link is not up")
            self._joy(safe["d"])
            return None
        await self._ensure_up()
        free = sorted((n for n in ble.POOL[:3] if n not in self._busy),  # the integration listens on 3 to 5 only
                      key=lambda n: n not in self.notify)  # channels that notify first
        if not free:
            raise LinkDown("every Bluetooth channel is busy")
        n, q = free[0], self._seq.take()
        fut = self._futures[q] = asyncio.get_running_loop().create_future()
        self._busy.add(n)
        try:
            self._write(n, ble.request(safe, q), True)
            if n not in self.notify:
                self._spawn(self._poll(n, fut))
            msg = await asyncio.wait_for(fut, REPLY_TIMEOUT)
        finally:
            self._busy.discard(n)
            self._futures.pop(q, None)
            self._seq.done(q)
        d = msg.get("d")
        if isinstance(d, str) and d[:1] in "{[":
            try:
                d = json.loads(d)
            except ValueError:
                pass
        return msg.get("r"), d

    async def _poll(self, n, fut):
        """No notifications on n: read it until the reply with our q is there (or the request ends)."""
        while not fut.done():
            await asyncio.sleep(POLL_S)
            try:
                self._on_value(n, await self._read(n))
            except (LinkDown, TimeoutError):
                return

    def _joy(self, d):
        if self._dead_man is not None:
            self._dead_man.cancel()
            self._dead_man = None
        self._write(ble.POOL[0], ble.frame(json.dumps({"m": "r", "d": d}, separators=(",", ":")).encode()), False)
        if any(d[:4]):  # dead man: no next frame within DEAD_MAN_S, the mower gets the zero frame
            self._dead_man = asyncio.get_running_loop().call_later(DEAD_MAN_S, self._stop_joy)

    def _stop_joy(self):
        self._dead_man = None
        try:
            if self.up:
                self._joy([0, 0, 0, 0, 0])
        except LinkDown:
            pass

    async def _housekeeping(self):
        """The keep-alive while the link is up, and letting the mower go when idle."""
        while True:
            await asyncio.sleep(ble.KEEPALIVE_S)
            if not self.up or self._writer is None:
                continue
            try:
                if asyncio.get_running_loop().time() - self._last_use > IDLE_S:
                    self._wanted = False
                    self._send({"connect": False})
                    self._set_up(False, "idle")
                else:
                    self._write(ble.HEARTBEAT, ble.KEEPALIVE, False)
            except LinkDown:
                pass


__all__ = ["BleLink", "LinkDown", "Denied"]
