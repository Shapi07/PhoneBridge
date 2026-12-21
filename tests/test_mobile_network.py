from types import SimpleNamespace

from fastapi.testclient import TestClient

from core import network
from core.server import Bridge


def test_mobile_pair(monkeypatch, tmp_path):
    local = "100.90.1.2"
    adapters = {
        name: [SimpleNamespace(family=2, address=ip, netmask="255.255.255.255")]
        for name, ip in [("Cellular", "100.67.1.1"), ("Tailscale", local)]
    }
    monkeypatch.setattr(network.psutil, "net_if_addrs", lambda: adapters)
    monkeypatch.setattr(network.psutil, "net_if_stats",
                        lambda: {n: SimpleNamespace(isup=True) for n in adapters})
    assert list(network.interfaces()) == ["127.0.0.1", local]
    b = Bridge(tmp_path, local + ":8765", tls=True)
    for ip, status in [("192.168.8.4", 403), ("100.122.2.3", 200)]:
        with TestClient(b.app, base_url=b.origin, client=(ip, 1)) as c:
            r = c.post("/pair", headers={"Origin": b.origin, "X-Key": b.token})
            assert r.status_code == status
            if status == 200:
                assert not b.devices[r.json()]["allowed"]
