#!/usr/bin/env python3
"""Kiem tra kha thi 6 loai loi tren testbed (Week 1 feasibility).
Moi loi: kiem tra sach -> inject -> cho -> thu bang chung (log/show/ping) -> rollback -> kiem tra sach.
Rollback luon chay (finally). Ket qua luu vao results/feasibility/<ten>.txt
Dung: python3 feas.py baseline | all | <ten_loi>
"""
import json, os, re, sys, time
from lab import cfg, pc, show, tail

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "feasibility")
GOLD = os.path.join(HERE, "baseline")
os.makedirs(OUT, exist_ok=True)
os.makedirs(GOLD, exist_ok=True)
SRV = "10.10.30.10"


def clean():
    """Trang thai sach: OSPF FULL x2, PC5/PC6 co IP va ping duoc Server."""
    st = {}
    st["ospf_full"] = show("R1", "show ip ospf neighbor").count("FULL")
    for p in ("PC5", "PC6"):
        ip = pc(p, "show ip")
        m = re.search(r"IP/MASK\s*:\s*(\S+)", ip)
        st[p + "_ip"] = m.group(1) if m else "?"
        out = pc(p, f"ping {SRV} -c 2")
        st[p + "_ping_ok"] = out.count("bytes from")
    st["clean"] = (st["ospf_full"] == 2 and st["PC5_ping_ok"] >= 1 and st["PC6_ping_ok"] >= 1)
    return st


def run_fault(name, inject, evidence, rollback, wait=30, settle=45):
    log = []

    def L(s=""):
        log.append(s)
        print(s, flush=True)

    L(f"### FAULT {name}  {time.strftime('%Y-%m-%d %H:%M:%S')}")
    pre = clean()
    L("PRE  " + json.dumps(pre))
    if not pre["clean"]:
        L("!! Khong sach truoc khi inject, bo qua")
        open(os.path.join(OUT, name + ".txt"), "w").write("\n".join(log))
        return
    try:
        t0 = time.strftime("%H:%M:%S")
        L(f"INJECT start {t0}")
        inject(L)
        L(f"INJECT done  {time.strftime('%H:%M:%S')}; cho {wait}s")
        time.sleep(wait)
        for title, fn in evidence:
            try:
                L(f"--- bang chung: {title}")
                L(fn())
            except Exception as e:  # noqa
                L(f"!! loi thu bang chung: {e}")
    finally:
        L("ROLLBACK")
        try:
            rollback(L)
        except Exception as e:  # noqa
            L(f"!! ROLLBACK LOI: {e}")
        time.sleep(settle)
        post = clean()
        L("POST " + json.dumps(post))
        if not post["clean"]:
            L("!! CHUA SACH SAU ROLLBACK, can kiem tra tay")
    open(os.path.join(OUT, name + ".txt"), "w").write("\n".join(log))


def logs(dev_, pattern):
    return lambda: tail(show(dev_, f"show logging | include {pattern}"), 15)


def f_link_failure():
    run_fault(
        "link_failure",
        lambda L: L(str(cfg("R2", ["interface GigabitEthernet0/1", "shutdown"]))),
        [
            ("R2 syslog", logs("R2", "LINK|LINEPROTO|OSPF")),
            ("R1 route toi 10.10.30.0", lambda: show("R1", "show ip route 10.10.30.0")),
            ("PC5 ping Server", lambda: pc("PC5", f"ping {SRV} -c 2")),
        ],
        lambda L: L(str(cfg("R2", ["interface GigabitEthernet0/1", "no shutdown"]))),
        wait=25,
    )


def f_ospf_flap():
    def inject(L):
        for i in range(3):
            cfg("R1", ["interface GigabitEthernet0/2", "shutdown"])
            time.sleep(8)
            cfg("R1", ["interface GigabitEthernet0/2", "no shutdown"])
            time.sleep(12)
        L("3 chu ky shut/no shut tren R1 Gi0/2")

    run_fault(
        "ospf_flapping",
        inject,
        [
            ("R1 OSPF log", logs("R1", "OSPF")),
            ("R1 neighbor", lambda: show("R1", "show ip ospf neighbor")),
        ],
        lambda L: L(str(cfg("R1", ["interface GigabitEthernet0/2", "no shutdown"]))),
        wait=10,
    )


def f_vlan():
    run_fault(
        "vlan_misconfig",
        lambda L: L(str(cfg("SW", ["interface GigabitEthernet0/1", "switchport access vlan 30"]))),
        [
            ("SW syslog", logs("SW", "%")),
            ("SW show vlan brief", lambda: show("SW", "show vlan brief")),
            ("PC5 ping gateway", lambda: pc("PC5", "ping 10.10.10.1 -c 2")),
            ("PC5 ping Server", lambda: pc("PC5", f"ping {SRV} -c 2")),
        ],
        lambda L: (
            L(str(cfg("SW", ["interface GigabitEthernet0/1", "switchport access vlan 10", "exit", "no vlan 30"]))),
            time.sleep(5),
            pc("PC5", "ip dhcp", 30),
        ),
        wait=15,
    )


