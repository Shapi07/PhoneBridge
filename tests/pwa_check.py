import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

from core.server import Bridge
from core.media import imageio_ffmpeg
from database.db_manager import Store


def run():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        b = Bridge(root / "files", f"127.0.0.1:{port}", Store(root / "history.db"))
        movie = b.folder / "sample.mp4"
        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=teal:s=320x240:d=1",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                str(movie),
            ],
            check=True,
        )
        padding = 2097156 - movie.stat().st_size
        with movie.open("ab") as f:
            f.write(
                padding.to_bytes(4, "big") + b"free" + b"a" * (padding - 12) + b"bcde"
            )
        note = root / "note.txt"
        note.write_text("first")
        b.files["doc"] = note
        s = uvicorn.Server(
            uvicorn.Config(
                b.app,
                host="127.0.0.1",
                port=port,
                proxy_headers=False,
                ws="websockets-sansio",
                access_log=False,
            )
        )
        thread = threading.Thread(target=s.run, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if s.started:
                    break
                time.sleep(0.05)
            assert s.started
            proc = subprocess.Popen(
                ["node", "tests/pwa.cjs", b.origin + "#" + b.token, str(root)]
            )
            for _ in range(1400):
                if proc.poll() is not None:
                    break
                for key, d in b.devices.copy().items():
                    if d.get("seen") and not d["allowed"]:
                        assert not b.db.saved_devices()
                        b.approve(key, True)
                if (root / "stop").exists():
                    s.should_exit = True
                    thread.join(5)
                    assert not thread.is_alive()
                    (root / "stopped").touch()
                    break
                time.sleep(0.05)
            assert proc.wait(timeout=50) == 0
            assert (
                movie.stat().st_size == 2097156
                and note.read_text() == "updated offline note"
            )
        finally:
            s.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    run()
