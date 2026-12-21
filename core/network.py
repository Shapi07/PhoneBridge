import ipaddress

import psutil


def interfaces() -> dict:
    result = {}
    for name, entries in psutil.net_if_addrs().items():
        if not psutil.net_if_stats()[name].isup:
            continue
        for e in entries:
            if e.family == 2 and e.netmask:
                addr = ipaddress.ip_interface(f"{e.address}/{e.netmask}")
                if addr.ip.is_private and not addr.ip.is_loopback:
                    result[e.address] = addr.network
    result["127.0.0.1"] = ipaddress.ip_network("127.0.0.0/8")
    return result
