from fastapi.testclient import TestClient

from core.server import Bridge
from database.db_manager import Store


def test_saved_browser(tmp_path):
    db = Store(tmp_path / "phone.db")

    def server():
        return Bridge(tmp_path / "storage", "127.0.0.1:8272", Store(db.path))

    def pair(b, c):
        return c.post("/pair", headers={"origin": b.origin, "x-key": b.code}).json()

    b = server()
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 1)) as c:
        key = pair(b, c)
        assert db.saved_devices() == []
        b.approve(key, True)
        b.rename_device(b.devices[key]["device_id"], "My phone")
        assert c.post(
            "/upload?name=test.txt",
            content=b"123",
            headers={"origin": b.origin, "x-key": key},
        ).is_success
        cookies = c.cookies
        assert c.post("/bye", headers={"origin": b.origin, "x-key": key}).is_success
    b = server()
    with TestClient(
        b.app, base_url=b.origin, client=("127.0.0.2", 2), cookies=cookies
    ) as c:
        key = c.post("/pair", headers={"origin": b.origin}).json()
        assert b.valid(key)
        d = b.devices[key]
        assert d["name"] == "My phone" and d["storage"]
        b.approve(key, False)
        rows = db.saved_devices()
        assert len(rows) == 1
        assert rows[0][1:4] == ("My phone", "Browser", "127.0.0.2")
        assert rows[0][-2:] == (1, 3)
        assert c.post("/bye", headers={"origin": b.origin, "x-key": key}).is_success
        key = pair(b, c)
        assert b.valid(key) and not b.devices[key]["storage"]
        original = c.cookies.get("pb_device")
        c.cookies.clear()
        for _ in range(6):
            assert c.post("/pair", headers={"origin": b.origin}).status_code == 403
        other = pair(b, c)
        assert b.devices[other]["device_id"] != d["device_id"]
        b.forget_device(d["device_id"])
        assert not b.valid(key) and not db.saved_devices()
        c.cookies.clear()
        c.cookies.set("pb_device", original)
        assert c.post("/pair", headers={"origin": b.origin}).status_code == 403
        assert not b.valid(pair(b, c))
        assert db.query("select name from history") == [("test.txt",)]


def test_upgrade_and_reconnect_without_storage(tmp_path):
    import hashlib
    import sqlite3

    path = tmp_path / "old.db"
    raw = "existing-browser-cookie"
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE saved_devices(id TEXT PRIMARY KEY,name TEXT,kind TEXT,ip TEXT,last_connected TEXT,files INTEGER,bytes INTEGER)"
        )
        conn.execute(
            "INSERT INTO saved_devices VALUES(?,?,?,?,?,?,?)",
            (
                hashlib.sha256(raw.encode()).hexdigest(),
                "Phone",
                "iPhone",
                "127.0.0.1",
                "2026-12-20",
                3,
                500,
            ),
        )
    conn.close()
    b = Bridge(tmp_path / "storage", "127.0.0.1:8272", Store(path))
    with TestClient(
        b.app, base_url=b.origin, client=("127.0.0.1", 1), cookies={"pb_device": raw}
    ) as c:
        h = {"origin": b.origin}
        assert c.post("/pair", headers={"origin": "http://other"}).status_code == 403
        assert c.post("/pair", headers=h).status_code == 403
        assert b.db.saved_devices()[0][-2:] == (3, 500)
        c.cookies.clear()
        k = c.post("/pair", headers={**h, "x-key": b.code}).json()
        assert not b.valid(k)
        b.approve(k)
        assert b.valid(k) and not b.devices[k]["storage"]
        assert c.post("/list", headers={**h, "x-key": k}).status_code == 403
        for _ in range(20):
            assert c.post("/pair", headers=h).json() == k
        assert len(b.devices) == 1
        b.blocked.add("127.0.0.1")
        assert not b.valid(k)
        assert c.post("/pair", headers=h).status_code == 403
