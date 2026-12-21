import json
import time

from fastapi.testclient import TestClient

from core.server import Bridge
from database.db_manager import Store


def test_protected_preferences(tmp_path):
    store = Store(tmp_path / "db")
    store.query(
        "insert into prefs values(1,?)",
        json.dumps({"lang": "Русский", "pin": "815729", "tls": False}),
    )
    cfg = store.settings()
    assert cfg["tls"] and cfg["lang"] == "Русский" and cfg["pin"] == "815729"
    assert "pin" not in json.loads(store.query("select value from prefs")[0][0])
    assert Store(store.path).settings()["pin"] == "815729"
    store.save({"tls": False})
    assert not store.settings()["tls"]
    assert not store.settings().get("pin")


def test_scoped_approval(tmp_path):
    db = Store(tmp_path / "db")
    b = Bridge(tmp_path / "storage", "127.0.0.1:8123", db, tls=True)
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 1)) as c:
        h = {"origin": b.origin, "x-key": b.code}
        result = c.post("/pair", headers=h)
        assert "Secure" in result.headers["set-cookie"]
        k = result.json()
        b.approve(k, True)
        ident = b.devices[k]["device_id"]
        assert db.autologin(ident, b.folder)[1]
        assert not db.autologin(ident, tmp_path / "different")
        b.devices["second"] = dict(b.devices[k])
        b.approve(k, False)
        assert not b.devices["second"]["storage"]
        db.query("update saved_devices set trusted_until=?", int(time.time()) - 5)
        assert not db.autologin(ident, b.folder)


def test_secure_defaults(tmp_path):
    assert Store(tmp_path / "db").settings()["tls"]


def test_network_modes_do_not_share_trust(tmp_path, monkeypatch):
    import ipaddress

    monkeypatch.setattr(
        "core.server.interfaces",
        lambda: {"192.168.1.2": ipaddress.ip_network("192.168.1.0/24")},
    )
    db = Store(tmp_path / "db")
    folder = tmp_path / "storage"
    for tls in (False, True):
        b = Bridge(folder, "192.168.1.2:8443", db, pin="123123", tls=tls)
        assert b.remember_browser is tls
        assert b.pin == ("123123" if tls else "")
        with TestClient(b.app, base_url=b.origin, client=("192.168.1.8", 1)) as c:
            h = {"origin": b.origin}
            first = c.post("/pair", headers={**h, "x-key": b.code})
            assert first.status_code == 200
            key = first.json()
            b.approve(key, True)
            ident = b.devices[key]["device_id"]
            assert bool(db.autologin(ident, folder)) is tls
            assert c.post("/bye", headers={**h, "x-key": key}).is_success
            restored = c.post("/pair", headers=h)
            if tls:
                assert (
                    b.valid(restored.json()) and b.devices[restored.json()]["storage"]
                )
            else:
                assert not restored.is_success and not c.cookies
