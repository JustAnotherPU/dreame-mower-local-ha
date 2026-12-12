"""Add-on options as a frozen dataclass. Trimmed from mova-local (see THIRD_PARTY_NOTICES.md)."""
import dataclasses
import ipaddress
import json
import re
from dataclasses import dataclass, field

_REQUIRED = object()
_TOPIC_UNSAFE = re.compile(r"[/+#\x00]")
_DID = re.compile(r"-?[0-9]{1,20}")  # a DID can be negative
# vendor -> (API domain, robot shard, discovery manufacturer). The robot broker name is <shard>.mt.<region>.<domain>.
# Not measured on a mower: these are the names the vendors' vacuums use. The built-in DNS log (seen()) shows the name a
# mower really asks for; set your own DNS to that name if it differs.
VENDORS = {"dreame": ("iot.dreame.tech", "10000", "Dreame"),
           "mova": ("iot.mova-tech.com", "20000", "MOVA")}


class ConfigError(ValueError):
    pass


def _opt(kind, default=_REQUIRED, secret=False):
    # kind: "str" (non-empty), "str?" (may be empty), "port", "bool", or a tuple of choices.
    kw = {"metadata": {"kind": kind, "required": default is _REQUIRED}, "repr": not secret}
    return field(**kw) if default is _REQUIRED else field(default=default, **kw)


@dataclass(frozen=True)
class Config:
    advertise_host: str = _opt("str?", "")  # empty: found from the Supervisor or the default route
    bind_host: str = _opt("str?", "")  # "" = advertise_host; set when this host does not own advertise_host
    tls_cert_file: str = _opt("str?", "")  # empty (and none uploaded on the setup page): setup mode
    tls_key_file: str = _opt("str?", "")
    device_id: str = _opt("str?", "")  # empty: learned from the mower's first CONNECT
    device_model: str = _opt("str", "dreame.mower.g2540d")
    region: str = _opt("str", "eu")
    vendor: str = _opt(tuple(VENDORS), "dreame")
    device_name: str = _opt("str", "Dreame Mower")
    device_ip: str = _opt("str?", "")  # set: only this address; empty: pinned from the first session; any: pin again
    broker_port: int = _opt("port", 19973)
    web_port: int = _opt("port", 8098)
    voice_port: int = _opt("port", 19977)  # voice packs to the mower over HTTP (voice.py); outside setup mode
    mqtt_host: str = _opt("str?", "")  # empty: Home Assistant's broker from the Supervisor, if any
    mqtt_port: int = _opt("port", 1883)
    mqtt_username: str = _opt("str?", "")
    mqtt_password: str = _opt("str?", "", secret=True)
    discovery_prefix: str = _opt("str", "homeassistant")
    dns: str = _opt(("off", "on"), "off")
    # Both off by default. Only `is True` opens anything (guard.py, discovery.subscriptions).
    commands: bool = _opt("bool", False)
    settings_write: bool = _opt("bool", False)
    schedule_edit: bool = _opt("bool", False)  # with settings_write: change the start time of a schedule task
    map_edit: bool = _opt("bool", False)  # no-go, spot and zone edits, map rename: changes the mower's map
    security: bool = _opt("bool", False)  # PIN (with settings_write) and the lock task
    map_manage: bool = _opt("bool", False)  # map delete, clear, backup, restore, learning and building steps
    camera: bool = _opt("bool", False)  # camera models: patrol, video, photos, person detection, AI obstacles
    maintenance: bool = _opt("bool", False)  # reset, self-check, calibration, debug, the robotic arm
    ble: bool = _opt("bool", False)  # the Bluetooth link through the companion integration (docs/BLE.md)
    wifi_setup: bool = _opt("bool", False)  # with ble: add, switch or delete the mower's Wi-Fi network
    remote_control: bool = _opt("bool", False)  # with ble and commands: remote control and joystick frames
    ble_port: int = _opt("port", 19978)  # loopback port the companion integration connects to
    ble_token: str = _opt("str?", "", secret=True)  # the integration must give it; empty: no link
    mode: str = _opt(("local", "relay"), "local")  # relay: pass the mower's session to the vendor broker, record it
    upstream_host: str = _opt("str?", "")  # relay: the vendor broker's IPv4; empty: asked of a public resolver
    upstream_fingerprint: str = _opt("str?", "")  # relay: sha256 of the vendor broker's certificate, checked
    upstream_insecure: bool = _opt("bool", False)  # relay: no check of the vendor broker's certificate (unsafe)
    relay_block_ota: bool = _opt("bool", True)  # relay: drop firmware updates from the vendor broker
    log_level: str = _opt(("debug", "info", "warning", "error"), "info")

    @property
    def relay(self):
        return self.mode == "relay"

    @property
    def api_domain(self):
        return VENDORS[self.vendor][0]

    @property
    def robot_shard(self):
        return VENDORS[self.vendor][1]

    @property
    def manufacturer(self):
        return VENDORS[self.vendor][2]


def _valid(kind, value):
    if kind == "port":
        return type(value) is int and 1 <= value <= 65535
    if kind == "bool":
        return type(value) is bool
    if isinstance(kind, tuple):
        return value in kind
    return isinstance(value, str) and (kind == "str?" or value != "")


def _ipv4(value, unspecified):
    try:
        ip = ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return unspecified or not ip.is_unspecified


def load(path="/data/options.json") -> Config:
    with open(path) as f:
        raw = json.load(f)
    if not isinstance(raw, dict):
        raise ConfigError("options file is not a JSON object")
    values, errors = {}, []
    for f in dataclasses.fields(Config):
        kind, value = f.metadata["kind"], raw.get(f.name)
        if value is None:
            if f.metadata["required"]:
                errors.append(f"{f.name}: required")
                continue
            if kind != "str?" and f.name in raw:
                errors.append(f"{f.name}: must not be null")
                continue
            value = f.default  # an unset optional string reads as ""
        if not _valid(kind, value):
            errors.append(f"{f.name}: invalid value")  # never echo the value
            continue
        values[f.name] = value
    if values.get("device_id") and not _DID.fullmatch(values["device_id"]):
        errors.append("device_id: must be the decimal DID (it may start with -)")
    for name in ("device_model", "region"):
        if name in values and _TOPIC_UNSAFE.search(values[name]):
            errors.append(f"{name}: must not contain / + # or NUL (used in MQTT topics)")
    for name in ("bind_host", "device_ip"):
        if values.get(name) and not _ipv4(values[name], unspecified=name == "bind_host") \
                and not (name == "device_ip" and values[name] == "any"):
            errors.append(f"{name}: must be empty or an IPv4 address" + (" or any" if name == "device_ip" else ""))
    if values.get("upstream_host") and not _ipv4(values["upstream_host"], unspecified=False):
        errors.append("upstream_host: must be empty or an IPv4 address")
    if values.get("upstream_fingerprint") and not re.fullmatch(r"[0-9a-fA-F]{64}", values["upstream_fingerprint"]
                                                                 .replace(":", "")):
        errors.append("upstream_fingerprint: must be empty or a sha256 (64 hex digits, colons allowed)")
    if values.get("upstream_insecure") and not values.get("upstream_host"):
        errors.append("upstream_insecure: needs upstream_host (an unchecked certificate and a looked-up address together "
                      "would let anyone on the path take the mower's credentials)")
    if errors:
        raise ConfigError("; ".join(errors))
    return Config(**values)
