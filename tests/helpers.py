"""Fixtures loader, a fake broker that records every publish to the mower, and a fake mower that answers it."""
import asyncio
import base64
import copy
import hashlib
import json
from pathlib import Path

from mower_local import tables

FIXTURES = Path(__file__).parent / "fixtures"
DID = "-123456789"


def fixture(name, rid=None):
    """(topic, payload bytes); "ID" placeholders become rid."""
    data = json.loads((FIXTURES / name).read_text())
    text = json.dumps(data["payload"])
    if rid is not None:
        text = text.replace('"ID"', str(rid))
    return data["topic"], text.encode()


class FakeBroker:
    def __init__(self, did=DID, online=True):
        self.did, self.robot_online = did, online
        self.sent = []  # (topic, decoded payload)
        self.publish_cbs, self.state_cbs = [], []

    def on_robot_publish(self, cb):
        self.publish_cbs.append(cb)

    def on_robot_state(self, cb):
        self.state_cbs.append(cb)

    def robot_reachable(self, topic):
        return self.robot_online

    def send_to_robot(self, topic, payload):
        self.sent.append((topic, json.loads(payload)))

    def push(self, topic, payload):
        for cb in self.publish_cbs:
            cb(topic, payload)


def pack(x, y):
    """One 5-byte trail point (cm), packed as the mower packs 1:4 poses."""
    x, y = x & 0xFFFFF, y & 0xFFFFF
    return bytes([x & 0xFF, x >> 8 & 0xFF, x >> 16 | (y & 0x0F) << 4, y >> 4 & 0xFF, y >> 12 & 0xFF])


def schedule_blob(*tasks):
    """Base64 of schedule tasks (day, type, start minutes, zone ids), framed as the mower frames them."""
    out = b""
    for day, kind, start, zones in tasks:
        out += bytes([0xAA, 7 + len(zones), day << 4 | kind, start & 0xFF, start >> 8, 0, *zones, 0xED])
    return base64.b64encode(out).decode()


CFG = {"WRP": [1, 6, 1], "FDP": 1, "DND": [1, 1260, 420], "TIME": "Zone/Placeholder", "LANG": [2, 3], "VOL": 50,
       "LOW": [0, 1320, 360], "BAT": [15, 95, 1, 0, 1320, 360], "ATA": [1, 0, 0], "BP": [1, 3],
       "LIT": [0, 1200, 360, 1, 1, 0, 1], "VOICE": [1, 1, 0, 1], "CLS": 0, "PATH": True, "PROT": 0, "STUN": 1, "AOP": 0,
       "VER": 7, "MSG_ALERT": [1, 1, 0, 1], "DLS": 0, "WRF": 1}
SCHEDULE = {"d": [[0, 1, "Summer", schedule_blob((1, 1, 540, [1, 2]), (4, 0, 600, []))], [1, 0, ""]], "v": 7}


