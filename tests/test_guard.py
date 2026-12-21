import time

import pytest

from core.storage import Library
from database.db_manager import Store


def test_guard(tmp_path):
    lib = Library(tmp_path / "files", Store(tmp_path / "db"))
    f = lib.root / "note.txt"
    f.write_text("original")
    lib.protect()
    try:
        with pytest.raises(PermissionError):
            f.unlink()
        assert f.read_text() == "original"
        lib.trash(f)
        ident, _ = lib.bin_rows()[0]
        with pytest.raises(PermissionError):
            (lib.bin / ident).unlink()
        assert lib.purge() == 0
        lib.restore(ident)
        assert f.read_text() == "original"
        lib.trash(f)
        lib.db.query("update retention set removed=?", time.time() - 31 * 86400)
        assert lib.purge() == 1
        assert not lib.bin_rows()
        assert lib.backup(lib.recovery, True) == 1
        assert f.read_text() == "original"
    finally:
        lib.release()


def test_backup_versions(tmp_path):
    lib = Library(tmp_path / "files", Store(tmp_path / "db"))
    f = lib.root / "test"
    f.write_text("one")
    try:
        lib.protect()
        f.write_text("second")
        lib.protect()
        assert (lib.recovery / "test").read_text() == "second"
        assert any(p.read_text() == "one" for p in lib.recovery.parent.rglob("test"))
    finally:
        lib.release()


def test_folder_and_restart(tmp_path):
    db = Store(tmp_path / "db")
    lib = Library(tmp_path / "root", db)
    folder = lib.root / "folder"
    folder.mkdir()
    (folder / "photo").write_bytes(b"data")
    lib.protect()
    lib.trash(folder)
    lib.release()
    lib = Library(tmp_path / "root", db)
    try:
        lib.protect()
        ident, _ = lib.bin_rows()[0]
        with pytest.raises(PermissionError):
            (lib.bin / ident / "photo").unlink()
        assert lib.purge() == 0
        lib.restore(ident)
        assert (folder / "photo").read_bytes() == b"data"
    finally:
        lib.release()


def test_phone_cannot_delete_original(tmp_path):
    from fastapi.testclient import TestClient

    from core.server import Bridge

    b = Bridge(tmp_path / "root", "127.0.0.1:8765", Store(tmp_path / "db"))
    f = b.folder / "note.txt"
    f.write_text("original")
    with TestClient(b.app, base_url=b.origin, client=("127.0.0.1", 1)) as client:
        headers = {"origin": b.origin, "x-key": b.code}
        key = client.post("/pair", headers=headers).json()
        b.approve(key, True)
        headers["x-key"] = key
        assert client.delete("/media?path=note.txt", headers=headers).status_code == 405
        assert client.post("/delete?path=note.txt", headers=headers).status_code == 404
        assert f.read_text() == "original"
