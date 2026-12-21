import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

from core.server import Bridge
from database.db_manager import Store

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        b = Bridge(
            root / "library", "127.0.0.1:18462", Store(root / "db"), pin="815729"
        )
        file = root / "desk.txt"
        file.write_bytes(b"pc")
        b.files["local"] = file
        s = uvicorn.Server(
            uvicorn.Config(
                b.app,
                host="127.0.0.1",
                port=18462,
                proxy_headers=False,
                access_log=False,
                ws="websockets-sansio",
            )
        )
        t = threading.Thread(target=s.run, daemon=True)
        t.start()
        try:
            for _ in range(100):
                if s.started:
                    break
                time.sleep(0.05)
            assert s.started
            proc = subprocess.Popen(
                ["node", "tests/mobile.cjs", b.origin + "#" + b.token]
            )
            while proc.poll() is None:
                for key, d in b.devices.copy().items():
                    if d.get("seen") and not d["allowed"]:
                        assert not b.db.saved_devices(), "Repeated approval requested"
                        b.approve(key, True)
                        b.rename_device(d["device_id"], "Test browser")
                time.sleep(0.1)
            assert proc.returncode == 0
            assert (b.folder / "phone.txt").read_bytes() == b"mobile"
            assert (b.folder / "Travel").is_dir()
            assert (b.folder / "retry.bin").read_bytes() == b"*" * 4500000
            assert b.messages[-1].endswith("Hello")
            assert len(b.db.saved_devices()) == 1
            print("Mobile viewport and reconnect OK")
        finally:
            s.should_exit = True
            t.join(5)