class FakeMower:
    """Answers every request the add-on can send, with synthetic data shaped like the A1 Pro's answers. Map chunks
    behave as measured: offsets and sizes count each double quote twice, the text carries it once."""

    def __init__(self, broker, document=None, cfg=None, schedule=None, mpos=None, pose=None, schedule_v2=False, status=13):
        self.point_mode = True  # its answer to task 222 (point mode)
        self.voice_progress = (40, 100)  # its 2:53 pushes after task 16
        self.map3d_progress = (30, 100)  # its 2:54 pushes after task 10
        self.obj_name = []  # OBJ type 3dmap: a name per map once a 3D map exists
        self.net = {"current": "ExampleNet", "list": [{"ssid": "ExampleNet", "rssi": -48},
                                                      {"ssid": "ExampleGuest", "rssi": -71}]}
        self.broker = broker
        self.writes, self.upload, self.ata_swaps = [], None, False
        self.schedule_v2 = schedule_v2  # True: only the older SCHDIV2/SCHDDV2 keys answer
        self.document = json.loads((FIXTURES / "garden_document.json").read_text()) if document is None else document
        self.text = json.dumps(self.document, separators=(",", ":"))
        self.escaped = self.text.replace('"', '\\"')
        self.cfg = copy.deepcopy(CFG if cfg is None else cfg)  # writes change it
        self.schedule = json.dumps(SCHEDULE if schedule is None else schedule, separators=(",", ":"))
        self.mpos = mpos or {"x": 0, "y": 0, "yaw": 0}
        self.trail = [(i * 10, i * 5) for i in range(130)]  # cm, read back by MITRC while a task runs
        self.pose = pose
        self.props = {(1, 1): [206, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100, 33, 255, 0, 0, 128, 171, 127, 206],
                      (1, 4): [] if pose is None else pose, (2, 1): status, (2, 2): 0, (3, 1): 100, (3, 2): 2}
        broker.send_to_robot = self._receive

    def _receive(self, topic, payload):
        msg = json.loads(payload)
        self.broker.sent.append((topic, msg))
        if topic.startswith("/ctrl/"):
            asyncio.get_running_loop().call_soon(self._answer, msg)

    def _answer(self, msg):
        if msg["method"] == "get_properties":
            result = [{"did": i["did"], "siid": i["siid"], "piid": i["piid"], "code": 0,
                       "value": self.props.get((i["siid"], i["piid"]), 0)} for i in msg["params"]]
        else:
            p = msg["params"]
            r, d = self.action(p["siid"], p["aiid"], p["in"])
            result = {"siid": p["siid"], "aiid": p["aiid"], "code": 0, "out": [{"r": r, "d": d}]}
        self.broker.push(f"/recv/{DID}/uid-placeholder-77/dreame.mower.g2540d/eu/",
                         json.dumps({"id": msg["id"], "data": {"id": msg["id"], "result": result}}).encode())

    def write(self, key, d):
        """Settings writes change the fake's CFG and schedule as the mower is expected to (formats from tables.py)."""
        self.writes.append((key, d))
        cfg = self.cfg
        if key == "BAT":
            at = 0 if d["type"] == "power" else 3
            cfg["BAT"] = cfg["BAT"][:at] + list(d["value"]) + cfg["BAT"][at + len(d["value"]):]
        elif key == "LANG":
            cfg["LANG"][0 if d["type"] == "text" else 1] = d["value"]
        elif key == "ATA":
            cfg["ATA"] = list(d["value"])
            if self.ata_swaps:  # issue #198: the wrong switch moves
                cfg["ATA"][2] = 1 - cfg["ATA"][2]
        elif key == "SCHDIV3":
            self.upload = {"l": d["l"], "v": d["v"], "buf": b""}
        elif key == "SCHDDV3":
            up = self.upload
            assert d["s"] == len(up["buf"]) and d["v"] == up["v"] and len(d["d"].encode()) == d["l"]
            up["buf"] += d["d"].encode()
            if len(up["buf"]) == up["l"]:
                row = json.loads(up["buf"])
                doc = json.loads(self.schedule)
                doc["d"] = [row if r[0] == row[0] else r for r in doc["d"]]
                doc["v"] = up["v"]
                self.schedule = json.dumps(doc, separators=(",", ":"))
        elif key == "SCHDSV3":
            doc = json.loads(self.schedule)
            if d["v"] != doc["v"]:
                return 0, {"r": 1}
            for r, on in zip(doc["d"], d["s"]):
                r[1] = on
            self.schedule = json.dumps(doc, separators=(",", ":"))
            return 0, {"r": 0, "v": doc["v"]}
        return 0, None

    def action(self, siid, aiid, items):
        if (siid, aiid) != (2, 50):
            return 0, None
        item = items[0]
        if item["m"] == "a" and (item["o"] in tables.EDIT_OPS or item["o"] == 222):  # confirmed by a TASK push
            asyncio.get_running_loop().call_soon(self.broker.push, f"/status/{DID}/uid-placeholder-77/m/eu/", json.dumps(
                {"method": "properties_changed", "params": [{"siid": 2, "piid": 50, "value": {
                    "t": "TASK", "d": {"o": item["o"], "status": item["o"] != 222 or self.point_mode, "error": 0}}}]}).encode())
        if item["m"] == "a" and item["o"] == 16:  # a voice pack: progress pushes up to 100
            for pct in self.voice_progress:
                asyncio.get_running_loop().call_soon(self.broker.push, f"/status/{DID}/uid-placeholder-77/m/eu/",
                    json.dumps({"method": "properties_changed", "params": [{"siid": 2, "piid": 53, "value": pct}]}).encode())
        if item["m"] == "a" and item["o"] == 10:  # a 3D map: progress pushes, then OBJ names it
            for pct in self.map3d_progress:
                asyncio.get_running_loop().call_soon(self.broker.push, f"/status/{DID}/uid-placeholder-77/m/eu/",
                    json.dumps({"method": "properties_changed", "params": [{"siid": 2, "piid": 54, "value": pct}]}).encode())
            self.obj_name = ["obj-placeholder"]
        if item["m"] == "s":
            return self.write(item["t"], item["d"])
        if item["m"] != "g":
            return 0, None
        key, d = item["t"], item.get("d")
        if key == "DEV":
            return 0, {"fw": "9.9.9_0001", "mac": "placeholder", "ota": 1, "sn": "SERIAL-PLACEHOLDER"}
        if key == "CFG":
            return 0, self.cfg
        if key == "MAPL":
            return 0, [[0, 1, 1, 0, 0], [1, 0, 0, 0, 0]]
        if key == "MAPI":
            if d["idx"] != 0:
                return 0, {"hash": "", "idx": d["idx"], "size": 0}
            return 0, {"hash": hashlib.md5(self.text.encode()).hexdigest(), "idx": 0, "size": len(self.escaped)}
        if key == "MAPD":
            part = self.escaped[d["start"]:d["start"] + d["size"]]
            return 0, {"data": part.replace('\\"', '"').rstrip("\\"), "size": len(part), "start": d["start"]}
        if key == "DOCK":
            return 0, {"dock": {"x": 600, "y": -50, "yaw": 900, "connect_status": 1}}
        if key == "MPOS":
            return 0, self.mpos
        if key == "PRE":
            return 0, [8, d["idx"], 0, 1, 55, 0, 0, 1, 1, 1, 1, 1, 1, 20, 20, 7, 1, 2, 0, 0]
        if key == "CMS":
            return 0, {"value": [600, 3000, 3600, -1]}
        if key == "MIHIS":
            return 0, {"area": 12345, "time": 4321, "count": 77, "start": 1700000000}
        if key == "RPET":
            return 0, {"endTime": 0}
        if key == "OBS":
            return 0, {"obstacle": [{"id": 1, "type": 0, "data": [[100, 100], [120, 100], [120, 130]]}]}
        if key == "PREI":
            return 0, {"type": 1, "ver": [[1, 3], [2, 4]]}
        if key == "OBJ":
            return 0, {"name": self.obj_name}
        if key == "NET":
            return 0, self.net
        if key == "RGBPSTA":
            return 0, [{"rg_id": 2, "pro": 4250, "bp_ts": "20261210", "bp_ts_utc": 1765411200}]
        if key == "MITRC":
            pts = self.trail[d["idx"]:d["idx"] + d["size"]]
            return 0, {"track": base64.b64encode(b"".join(pack(x, y) for x, y in pts)).decode()}
        if key in ("SCHDIV3", "SCHDDV3") and self.schedule_v2:
            return -1, None
        if key in ("SCHDIV3", "SCHDIV2"):
            return 0, {"i": d["i"], "l": len(self.schedule), "v": json.loads(self.schedule)["v"]}
        if key in ("SCHDDV3", "SCHDDV2"):
            return 0, {"d": self.schedule[d["s"]:d["s"] + d["l"]], "l": min(d["l"], len(self.schedule) - d["s"])}
        return -1, None


async def settle(rounds=200):
    for _ in range(rounds):
        await asyncio.sleep(0)
