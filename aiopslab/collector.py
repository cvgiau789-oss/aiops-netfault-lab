"""Collector: thu bang chung KHONG phu thuoc vao loi (cung mot bo lenh cho moi lan chay).
Chi lenh doc (show) trong whitelist; ping tu PC la probe chu dong (khong doi cau hinh).
"""
import re
import time

from lab import dev, pc, retry, _clean

from .common import SERVER_IP, iso, utcnow

# Whitelist lenh show (chi doc). Moi lenh phai bat dau bang "show ".
BATTERY = {
    "R1": [
        "show ip interface brief",
        "show ip ospf neighbor",
        "show ip route",
        "show ip interface | include line protocol|Inbound|MTU is",
        "show access-lists",
        "show ip dhcp pool",
        "show ip dhcp server statistics",
        "show running-config | include excluded-address",
    ],
    "R2": [
        "show ip interface brief",
        "show ip ospf neighbor",
        "show ip route",
        "show ip interface | include line protocol|Inbound|MTU is",
        "show access-lists",
    ],
    "SW": [
        "show vlan brief",
        "show interfaces trunk",
        "show interfaces status",
    ],
}
LOG_CMD = "show logging | include %"
PROBES = {
    "PC5": ["show ip", "ping 10.10.10.1 -c 2", f"ping {SERVER_IP} -c 2", "ping server.lab.local -c 2"],
    "PC6": ["show ip", "ping 10.10.20.1 -c 2", f"ping {SERVER_IP} -c 2", "ping server.lab.local -c 2"],
}

assert all(c.startswith("show ") for cmds in BATTERY.values() for c in cmds)


@retry
def collect_device(name):
    items = []
    with dev(name) as c:
        for cmd in BATTERY[name] + [LOG_CMD]:
            t = utcnow()
            out, _ = c.cmd(cmd, 25)
            items.append({"source": "log" if cmd == LOG_CMD else "show", "device": name, "cmd": cmd,
                          "t": iso(t), "text": _clean(out, cmd)})
    return items


def collect_probes():
    items = []
    for p, cmds in PROBES.items():
        for cmd in cmds:
            t = utcnow()
            out = pc(p, cmd, timeout=30)
            items.append({"source": "probe", "device": p, "cmd": cmd, "t": iso(t), "text": out})
    return items


def collect_all():
    t0 = utcnow()
    items = []
    for name in ("R1", "R2", "SW"):
        items += collect_device(name)
    items += collect_probes()
    return {"t_collect_start": iso(t0), "t_collect_end": iso(utcnow()), "items": items}
