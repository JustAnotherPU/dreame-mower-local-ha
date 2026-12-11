"""Voice packs kept by the add-on and served to the mower on a port of its own, so a voice change needs no internet.

The vendor app has the mower fetch https://static.tsingting.tech/<folder>/audio_ogg/<CODE>.tar.gz (task 16). The
add-on hands it the same path on http://<advertise_host>:<voice_port>/ when it holds the pack: fetched once from the
vendor host while it is reachable, or copied by hand into /share/mower_local/voice/<folder>/ (p2255 for Dreame). Without a copy it falls back to the
vendor URL, which needs the mower to reach the internet. Plain HTTP: the packs are public files, and the A1 Pro did not
fetch over HTTPS with the broker's certificate on an IP address (11 Dec).
"""
import asyncio
import ipaddress
import logging
import os
import re
import urllib.request
from pathlib import Path

from . import settings, tables

log = logging.getLogger(__name__)

PATH = re.compile(r"/(p2255|g2405)/audio_ogg/([A-Z]{2})\.tar\.gz")
SIZE_MAX = 20 << 20  # the 14 Dreame packs are 2.0 to 3.0 MB
FETCH_TIMEOUT = 60.0
SHARE = "/share/mower_local"  # Home Assistant's share folder: the user can drop packs in voice/<folder>/


class VoicePacks:
    def __init__(self, root, host="", port=0):
        """host: the address to put in the URL, or a function giving it now (the one the mower's session reached)."""
        self.dir, self.host, self.port = Path(root) / "voice", host, port

    def file(self, folder, code):
        return self.dir / folder / f"{code}.tar.gz"

    async def url(self, model, index):
        """The address to give the mower: the add-on's copy (fetched first if missing), else the vendor's."""
        folder, code = settings.voice_folder(model), tables.VOICE_CODES[index]
        host = self.host() if callable(self.host) else self.host
        if host and self.port and (self.file(folder, code).is_file() or await self.fetch(folder, code)):
            return f"http://{host}:{self.port}/{folder}/audio_ogg/{code}.tar.gz"
        return settings.voice_url(model, index)

    async def fetch(self, folder, code):
        """Copy one pack from the vendor host. False when it is unreachable or the answer is not a gzip archive."""
        try:
            data = await asyncio.to_thread(_get, f"{settings.VOICE_HOST}/{folder}/audio_ogg/{code}.tar.gz")
        except (OSError, ValueError) as e:
            log.info("voice pack %s/%s not fetched (%s): the mower gets the vendor address", folder, code,
                     type(e).__name__)
            return False
        target = self.file(folder, code)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".part")
        tmp.write_bytes(data)
        os.replace(tmp, target)
        log.info("voice pack %s/%s kept (%d bytes)", folder, code, len(data))
        return True

    async def handle(self, req):
        """GET or HEAD /<folder>/audio_ogg/<CODE>.tar.gz from a LAN address; nothing else."""
        if not _lan(req.peer):
            return 403, {"error": "not allowed from this address"}, {}
        if req.method not in ("GET", "HEAD"):
            return 405, {"error": "method not allowed"}, {"Allow": "GET, HEAD"}
        m = PATH.fullmatch(req.path)
        if m is None or m[2] not in tables.VOICE_CODES or not self.file(m[1], m[2]).is_file():
            return 404, {"error": "not found"}, {}
        log.info("voice pack %s/%s served to the mower", m[1], m[2])
        return 200, self.file(m[1], m[2]).read_bytes(), {"Content-Type": "application/gzip"}


def _get(url):
    with urllib.request.urlopen(url, timeout=FETCH_TIMEOUT) as r:  # a fixed https URL of the vendor host
        data = r.read(SIZE_MAX + 1)
    if len(data) > SIZE_MAX or data[:2] != b"\x1f\x8b":
        raise ValueError("not a voice pack")
    return data


def _lan(peer):
    try:
        ip = ipaddress.ip_address(peer or "")
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback
