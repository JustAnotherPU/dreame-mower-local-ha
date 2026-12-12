"""Dreame Mower Local Bluetooth: moves bytes between the add-on and the mower. It never builds a frame (one exception:
the zero joystick frame when the add-on link drops mid-joystick). See docs/BLE.md."""
import asyncio
import contextlib
import logging
from functools import partial

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN
from homeassistant.core import HomeAssistant

from .relay_core import ZERO_FRAME, advert_matches, char_uuid, chunks, handshake, joystick_after, line, parse, CHARS, NOTIFY

DOMAIN = "mower_local_ble"
LOG = logging.getLogger(__name__)
BLE_ERRORS = (BleakError, TimeoutError, OSError, EOFError)


class Relay:
    def __init__(self, hass: HomeAssistant, data: dict) -> None:
        self.hass, self.data, self.did = hass, data, data["did"]
        self.writer = self.client = self.joy = None
        self.task = None

    def send(self, obj) -> None:
        if self.writer is not None and not self.writer.is_closing():
            self.writer.write(line(obj))

    async def run(self) -> None:
        delay = 1
        while True:
            try:
                reader, self.writer, did = await handshake(
                    self.data[CONF_HOST], self.data[CONF_PORT], self.data[CONF_TOKEN])
                if did != self.did:
                    raise PermissionError("add-on serves another mower")
                LOG.info("add-on link up")
                delay = 1
                while raw := await reader.readline():
                    await self.handle(raw)
                LOG.info("add-on closed the link")
            except (OSError, TimeoutError, ValueError) as err:  # PermissionError is an OSError
                LOG.debug("add-on link failed: %s", type(err).__name__)
            except Exception:  # noqa: BLE001 - the relay must outlive any bug; traceback holds no data bytes
                LOG.exception("relay error")
            finally:
                try:
                    await self.add_on_gone()
                except Exception:  # noqa: BLE001
                    LOG.exception("teardown error")
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)

    async def handle(self, raw: bytes) -> None:
        msg = parse(raw)
        if msg[0] is None:
            LOG.debug("ignored a line (%d bytes): %s", len(raw), msg[1])
        elif msg[0] == "connect":
            if msg[1]:
                await self.connect()
            else:
                await self.disconnect()
                self.send({"link": "down", "why": "asked"})
        elif self.client is None:
            self.send({"error": "not connected", "op": msg[-1]})
        elif msg[0] == "write":
            _, n, data, response, op = msg
            LOG.debug("write %d: %d bytes, response=%s", n, len(data), response)
            self.joy = joystick_after(self.joy, n, data)
            try:
                await self.client.write_gatt_char(char_uuid(n), data, response=response)
            except BLE_ERRORS as err:
                self.send({"error": type(err).__name__, "op": op})
        else:
            _, n, op = msg
            try:
                value = await self.client.read_gatt_char(char_uuid(n))
            except BLE_ERRORS as err:
                self.send({"error": type(err).__name__, "op": op})
            else:
                LOG.debug("read %d: %d bytes", n, len(value))
                self.send({"read": n, "data": bytes(value).hex()})

    async def connect(self) -> None:
        if self.client is not None and self.client.is_connected:
            self.send({"link": "up", "mtu": self.client.mtu_size})
            return
        await self.disconnect()  # a stale client, if any
        info = next((i for i in bluetooth.async_discovered_service_info(self.hass, connectable=True)
                     if advert_matches(i.service_data, self.did)), None)
        device = info and bluetooth.async_ble_device_from_address(self.hass, info.address, connectable=True)
        if not device:
            self.send({"link": "down", "why": "not seen"})
            return
        client, step = None, "connect"
        try:
            client = await establish_connection(BleakClientWithServiceCache, device, info.name or self.did,
                                                disconnected_callback=self.lost, max_attempts=3)
            step = "services"
            chars = {n: client.services.get_characteristic(char_uuid(n)) for n in CHARS}
            LOG.debug("mower characteristics: %s",
                      {n: (c.handle, sorted(c.properties)) if c else None for n, c in chars.items()})
            notifying = []
            for n in NOTIFY:
                c = chars[n]
                if c is None or not set(c.properties) & {"notify", "indicate"}:
                    continue
                try:
                    await client.start_notify(c, partial(self.notified, n))
                    notifying.append(n)
                except BleakError as err:  # some proxies refuse; the add-on then reads after each write
                    LOG.debug("notify %d refused: %s", n, str(err)[:160])
            step = "check"
            if not client.is_connected:
                raise BleakError("disconnected during setup")
        except BaseException as err:  # cancel (unload) included: never leave a half-made link behind
            LOG.debug("mower connect failed at %s: %s %s", step, type(err).__name__, str(err)[:160])
            if client is not None:
                with contextlib.suppress(*BLE_ERRORS):
                    await client.disconnect()
            if not isinstance(err, BLE_ERRORS):
                raise
            self.send({"link": "down", "why": type(err).__name__})
            return
        self.client, self.joy = client, None
        LOG.info("mower link up, mtu %s, notifications on %s", client.mtu_size, notifying)
        self.send({"link": "up", "mtu": client.mtu_size, "notify": notifying})

    def notified(self, n: int, _char, data: bytearray) -> None:
        self.send({"notify": n, "data": bytes(data).hex()})

    def lost(self, client) -> None:
        if client is self.client:
            self.client = self.joy = None
            LOG.info("mower link lost")
            self.send({"link": "down", "why": "lost"})

    async def disconnect(self) -> None:
        client, self.client, self.joy = self.client, None, None  # cleared first, so lost() stays quiet
        if client is not None:
            with contextlib.suppress(*BLE_ERRORS):
                await client.disconnect()
            LOG.info("mower link down")

    async def add_on_gone(self) -> None:
        """The add-on link dropped (or the entry unloads): stop the joystick if it was in use, let the mower go."""
        if self.writer is not None:
            self.writer.close()
            self.writer = None
        client, joy = self.client, self.joy  # lost() may clear them between chunks
        if client is not None and joy is not None:
            try:
                for part in chunks(ZERO_FRAME, client.mtu_size):
                    await client.write_gatt_char(char_uuid(joy), part, response=False)
                LOG.warning("add-on link dropped during joystick use: zero frame written")
            except BLE_ERRORS as err:
                LOG.warning("zero joystick frame failed: %s", type(err).__name__)
        await self.disconnect()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    relay = entry.runtime_data = Relay(hass, dict(entry.data))
    relay.task = entry.async_create_background_task(hass, relay.run(), f"{DOMAIN} relay")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    relay: Relay = entry.runtime_data
    relay.task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await relay.task
    await relay.disconnect()
    return True
