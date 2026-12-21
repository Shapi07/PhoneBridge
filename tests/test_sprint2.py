import hashlib
import ssl
import time

import pytest
from fastapi.testclient import TestClient

from core.server import Bridge
from database.db_manager import Store


def test_https(tmp_path):
    from core.tls import identity

    cert, key, ca = identity(tmp_path, "127.0.0.1")
    assert (cert, key, ca) == identity(tmp_path, "127.0.0.1")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    b = Bridge(tmp_path, "127.0.0.1:8888", tls=True)
    assert b.origin.startswith("https://")
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 1234)) as c:
        assert "wss://" in c.get("/").headers["content-security-policy"]
        assert (
            c.post(
                "/pair",
                headers={"origin": b.origin.replace("https", "http"), "x-key": b.code},
            ).status_code
            == 403
        )


def test_resume(tmp_path):
    b = Bridge(tmp_path / "storage", "127.0.0.1:8888", Store(tmp_path / "db"))
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 1234)) as c:
        h = {"origin": b.origin, "x-key": b.code}
        key = c.post("/pair", headers=h).json()
        h.update({"x-key": key, "x-sha256": hashlib.sha256(b"abcdef").hexdigest()})
        url = "/resume?name=a.txt&size=6"
        assert c.post(url, headers=h).status_code == 403
        b.devices[key]["allowed"] = True
        assert c.post(url, headers=h).json() == 0
        assert c.post(url + "&offset=0", headers=h, content=b"abc").json() == 3
        assert not list(b.lib.scan())
        assert c.post(url, headers=h).json() == 3
        assert c.post(url + "&offset=0", headers=h, content=b"abc").status_code == 409
        assert c.post(url + "&offset=3", headers=h, content=b"def").json() == 6
        assert (b.folder / "a.txt").read_bytes() == b"abcdef"
        assert (
            c.post(url + "&offset=0", headers=h, content=b"broken").status_code == 422
        )
        assert not (b.folder / "a (1).txt").exists()


def test_vault(tmp_path):
    from cryptography.exceptions import InvalidTag

    from core.vault import Vault

    v = Vault(tmp_path / "private")
    pw = "long password for test"
    v.unlock(pw)
    p = tmp_path / "secret photo.png"
    p.write_bytes(b"private-data" * 200000)
    item = v.add(p)
    assert v.entries() == [(item, p.name)]
    for f in v.root.iterdir():
        assert (
            b"private-data" not in f.read_bytes()
            and b"secret photo" not in f.read_bytes()
        )
    v.lock()
    with pytest.raises(PermissionError):
        v.entries()
    with pytest.raises(InvalidTag):
        v.unlock("wrong password")
    v.unlock(pw)
    out = tmp_path / "out"
    v.export(item, out)
    assert out.read_bytes() == p.read_bytes()
    with pytest.raises(FileExistsError):
        v.export(item, out)
    f = v.root / item
    data = f.read_bytes()
    f.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
    with pytest.raises(InvalidTag):
        v.export(item, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    v.deadline = time.monotonic() - 1
    with pytest.raises(PermissionError):
        v.entries()
