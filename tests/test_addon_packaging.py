"""Add-on packaging: config.yaml matches mower_local/config.py option for option; the Dockerfile, build.yaml,
repository.yaml; and tools/pack_addon.sh builds an archive with the package and no tests or caches."""
import dataclasses
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

from mower_local import __version__
from mower_local.config import Config

ROOT = Path(__file__).resolve().parent.parent
CONFIG_YAML = ROOT / "addon" / "config.yaml"


def _scalar(text):
    if text.startswith('"') and text.endswith('"'):
        return text[1:-1]
    if text in ("true", "false"):
        return text == "true"
    return int(text)


def _blocks():
    """Top-level "key:" blocks of two-space "key: value" lines. Enough for our flat config.yaml, not general YAML."""
    blocks, current = {}, None
    for line in CONFIG_YAML.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            key, _, value = line.partition(":")
            current = blocks.setdefault(key, {}) if not value.strip() else None
            if value.strip():
                blocks[key] = _scalar(value.strip())
        elif current is not None and not line.lstrip().startswith("- "):
            key, _, value = line.strip().partition(": ")
            current[key] = _scalar(value)
    return blocks


def _schema_type(f):
    kind = f.metadata["kind"]
    if isinstance(kind, tuple):
        return f"list({'|'.join(kind)})"
    if kind == "str?" and not f.repr:
        return "password?"
    return kind


FIELDS = dataclasses.fields(Config)


def test_options_and_schema_match_config_py():
    b = _blocks()
    assert list(b["options"]) == [f.name for f in FIELDS]
    assert b["options"] == {f.name: f.default for f in FIELDS}
    assert b["schema"] == {f.name: _schema_type(f) for f in FIELDS}


def test_addon_identity():
    b = _blocks()
    assert (b["slug"], b["name"], b["version"], b["boot"]) == ("mower_local", "Dreame Mower Local", __version__,
                                                               "manual")
    assert b["host_network"] is True and b["ingress"] is True and b["ingress_port"] == b["options"]["web_port"]
    assert b["options"]["broker_port"] == 19973
    assert b["options"]["commands"] is False and b["options"]["settings_write"] is False
    text = CONFIG_YAML.read_text()
    assert '"ssl:ro"' in text and "homeassistant_api" not in text
    assert f'version = "{__version__}"' in (ROOT / "pyproject.toml").read_text()


def test_dockerfile_runs_the_package():
    text = (ROOT / "addon" / "Dockerfile").read_text()
    assert "COPY mower_local/ /app/mower_local/" in text and '"-m", "mower_local"' in text
    assert "pip" not in text.replace("no pip", "")
    assert "build_from" in (ROOT / "addon" / "build.yaml").read_text()
    assert "Dreame Mower Local" in (ROOT / "repository.yaml").read_text()


def _tree(root):
    """relative path -> bytes, without caches and macOS metadata."""
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc" and not p.name.startswith(".")}


def test_committed_addon_copy_equals_the_package():
    """The Supervisor builds addon/ only, so addon/mower_local/ must be the package as it is (tools/pack_addon.sh)."""
    copy = ROOT / "addon" / "mower_local"
    assert copy.is_dir(), "run tools/pack_addon.sh"
    assert _tree(copy) == _tree(ROOT / "mower_local")


@pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync not available")
def test_pack_addon_builds_the_archive():
    subprocess.run(["bash", "tools/pack_addon.sh"], cwd=ROOT, check=True, capture_output=True)
    with tarfile.open(ROOT / "dist" / "mower_local.tar.gz") as tar:
        names = tar.getnames()
    package = sorted(p.name for p in (ROOT / "mower_local").glob("*.py"))
    assert {"mower_local/config.yaml", "mower_local/Dockerfile", "mower_local/build.yaml"} <= set(names)
    assert {f"mower_local/mower_local/{n}" for n in package} <= set(names)
    assert "mower_local/mower_local/ui/setup.js" in names
    assert not [n for n in names if "__pycache__" in n or "/._" in n or "tests" in n or n.endswith(".pyc")]
