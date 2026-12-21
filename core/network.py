import ipaddress

import psutil

TAILSCALE = ipaddress.ip_network("100.64.0.0/10")


def mobile(ip):
    return bool(ip) and ipaddress.ip_address(ip) in TAILSCALE


def interfaces() -> dict:
    result = {}
    vpn = {}
    stats = psutil.net_if_stats()
    for name, entries in psutil.net_if_addrs().items():
        if name not in stats or not stats[name].isup:
            continue
        for e in entries:
            if e.family == 2 and name.casefold() == "tailscale" and mobile(e.address):
                # The adapter has a /32, while peers use other tailnet addresses.
                vpn[e.address] = TAILSCALE
                continue
            if e.family == 2 and e.netmask:
                addr = ipaddress.ip_interface(f"{e.address}/{e.netmask}")
                if addr.ip.is_private and not addr.ip.is_loopback:
                    result[e.address] = addr.network
    result["127.0.0.1"] = ipaddress.ip_network("127.0.0.0/8")
    result.update(vpn)
    return result
