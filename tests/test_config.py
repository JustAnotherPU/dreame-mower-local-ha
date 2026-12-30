import json

import pytest

from mower_local.config import Config, ConfigError, load


def write(tmp_path, **opts):
    p = tmp_path / "options.json"
    p.write_text(json.dumps(opts))
    return str(p)


def test_defaults(tmp_path):
    cfg = load(write(tmp_path))
    assert (cfg.broker_port, cfg.vendor, cfg.device_model) == (19973, "dreame", "dreame.mower.g2540d")
    assert cfg.commands is False and cfg.settings_write is False
    assert cfg.manufacturer == "Dreame"
    assert cfg.vendor_port == 19973


def test_mova_vendor_port(tmp_path):
    cfg = load(write(tmp_path, vendor="mova"))
    assert (cfg.api_domain, cfg.robot_shard, cfg.manufacturer, cfg.vendor_port) == (
        "iot.mova-tech.com", "20000", "MOVA", 19974)


def test_negative_did_is_accepted(tmp_path):
    assert load(write(tmp_path, device_id="-123456789")).device_id == "-123456789"


@pytest.mark.parametrize("opts", [
    {"device_id": "abc"}, {"device_id": "--1"}, {"broker_port": 0}, {"vendor": "other"}, {"device_model": "a/b"},
    {"device_ip": "host.example"}, {"commands": "yes"}, {"dns": "maybe"}, {"device_name": None}])
def test_bad_values_are_refused_without_echo(tmp_path, opts):
    with pytest.raises(ConfigError) as e:
        load(write(tmp_path, **opts))
    for v in opts.values():
        if isinstance(v, str) and v:
            assert v not in str(e.value)


def test_password_not_in_repr():
    assert "pw-placeholder" not in repr(Config(mqtt_password="pw-placeholder"))
