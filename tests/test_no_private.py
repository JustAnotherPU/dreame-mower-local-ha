"""Privacy gate: no private value anywhere in the tree.

Fails on a PEM header, an address in the 192.168 private range, a MAC address or an e-mail address, in any file
under the repository root (the add-on copy and docs included; .git, caches and dist/ left out). Every pattern is built
from pieces, so this file holds none of them and is scanned like any other.

The values of your own mower (DID, serial, account id, ...) are never written in the tree. Put them one per line in
tests/private_values.txt (gitignored) or in the MOWER_PRIVATE_VALUES environment variable (comma-separated); the gate
then fails on any of them. Without either, that check is skipped with a notice.
"""
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "dist"}
VALUES_FILE = ROOT / "tests" / "private_values.txt"
SKIP_FILES = {VALUES_FILE}
PATTERNS = {
    "PEM header": re.compile(re.escape("-----" + "BEGIN")),
    "private 192.168 address": re.compile(re.escape("192" + ".168.")),
    "MAC address": re.compile(r"(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])"),
    "e-mail address": re.compile(r"[A-Za-z0-9._%+-]+" + "@" + r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
}


def private_values():
    """Your own mower's values, from the gitignored file or the environment; [] when neither is set."""
    raw = os.environ.get("MOWER_PRIVATE_VALUES", "").split(",")
    if VALUES_FILE.is_file():
        raw += VALUES_FILE.read_text().splitlines()
    return [v.strip() for v in raw if len(v.strip()) >= 4]


def files(root=ROOT):
    for path in sorted(root.rglob("*")):
        if path.is_file() and path not in SKIP_FILES and not SKIP_DIRS & set(path.relative_to(root).parts):
            yield path


def findings(root=ROOT, values=()):
    """[(relative path, line number, pattern name)]; never the matched text. values: fixed strings to find too."""
    patterns = {**PATTERNS, **{f"private value {i + 1}": re.compile(re.escape(v)) for i, v in enumerate(values)}}
    out = []
    for path in files(root):
        text = path.read_bytes().decode("latin-1")
        for name, pattern in patterns.items():
            for m in pattern.finditer(text):
                out.append((str(path.relative_to(root)), text.count("\n", 0, m.start()) + 1, name))
    return out


def test_tree_holds_no_private_value():
    assert findings() == []


def test_tree_holds_none_of_your_mowers_values():
    values = private_values()
    if not values:
        pytest.skip("NOTICE: no tests/private_values.txt or MOWER_PRIVATE_VALUES: your mower's own values were not "
                    "checked")
    assert [f for f in findings(values=values) if f[2].startswith("private value")] == []


def test_every_pattern_fires(tmp_path):
    """Positive control: each pattern catches a planted sample, so a green run means something."""
    samples = {
        "PEM header": "-----" + "BEGIN CERTIFICATE-----",
        "private 192.168 address": "host " + "192" + ".168.7.9",
        "MAC address": "mac " + ":".join(["aa", "bb", "cc", "dd", "ee", "0f"]),
        "e-mail address": "write to someone" + "@" + "example.com",
    }
    synthetic = "-" + "987" * 3  # stands in for a mower's DID
    samples["private value 1"] = "did " + synthetic
    for name, text in samples.items():
        (tmp_path / f"{len(name)}.txt").write_text(text)
    assert sorted({n for _, _, n in findings(tmp_path, values=[synthetic])}) == sorted(samples)


def test_scan_reaches_the_addon_copy_and_skips_caches(tmp_path):
    (tmp_path / "addon" / "mower_local").mkdir(parents=True)
    (tmp_path / "addon" / "mower_local" / "x.py").write_text("192" + ".168.1.1")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "x.pyc").write_text("192" + ".168.1.1")
    assert [p for p, _, _ in findings(tmp_path)] == ["addon/mower_local/x.py"]
