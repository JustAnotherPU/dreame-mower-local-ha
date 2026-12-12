"""Files the mower uploads, on the voice pack port (plain HTTP): the work-log detail of each task, log packs, 3D maps.

The mower asks `_sync.gen_presigned_url {suffix}` for somewhere to put a file (robot.py answers it, presign_reply);
it then PUTs or POSTs the file to the URL it got. Formats from the MOVA vacuum add-on, where the same firmware family
was measured; not yet seen on a mower. Every other method on a non-voice path gets 200 with Allow: the vacuum probes
first and gives up on a 405.
"""
import ipaddress
import json
import logging
import os
import re
import secrets
import time

from . import httpd

log = logging.getLogger(__name__)

PREFIX = "device-log/pack/000000"
MAX_UPLOAD = 256 << 20  # inferred: a 3D map is capped at 64 MiB by the cloud integration; logs are smaller
ALLOW = "PUT, POST, GET, HEAD, OPTIONS"
UPLOAD_TTL = 3600
SUFFIX = re.compile(r"[A-Za-z0-9]{1,16}(\.[A-Za-z0-9]{1,8}){0,3}")  # MOVA vacuum: "4676.bin"
_OBJECT = re.compile(r"[A-Za-z0-9._/-]{1,200}")


def presign_reply(suffix, base, did, now):
    """The answer to _sync.gen_presigned_url, or None for a suffix that is not plain. base: http://host:port."""
    if not isinstance(suffix, str) or not SUFFIX.fullmatch(suffix) or not base:
        return None
    t = time.gmtime(now)
    obj = f"ali_dreame/{time.strftime('%Y/%m/%d', t)}/local/{did}_{time.strftime('%H%M%S', t)}.{suffix}"
    exp = int(now) + UPLOAD_TTL
    return {"result": {suffix: {"url": f"{base}/{PREFIX}/{obj}?Expires={exp}&OSSAccessKeyId=local&Signature=local",
                                "method": "PUT", "ok": True, "obj_name": obj, "expires_time": exp,
                                "pwd": secrets.token_urlsafe(16)}}}


def shown(suffix):
    """A suffix as it may be logged: letters, digits and dots, 24 characters at most, runs of 6 digits or more (a DID)
    replaced. Never a whole object name: those hold the DID."""
    return re.sub(r"\d{6,}", "#", re.sub(r"[^A-Za-z0-9.]", "?", suffix[:24]))


def refusal(suffix):
    """Why presign_reply refused a suffix, for the log."""
    if not isinstance(suffix, str):
        return "suffix missing or not text"
    return f"suffix {shown(suffix)!r} ({len(suffix)} characters) is not letters and digits with up to 3 dotted parts"


def resolve(root, obj):
    """The path for an object name under root/uploads, or ValueError. Names are mower data: charset, then resolve."""
    if not isinstance(obj, str) or not _OBJECT.fullmatch(obj) or obj.startswith("/"):
        raise ValueError("upload object name rejected")
    parts = [p for p in obj.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts) or parts[-1].endswith(".part"):
        raise ValueError("upload object name rejected")
    base = (root / "uploads").resolve()
    path = base.joinpath(*parts).resolve()
    if path == base or not path.is_relative_to(base):
        raise ValueError("upload object name rejected")
    return path


WIFI_KEYS = {"width", "height", "resolution", "startX", "startY", "data"}
WIFI_MAX = 1 << 20


def wifi_map(path):
    """The Wi-Fi coverage map in a stored upload, in the garden's frame (mm, y up), or None.
    {x0, y0, cell, cols, rows, dbm: [row 0 = y0 upwards, None where not measured], at}. Never raises.
    Units from the one map seen (11 Dec): startX/startY in cm, resolution in m; with them its 2 m grid covered the
    garden exactly, and row 0 at startY matched the lawn better than row 0 at the top (139 vs 125 cells of 168)."""
    try:
        if path.stat().st_size > WIFI_MAX:
            return None
        d = json.loads(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(d, dict) or set(d) != WIFI_KEYS:
        return None
    cols, rows, res, data = d["width"], d["height"], d["resolution"], d["data"]
    if not all(type(v) is int for v in (cols, rows, res, d["startX"], d["startY"])) or not 0 < cols * rows <= 100000 \
            or res <= 0 or not isinstance(data, list) or len(data) != cols * rows \
            or not all(type(v) is int for v in data):
        return None
    return {"x0": d["startX"] * 10, "y0": d["startY"] * 10, "cell": res * 1000, "cols": cols, "rows": rows,
            "dbm": [v if -120 <= v < 0 else None for v in data], "at": int(path.stat().st_mtime)}


def latest_wifi(root):
    """The newest Wi-Fi coverage map among the stored uploads, or None."""
    base = root / "uploads"
    for item in listing(root):
        m = wifi_map(base / item["name"])
        if m is not None:
            return m
    return None


def listing(root):
    """[{name, bytes, at}] of the stored uploads, newest first."""
    base = root / "uploads"
    files = [f for f in base.rglob("*") if f.is_file() and not f.name.endswith(".part")] if base.is_dir() else []
    return [{"name": str(f.relative_to(base)), "bytes": f.stat().st_size, "at": int(f.stat().st_mtime)}
            for f in sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)]


class Uploads:
    def __init__(self, root, mower_ip=lambda: None, on_stored=lambda path: None):
        self.root, self.mower_ip, self.on_stored = root, mower_ip, on_stored

    async def handle(self, req):
        if req.method not in ("PUT", "POST"):
            return 200, "ok", {"Allow": ALLOW}
        known = self.mower_ip()
        try:
            peer = ipaddress.ip_address(req.peer or "")
        except ValueError:
            return 403, "forbidden", {}
        if (known and str(peer) != known) or not (peer.is_private or peer.is_loopback):
            log.info("upload refused: not from the mower's address")
            return 403, "forbidden", {}  # only the mower (its pinned address, once known) writes uploads
        ext = shown(req.path.rsplit("/", 1)[-1].partition(".")[2])
        if not req.path.startswith(f"/{PREFIX}/"):
            log.info("upload refused: not under the upload path (.%s)", ext)
            return 404, "not found", {}
        try:
            target = resolve(self.root, req.path[len(PREFIX) + 2:])
        except ValueError:
            log.info("upload refused: object name rejected (.%s)", ext)
            return 400, "bad object name", {}
        part = target.with_name(target.name + ".part")
        target.parent.mkdir(parents=True, exist_ok=True)
        size = 0
        try:
            # shortcut: blocking 64 KiB writes in the event loop; move to a thread if uploads stall other work
            with open(part, "wb") as f:
                async for piece in req.chunks(MAX_UPLOAD):
                    f.write(piece)
                    size += len(piece)
            os.replace(part, target)
        except BaseException as e:
            part.unlink(missing_ok=True)
            log.warning("upload of a .%s file not stored after %d bytes: %s", ext, size, e if isinstance(
                e, httpd.BadRequest) else type(e).__name__)  # BadRequest texts are fixed ("body too large")
            raise
        log.info("mower upload stored: .%s, %d bytes", target.name.rsplit(".", 1)[-1], size)  # the name holds the DID
        try:
            self.on_stored(target)
        except Exception as e:  # the file is stored; a reader's problem must not fail the upload
            log.warning("upload reader failed: %s", type(e).__name__)
        return 200, "ok", {}
