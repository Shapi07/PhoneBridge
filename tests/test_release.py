import hashlib
import socket
import subprocess
import threading
import time

import httpx
import uvicorn
from PIL import Image
from websockets.sync.client import connect

from core.media import imageio_ffmpeg, inspect_media
from core.server import Bridge
from core.storage import Library
from database.db_manager import Store


def test_thumbnails(tmp_path):
    p = tmp_path / "photo.png"
    Image.new("RGB", (640, 480), "blue").save(p)
    data = p.read_bytes()
    thumb, info = inspect_media(p, tmp_path / "cache")
    assert (
        thumb.stat().st_size
        and info["resolution"] == "640 × 480"
        and data == p.read_bytes()
    )
    movie = tmp_path / "film.mp4"
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-loop",
            "1",
            "-i",
            str(p),
            "-t",
            "1",
            "-pix_fmt",
            "yuv420p",
            str(movie),
        ],
        check=True,
    )
    thumb, info = inspect_media(movie, tmp_path / "cache")
    assert thumb.is_file() and info["seconds"] == 1


def test_real_server(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    root = tmp_path / "root"
    b = Bridge(root, "127.0.0.1:" + str(port), Store(tmp_path / "test.db"))
    server = uvicorn.Server(
        uvicorn.Config(
            b.app,
            host="127.0.0.1",
            port=port,
            ws="websockets-sansio",
            proxy_headers=False,
        )
    )
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        with httpx.Client(base_url=b.origin, trust_env=False, timeout=30) as c:
            assert "PhoneBridge" in c.get("/").text
            h = {"Origin": b.origin, "X-Key": b.token}
            assert (
                c.post("/pair", headers={**h, "Origin": "http://other"}).status_code
                == 403
            )
            k = c.post("/pair", headers=h).json()
            h["X-Key"] = k
            with connect("ws://" + b.host + "/live", origin=b.origin, proxy=None) as ws:
                ws.send(k)
                assert "pending" in ws.recv(4)
                b.devices[k]["allowed"] = True
                assert "storage" in ws.recv(4)
                block = b"12345678" * 131072
                expected = hashlib.sha256()

                def content():
                    for _ in range(128):
                        expected.update(block)
                        yield block

                res = c.post(
                    "/upload?name=test.mp4",
                    content=content(),
                    headers={**h, "Content-Length": str(128 * len(block))},
                )
                assert res.json() == expected.hexdigest()
                b.files["id"] = root / "test.mp4"
                got = hashlib.sha256()
                with c.stream(
                    "POST", "/get/id", headers={"Origin": b.origin}, data={"key": k}
                ) as down:
                    for chunk in down.iter_bytes():
                        got.update(chunk)
                assert got.digest() == expected.digest()
                assert c.post("/bye", headers=h).is_success
    finally:
        server.should_exit = True
        t.join(5)


def test_backup(tmp_path):
    lib = Library(tmp_path / "storage", Store(tmp_path / "db"))
    a = lib.root / "a"
    a.write_bytes(b"123")
    (lib.root / "b").write_bytes(b"123")
    assert len(lib.duplicates()) == 1
    out = tmp_path / "backup"
    assert lib.backup(out) == 2
    assert lib.backup(out) == 0
    lib.trash(a)
    assert lib.backup(out, True) == 1
    assert a.read_bytes() == b"123"
