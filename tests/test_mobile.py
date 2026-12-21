from fastapi.testclient import TestClient

from core.server import Bridge
from core.storage import Library
from database.db_manager import Store


def test_permission_range(tmp_path):
    lib = Library(tmp_path / "store", Store(tmp_path / "db"))
    (lib.root / "movie.mp4").write_bytes(b"0123456789")
    b = Bridge(lib.root, "127.0.0.1:8080", lib.db)
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 8)) as c:
        h = {"origin": b.origin, "x-key": b.code}
        k = c.post("/pair", headers=h).json()
        h["x-key"] = k
        b.devices[k]["allowed"] = True
        assert c.post("/list", headers=h).status_code == 403
        b.devices[k]["storage"] = True
        assert c.post("/list", headers=h).json()[0][0] == "movie.mp4"
        r = c.get("/media?path=movie.mp4", headers={"range": "bytes=2-4"})
        assert r.status_code == 206 and r.content == b"234"
        b.devices.clear()
        assert c.get("/media?path=movie.mp4").status_code == 403