def f_acl():
    inj = [
        "ip access-list extended FAULT-ACL",
        f"deny icmp 10.10.10.0 0.0.0.255 host {SRV} log",
        "permit ip any any",
        "exit",
        "interface GigabitEthernet0/1.10",
        "ip access-group FAULT-ACL in",
    ]
    rb = ["interface GigabitEthernet0/1.10", "no ip access-group FAULT-ACL in", "exit", "no ip access-list extended FAULT-ACL"]
    run_fault(
        "acl_block",
        lambda L: L(str(cfg("R1", inj))),
        [
            ("PC5 ping Server (bi chan)", lambda: pc("PC5", f"ping {SRV} -c 3")),
            ("PC6 ping Server (khong bi)", lambda: pc("PC6", f"ping {SRV} -c 2")),
            ("R1 access-list counters", lambda: show("R1", "show access-lists FAULT-ACL")),
            ("R1 syslog ACL", logs("R1", "SEC|ACCESS")),
        ],
        lambda L: L(str(cfg("R1", rb))),
        wait=10,
    )


def f_dhcp():
    def inject(L):
        L(str(cfg("R1", ["ip dhcp excluded-address 10.10.10.11 10.10.10.254"])))
        show("R1", "clear ip dhcp binding 10.10.10.11")
        L(pc("PC5", "ip dhcp -x", 15))       # -x = release (VPCS), -r = renew
        L(pc("PC5", "ip dhcp", 40))

    run_fault(
        "dhcp_exhaustion",
        inject,
        [
            ("PC5 show ip", lambda: pc("PC5", "show ip")),
            ("R1 dhcp pool", lambda: show("R1", "show ip dhcp pool VLAN10")),
            ("R1 dhcp server statistics", lambda: show("R1", "show ip dhcp server statistics")),
            ("R1 dhcp log", logs("R1", "DHCP")),
        ],
        lambda L: (
            L(str(cfg("R1", ["no ip dhcp excluded-address 10.10.10.11 10.10.10.254"]))),
            pc("PC5", "ip dhcp", 40),
        ),
        wait=5,
    )


def f_duplex():
    run_fault(
        "duplex_mismatch",
        lambda L: L(str(cfg("R1", ["interface GigabitEthernet0/2", "duplex half"]))),
        [
            ("R1 Gi0/2 duplex/loi", lambda: show("R1", "show interfaces GigabitEthernet0/2 | include uplex|errors|CRC|collisions")),
            ("R1 running-config Gi0/2", lambda: show("R1", "show running-config interface GigabitEthernet0/2")),
            ("R1 syslog", logs("R1", "DUPLEX|LINK|CDP")),
        ],
        lambda L: L(str(cfg("R1", ["interface GigabitEthernet0/2", "duplex auto"]))),
        wait=15,
    )


def f_mtu():
    def inject(L):
        # MTU chi duoc OSPF kiem tra luc hinh thanh adjacency -> doi MTU roi bounce interface
        L(str(cfg("R1", ["interface GigabitEthernet0/2", "ip mtu 1400", "shutdown"])))
        time.sleep(3)
        L(str(cfg("R1", ["interface GigabitEthernet0/2", "no shutdown"])))

    run_fault(
        "mtu_mismatch",
        inject,
        [
            ("R1 OSPF neighbor", lambda: show("R1", "show ip ospf neighbor")),
            ("R1 OSPF interface Gi0/2", lambda: show("R1", "show ip ospf interface brief")),
            ("R1 OSPF log", logs("R1", "OSPF")),
            ("R2 OSPF log", logs("R2", "OSPF")),
        ],
        lambda L: L(str(cfg("R1", ["interface GigabitEthernet0/2", "no ip mtu"]))),
        wait=60,
        settle=60,
    )


def baseline():
    for d in ("R1", "R2", "SW"):
        txt = show(d, "show running-config", 60)
        # bo bi mat: community SNMP va hash user (khong dua len git)
        txt = re.sub(r"(snmp-server community )\S+", r"\1<REDACTED>", txt)
        txt = re.sub(r"(username \S+ privilege \d+ secret \d+ )\S+", r"\1<REDACTED>", txt)
        open(os.path.join(GOLD, d + "_golden.cfg"), "w").write(txt + "\n")
        print(d, len(txt.splitlines()), "dong")


FAULTS = {
    "link_failure": f_link_failure, "ospf_flapping": f_ospf_flap, "vlan_misconfig": f_vlan,
    "acl_block": f_acl, "dhcp_exhaustion": f_dhcp, "duplex_mismatch": f_duplex, "mtu_mismatch": f_mtu,
}

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "all"
    if a == "baseline":
        baseline()
    elif a == "all":
        for fn in FAULTS.values():
            fn()
    else:
        FAULTS[a]()
