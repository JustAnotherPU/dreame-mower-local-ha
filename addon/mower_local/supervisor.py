"""Supervisor and Home Assistant helpers: the token, one plain HTTP request. Taken from mova-local's say.py
(see THIRD_PARTY_NOTICES.md), without the speech and audio parts."""
import asyncio
import os
import re
from urllib.parse import urlsplit

SUPERVISOR = "http://supervisor"
HA_WS = "ws://supervisor/core/websocket"
TOKEN = re.compile(r"[\x21-\x7e]+")  # a header value: no space, CR or LF
CONNECT_TIMEOUT = 10.0
BODY_MAX = 1 << 20
ERRORS = (OSError, ValueError, IndexError, EOFError, asyncio.LimitOverrunError)  # TimeoutError is an OSError


def token():
    """The Supervisor's token, or None outside a supervised install."""
    value = os.environ.get("SUPERVISOR_TOKEN", "")
    return value if TOKEN.fullmatch(value) else None


async def fetch(method, url, body=b"", headers=None):
    """One HTTP/1.1 request, no redirects and no proxies. Returns (status, body); bodies over BODY_MAX raise."""
    u = urlsplit(url)
    reader, writer = await asyncio.wait_for(asyncio.open_connection(u.hostname, u.port or 80), CONNECT_TIMEOUT)
    try:
        head = [f"{method} {u.path or '/'} HTTP/1.1", f"Host: {u.netloc}", "Connection: close",
                f"Content-Length: {len(body)}"] + [f"{k}: {v}" for k, v in (headers or {}).items()]
        writer.write(("\r\n".join(head) + "\r\n\r\n").encode("latin-1") + body)
        await writer.drain()
        lines = (await reader.readuntil(b"\r\n\r\n")).decode("latin-1").split("\r\n")
        status = int(lines[0].split(" ", 2)[1])
        hdrs = {k.strip().lower(): v.strip() for k, _, v in (ln.partition(":") for ln in lines[1:] if ln)}
        out = bytearray()
        if "chunked" in hdrs.get("transfer-encoding", "").lower():
            while size := int((await reader.readuntil(b"\r\n")).split(b";", 1)[0].strip(), 16):
                if len(out) + size > BODY_MAX:
                    raise ValueError("response too large")
                out += await reader.readexactly(size)
                await reader.readexactly(2)
        elif "content-length" in hdrs:
            n = int(hdrs["content-length"])
            if not 0 <= n <= BODY_MAX:
                raise ValueError("response too large")
            out += await reader.readexactly(n)
        else:  # close-delimited
            while piece := await reader.read(65536):
                out += piece
                if len(out) > BODY_MAX:
                    raise ValueError("response too large")
        return status, bytes(out)
    finally:
        writer.close()
