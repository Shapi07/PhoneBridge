import pytest
from fastapi.testclient import TestClient

from core.security import safe
from core.server import Bridge


@pytest.mark.parametrize(
    "name", ["../a", "..\\x", "NUL.jpg", "a:b", "a.", "COM1", "x/aa", ""]
)
def test_paths(name):
    with pytest.raises(ValueError):
        safe(name)


def test_session(tmp_path):
    b = Bridge(tmp_path, "127.0.0.1:8090")
    url = "http://" + b.host
    with TestClient(b.app, base_url=url, client=("127.0.0.1", 123)) as c:
        h = {"origin": url, "x-key": b.code}
        key = c.post("/pair", headers=h).json()
        h["x-key"] = key
        assert c.post("/upload?name=x", headers=h, content=b"x").status_code == 403
        b.devices[key]["allowed"] = True
        for i in range(2):
            assert c.post("/upload?name=x", headers=h, content=b"hello").is_success
        assert (tmp_path / "x (1)").read_bytes() == b"hello"
        b.files["abc"] = tmp_path / "x"
        assert c.post("/get/abc", headers=h).content == b"hello"
        assert c.post("/get/unknown", headers=h).status_code == 404
        assert c.post("/text", headers=h, content="hi").is_success
        assert b.messages[-1].endswith("hi")
        b.devices.clear()
        assert c.post("/get/abc", headers=h).status_code == 403
