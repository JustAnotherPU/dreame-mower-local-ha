import asyncio
import json
from pathlib import Path
from types import SimpleNamespace as NS

from helpers import DID, FakeBroker

from mower_local import guard, uploads
from mower_local.robot import Robot
from mower_local.store import Store

BASE = "http://10.0.0.5:19977"


def run(coro):
    return asyncio.run(coro)


def req(method, path, body=b"", peer="10.0.0.9"):
    async def chunks(limit):
        yield body
    return NS(method=method, path=path, peer=peer, chunks=chunks)


def test_the_upload_address_answer_passes_the_guard_and_odd_suffixes_get_none():
    reply = uploads.presign_reply("4676.bin", BASE, DID, 1765400000)
    assert guard.check_result(reply) == reply
    entry = reply["result"]["4676.bin"]
    assert entry["url"].startswith(BASE + "/device-log/pack/000000/ali_dreame/2025/12/10/local/")
    for bad in ("../x", "a/b", "", "x" * 40, None, 7):
        assert uploads.presign_reply(bad, BASE, DID, 1765400000) is None
    evil = json.loads(json.dumps(reply))
    evil["result"]["4676.bin"]["url"] = evil["result"]["4676.bin"]["url"].replace("10.0.0.5", "8.8.8.8")
    try:
        guard.check_result(evil)
        assert False, "a public address passed"
    except guard.Denied:
        pass


def test_the_robot_answers_an_upload_address_query():
    b = FakeBroker()
    r = Robot(b, clock=lambda: 1765400000)
    r.upload_base = lambda: BASE
    b.push(f"/query/{DID}/u/m/eu/", json.dumps({"id": 7, "method": "_sync.gen_presigned_url",
                                                 "params": {"suffix": "tbz2"}}).encode())
    sent = [m for t, m in b.sent if t.startswith("/result/")]
    assert sent and sent[-1]["id"] == 7 and "tbz2" in sent[-1]["result"]


def test_uploads_are_stored_under_the_root_and_only_from_the_mower(tmp_path):
    ups = uploads.Uploads(tmp_path, lambda: "10.0.0.9")
    obj = "ali_dreame/2025/12/10/local/1_101010.json"
    assert run(ups.handle(req("PUT", f"/device-log/pack/000000/{obj}", b'{"map": []}')))[0] == 200
    assert (tmp_path / "uploads" / obj).read_bytes() == b'{"map": []}'
    assert run(ups.handle(req("GET", f"/device-log/pack/000000/{obj}")))[0] == 200  # a probe, never 405
    assert run(ups.handle(req("PUT", f"/device-log/pack/000000/{obj}", peer="10.0.0.8")))[0] == 403
    assert run(ups.handle(req("PUT", "/device-log/pack/000000/../../etc/x")))[0] == 400
    assert run(ups.handle(req("PUT", "/elsewhere/x")))[0] == 404
    assert not list(Path(tmp_path).rglob("*.part"))


def test_a_run_keeps_the_detail_file_the_mower_uploaded(tmp_path):
    store = Store(tmp_path)
    obj = "ali_dreame/2025/12/10/local/1_101010.json"
    (tmp_path / "uploads" / Path(obj).parent).mkdir(parents=True)
    (tmp_path / "uploads" / obj).write_text('{"map": [{"track": [[1, 2]]}], "result": 1}')
    store.keep_run({"at": 1765400000}, [], [], obj)
    store.keep_run({"at": 1765400001}, [], [], "../../outside")
    assert store.run(1765400000)["detail"]["result"] == 1 and "detail" not in store.run(1765400001)


def test_the_uploads_route_lists_and_returns_files(tmp_path):
    from mower_local.__main__ import GardenRoute
    store = Store(tmp_path)
    obj = "ali_dreame/2025/12/10/local/1_101010.0623.txt"
    (tmp_path / "uploads" / Path(obj).parent).mkdir(parents=True)
    (tmp_path / "uploads" / obj).write_bytes(b"log")
    route = GardenRoute(None, store)
    listing = run(route._uploads(None, NS(query=""), None))
    assert listing[1]["uploads"][0]["name"] == obj and listing[1]["uploads"][0]["bytes"] == 3
    assert run(route._uploads(None, NS(query=f"name={obj}"), None))[1] == b"log"
    assert run(route._uploads(None, NS(query="name=..%2F..%2Fx"), None))[0] == 404


def test_the_wifi_coverage_map_is_read_from_an_upload(tmp_path):
    from mower_local import entities
    data = [-60, 1, -70, -55, 1, 1]
    f = tmp_path / "uploads" / "a" / "x.0623.txt"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"data": data, "height": 3, "resolution": 2, "startX": -1400, "startY": -3000, "width": 2}))
    m = uploads.latest_wifi(tmp_path)
    assert (m["x0"], m["y0"], m["cell"], m["cols"], m["rows"]) == (-14000, -30000, 2000, 2, 3)
    assert m["dbm"] == [-60, None, -70, -55, None, None]
    (tmp_path / "uploads" / "a" / "y.json").write_text('{"map": []}')  # another kind of upload is skipped
    assert uploads.latest_wifi(tmp_path)["cols"] == 2
    f.write_text(json.dumps({"data": [1], "height": 3, "resolution": 2, "startX": 0, "startY": 0, "width": 2}))
    assert uploads.wifi_map(f) is None  # wrong length
    r = Robot(FakeBroker())
    assert entities.attributes(r)["wifi_signal"] == {}
    r.wifi_map = m
    assert entities.attributes(r)["wifi_signal"]["coverage_map"] == m and entities.card_extras(r)["wifi_map"] == m
