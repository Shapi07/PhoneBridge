import socket
import ssl
import threading
import time

import httpx
import pytest
import uvicorn
from websockets.sync.client import connect

from core.server import Bridge
from core.tls import identity


def test_tls_socket(tmp_path):
    cert, key, ca = identity(tmp_path, "127.0.0.1")
    ctx = ssl.create_default_context(cadata=ca.read_bytes())
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    b = Bridge(tmp_path, f"127.0.0.1:{port}", tls=True)
    server = uvicorn.Server(
        uvicorn.Config(
            b.app,
            host="127.0.0.1",
            port=port,
            ssl_certfile=str(cert),
            ssl_keyfile=str(key),
            ws="websockets-sansio",
        )
    )
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started
        with pytest.raises(httpx.ConnectError):
            httpx.get(b.origin, trust_env=False)
        with httpx.Client(base_url=b.origin, verify=ctx, trust_env=False) as c:
            assert c.get("/").status_code == 200
            k = c.post("/pair", headers={"origin": b.origin, "x-key": b.token}).json()
        with connect(
            "wss://" + b.host + "/live", origin=b.origin, ssl=ctx, proxy=None
        ) as ws:
            ws.send(k)
            assert "pending" in ws.recv(3)
    finally:
        server.should_exit = True
        t.join(5)
