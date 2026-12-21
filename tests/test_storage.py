import pytest

from core.storage import Library
from database.db_manager import Store


def test_files(tmp_path):
    lib = Library(tmp_path / "root", Store(tmp_path / "db"))
    p = lib.root / "x.jpg"
    p.write_bytes(b"one")
    for name in ("../db", "C:/Windows", ".bin/a", "/etc", "abc:xyz"):
        with pytest.raises(ValueError):
            lib.path(name)
    lib.tag(p, "a")
    q = lib.move(p, lib.root / "y.jpg")
    assert lib.tags(q) == ["a"]
    lib.trash(q)
    assert not list(lib.scan())
    lib.restore(lib.bin_rows()[0][0])
    assert q.read_bytes() == b"one"
