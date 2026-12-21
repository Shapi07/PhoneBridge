import asyncio

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from core.server import Bridge
from core.transfer import Transfer


def test_pin_and_disk(tmp_path, monkeypatch):
    b = Bridge(tmp_path, "127.0.0.1:8001")
    h = {"origin": b.origin, "x-key": b.code}
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 100)) as c:
        k = c.post("/pair", headers=h).json()
        b.devices[k]["allowed"] = True
        monkeypatch.setattr(
            "core.transfer.shutil.disk_usage", lambda _: type("Disk", (), {"free": 1})
        )
        assert (
            c.post(
                "/upload?name=x", content=b"hello", headers={**h, "x-key": k}
            ).status_code
            == 507
        )
        assert list(tmp_path.iterdir()) == []
        for _ in range(5):
            assert c.post("/pair", headers={**h, "x-key": "bad"}).status_code == 403
        assert c.post("/pair", headers=h).status_code == 429


def test_disconnect(tmp_path):
    b = Bridge(tmp_path, "127.0.0.1:8001")
    b.devices["a"] = dict(allowed=True, ip="127.0.0.1", expires=float("inf"))

    class Source:
        async def stream(self):
            yield b"one"
            b.devices.clear()
            yield b"two"

    with pytest.raises(HTTPException):
        asyncio.run(Transfer(b, "a", tmp_path / "x", 6, "down").receive(Source()))
    assert not b.active and not list(tmp_path.iterdir())


def test_storage_root_link(tmp_path):

    from core.storage import Library
    from database.db_manager import Store

    other = tmp_path / "other"
    other.mkdir()
    link = tmp_path / "storage"
    import _winapi

    try:
        _winapi.CreateJunction(str(other), str(link))
    except PermissionError:
        pytest.skip("Junction blocked by Windows sandbox")
    with pytest.raises(ValueError):
        Library(link, Store(tmp_path / "db"))


def test_sender_checksum(tmp_path):
    b = Bridge(tmp_path, "127.0.0.1:8030")
    h = {"origin": b.origin, "x-key": b.code}
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 100)) as c:
        k = c.post("/pair", headers=h).json()
        b.devices[k]["allowed"] = True
        h.update({"x-key": k, "x-sha256": "0" * 64})
        assert (
            c.post("/upload?name=x", content=b"changed", headers=h).status_code == 422
        )
        assert list(tmp_path.iterdir()) == []
