"""Keep a real browser tab open while replacing the entire server instance."""

import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

from core.server import Bridge
from database.db_manager import Store


def run():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        proc = None
        for first in (True, False):
            b = Bridge(root / "files", f"127.0.0.1:{port}", Store(root / "db"))
            marker = root / ("first.txt" if first else "second.txt")
            marker.write_text("test")
            b.files["test"] = marker
            server = uvicorn.Server(
                uvicorn.Config(
                    b.app,
                    host="127.0.0.1",
                    port=port,
                    proxy_headers=False,
                    ws="websockets-sansio",
                    access_log=False,
                )
            )
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()
            try:
                for _ in range(150):
                    if server.started:
                        break
                    time.sleep(0.05)
                assert server.started
                if first:
                    proc = subprocess.Popen(
                        [
                            "node",
                            "tests/restart.cjs",
                            b.origin + "#" + b.token,
                            str(root / "ready"),
                        ]
                    )
                    for _ in range(300):
                        if (root / "ready").exists() or proc.poll() is not None:
                            break
                        for key, d in b.devices.copy().items():
                            if not d["allowed"]:
                                b.approve(key, True)
                        time.sleep(0.1)
                    assert (root / "ready").exists()
                else:
                    assert proc.wait(timeout=35) == 0
                    assert len(b.db.saved_devices()) == 1
                    print("Browser restored the session after a server restart")
            finally:
                server.should_exit = True
                thread.join(5)
                assert not thread.is_alive()


if __name__ == "__main__":
    run()
