"""All /data file access: one root, atomic writes. Trimmed from mova-local (see THIRD_PARTY_NOTICES.md)."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from . import uploads

DID_FILE = "device_id"
ROBOT_ADDRESS = "robot_address.json"  # {"peer", "local"}: the mower's address and the one it reached, pinned
LAST_FIRMWARE = "last_firmware"  # the mower's last reported firmware, kept across restarts
COUNTS = "counts.json"  # last CMS and MIHIS readings and the mission minutes counted since (robot.counts)
HB_FIRMWARE = "heartbeat_firmware"  # the firmware on which the 1:1 heartbeat agreed with 3:1 (robot.heartbeat())
WORKLOG = "worklog.jsonl"  # one finished task per line (the 4:1 event), newest last
WORKLOG_KEEP = 1000
MAPS = "maps"  # copies of each map document read, maps/map<n>-<md5 prefix>.json
MAPS_KEEP = 5  # per map slot
RUNS = "runs"  # one file per finished task: its trail and battery curve, runs/<unix s>.json (keep_run)
RUNS_KEEP = 100
DETAIL_MAX = 8 << 20  # a task's uploaded detail JSON; larger is not parsed
SCHEDULES = "schedules"  # copies of a schedule document taken before each edit, schedules/schedule<n>-<md5>.json
_DID = re.compile(r"-?[0-9]{1,20}")  # a DID can be negative (the A1 Pro tested on 10 Dec has one)


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Store:
    def __init__(self, root):
        self.root = Path(root)

    def write_atomic(self, name, data: bytes):
        """Write under the root through a 0600 temp file and a rename, so a crash never leaves half a file."""
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, target)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        _fsync_dir(target.parent)

    def read_json(self, name):
        """Parsed JSON of a file under the root, or None when it is missing or unreadable. Never logs the content."""
        try:
            return json.loads((self.root / name).read_bytes())
        except (OSError, ValueError, RecursionError):
            return None

    def did(self):
        file = self.root / DID_FILE
        value = file.read_text().strip() if file.exists() else ""
        return value if _DID.fullmatch(value) else None

    def set_did(self, did):
        if not isinstance(did, str) or not _DID.fullmatch(did):
            raise ValueError("device id must be decimal digits, optionally negative")
        self.write_atomic(DID_FILE, did.encode())

    def forget_did(self):
        (self.root / DID_FILE).unlink(missing_ok=True)

    def robot_address(self):
        """(peer, local) pinned from the mower's first session, or (None, None)."""
        d = self.read_json(ROBOT_ADDRESS)
        ok = lambda v: isinstance(v, str) and 0 < len(v) <= 64 and v.isprintable()  # noqa: E731
        return (d["peer"] if ok(d.get("peer")) else None, d.get("local") if ok(d.get("local")) else None) \
            if isinstance(d, dict) else (None, None)

    def set_robot_address(self, peer, local):
        self.write_atomic(ROBOT_ADDRESS, json.dumps({"peer": peer, "local": local}).encode())

    def forget_robot_address(self):
        (self.root / ROBOT_ADDRESS).unlink(missing_ok=True)

    def _line(self, name):
        try:
            fw = (self.root / name).read_text().strip()
        except (OSError, UnicodeDecodeError):
            return None
        return fw[:64] if fw and "\n" not in fw else None

    def _keep_line(self, name, fw):
        if isinstance(fw, str) and fw and "\n" not in fw and fw != self._line(name):
            self.write_atomic(name, fw.encode() + b"\n")

    def last_firmware(self):
        return self._line(LAST_FIRMWARE)

    def remember_firmware(self, fw):
        self._keep_line(LAST_FIRMWARE, fw)

    def counts(self):
        return self.read_json(COUNTS)

    def keep_counts(self, doc):
        self.write_atomic(COUNTS, json.dumps(doc, separators=(",", ":")).encode())

    def heartbeat_firmware(self):
        return self._line(HB_FIRMWARE)

    def remember_heartbeat_firmware(self, fw):
        self._keep_line(HB_FIRMWARE, fw)

    def worklog(self):
        """The stored work log, oldest first; unreadable lines are skipped."""
        try:
            lines = (self.root / WORKLOG).read_text().splitlines()
        except (OSError, UnicodeDecodeError):
            return []
        out = []
        for line in lines:
            try:
                entry = json.loads(line)
            except (ValueError, RecursionError):
                continue
            if isinstance(entry, dict):
                out.append(entry)
        return out

    def add_mission(self, entry):
        lines = [json.dumps(e, separators=(",", ":")) for e in self.worklog()[-(WORKLOG_KEEP - 1):]]
        lines.append(json.dumps(entry, separators=(",", ":")))
        self.write_atomic(WORKLOG, ("\n".join(lines) + "\n").encode())

    def keep_run(self, entry, trail, battery, file=None):
        """The work log entry of a finished task with the trail (mm, None between lanes) and battery samples
        ([unix s, %]) the add-on saw during it, and the task's detail file when the mower uploaded it here (4:1
        piid 9 names it); RUNS_KEEP kept."""
        at = entry.get("at")
        if type(at) is not int:
            return
        run = {"entry": entry, "trail": trail, "battery": battery}
        try:
            path = uploads.resolve(self.root, file) if file else None
            if path is not None and path.is_file() and path.stat().st_size <= DETAIL_MAX:
                run["detail"] = json.loads(path.read_bytes())
        except (ValueError, OSError, RecursionError):
            pass  # not uploaded here, or not JSON: the run is kept without it
        self.write_atomic(f"{RUNS}/{at}.json", json.dumps(run, separators=(",", ":")).encode())
        for f in sorted((self.root / RUNS).glob("*.json"), key=lambda f: int(f.stem))[:-RUNS_KEEP]:
            f.unlink(missing_ok=True)

    def run(self, at):
        """One kept run, or None."""
        return self.read_json(f"{RUNS}/{at}.json") if type(at) is int else None

    def runs(self):
        """[unix s] of the kept runs, newest first."""
        folder = self.root / RUNS
        return sorted((int(f.stem) for f in folder.glob("*.json") if f.stem.isdigit()), reverse=True) \
            if folder.is_dir() else []

    def keep_schedule(self, index, text: bytes):
        """A copy of one schedule document before it is changed; MAPS_KEEP kept per map. Raises when it cannot be
        written, so that the edit is not sent."""
        name = f"schedule{index + 1}-{hashlib.md5(text).hexdigest()[:12]}.json"
        self.write_atomic(f"{SCHEDULES}/{name}", text)
        folder = self.root / SCHEDULES
        for f in sorted(folder.glob(f"schedule{index + 1}-*.json"), key=lambda f: f.stat().st_mtime)[:-MAPS_KEEP]:
            f.unlink(missing_ok=True)

    def keep_map(self, index, md5, text: bytes):
        """A copy of one map document as the mower handed it out; the MAPS_KEEP newest per slot are kept."""
        if type(index) is not int or not isinstance(md5, str) or not re.fullmatch(r"[0-9a-f]{8,32}", md5):
            return
        name = f"map{index + 1}-{md5[:12]}.json"
        folder = self.root / MAPS
        if (folder / name).exists():
            return
        self.write_atomic(f"{MAPS}/{name}", text)
        old = sorted(folder.glob(f"map{index + 1}-*.json"), key=lambda f: f.stat().st_mtime)[:-MAPS_KEEP]
        for f in old:
            f.unlink(missing_ok=True)

    def map_copies(self):
        folder = self.root / MAPS
        return sorted(f.name for f in folder.glob("map*.json")) if folder.is_dir() else []
