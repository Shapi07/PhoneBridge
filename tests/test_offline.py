from fastapi.testclient import TestClient
from core.server import Bridge
from database.db_manager import Store


def test_offline_routes(tmp_path):
    b = Bridge(tmp_path / "storage", "127.0.0.1:8383", Store(tmp_path / "db"))
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 1)) as c:
        sw = c.get("/sw.js")
        assert sw.status_code == 200
        assert "javascript" in sw.headers["content-type"]
        assert c.get("/web/manifest.webmanifest").json()["start_url"] == "/"
        assert b.token not in sw.text and b.token not in c.get("/").text
        assert c.get("/media?path=secret.txt&save=true").status_code == 403
        assert c.get("/offline/secret").status_code == 404
        (b.folder / "a.txt").write_bytes(b"123")
        h = {"origin": b.origin, "x-key": b.code}
        k = c.post("/pair", headers=h).json()
        h["x-key"] = k
        query = "/offline-info?path=a.txt"
        assert c.post(query, headers=h).status_code == 403
        b.approve(k)
        assert c.post(query, headers=h).status_code == 403
        b.approve(k, True)
        assert c.post("/offline-info?path=../history.db", headers=h).status_code == 400
        assert c.post(query, headers=h).json()["size"] == 3
        b.devices.clear()
        assert c.post(query, headers=h).status_code == 403
