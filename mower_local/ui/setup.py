"""The setup page: serves setup.html, setup.css and setup.js to the ingress proxy only. Taken from mova-local's
ui/setup.py (see THIRD_PARTY_NOTICES.md).

Plain HTML, CSS and vanilla JS with relative URLs only (ingress prefixes the path), served at the ingress root depth:
"/", "/setup", "/setup.css", "/setup.js". Loading it only reads; every change is a button press.
"""
from pathlib import Path

_DIR = Path(__file__).parent
_CSP = "default-src 'self'; object-src 'none'; base-uri 'none'"  # the page has no inline script or style
_TYPES = {"html": "text/html", "css": "text/css", "js": "text/javascript"}


def _file(name):
    body = (_DIR / name).read_bytes()
    headers = {"Content-Type": f"{_TYPES[name.rsplit('.', 1)[1]]}; charset=utf-8", "Cache-Control": "no-store",
               "X-Content-Type-Options": "nosniff", "Content-Security-Policy": _CSP}

    async def handler(ctx, req, body_):
        return 200, body, headers
    return handler


class SetupPage:
    def __init__(self):
        html = _file("setup.html")
        self.routes = {("GET", "/"): (html, "ingress"), ("GET", "/setup"): (html, "ingress"),
                       ("GET", "/setup.css"): (_file("setup.css"), "ingress"),
                       ("GET", "/setup.js"): (_file("setup.js"), "ingress")}
