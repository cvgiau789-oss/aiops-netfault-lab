"""Rule-based baseline: luat viet tay anh xa mau bang chung -> nguyen nhan goc.
Chi doc evidence (dict tu evidence.build). Dau ra co cung schema voi engine LLM.
Luat co kien thuc thiet ke mang (VLAN du kien, ACL nen) nhu mot ky thuat vien biet so do mang.
Phien ban: rules_v1 (dong bang truoc khi chay tap test).
"""
import re
from collections import defaultdict

RULES_VERSION = "rules_v1"
EXPECTED_ACCESS_VLAN = {"Gi0/1": 10, "Gi1/0": 10, "Gi0/2": 20, "Gi0/3": 99}  # Gi1/0 = PC5 (doi tu Gi0/1 ngay 2026-11-16)
BASELINE_ACL = {"SNMP-RO", "VTY-MGMT"}
BASELINE_EXCLUDED = {("10.10.10.1", "10.10.10.10"), ("10.10.20.1", "10.10.20.10")}
VLAN_IF = {"10": "GigabitEthernet0/1.10", "20": "GigabitEthernet0/1.20"}
# Cong phai UP trong thiet ke (cong khong dung nhu SW Gi1/1 khong tinh la loi)
EXPECTED_UP = {"R1": {"GigabitEthernet0/1", "GigabitEthernet0/2", "GigabitEthernet0/3"},
               "R2": {"GigabitEthernet0/1", "GigabitEthernet0/2", "GigabitEthernet0/3"},
               "SW": {"Gi0/0", "Gi0/2", "Gi0/3", "Gi1/0"}}


def _long(i):
    return "GigabitEthernet" + i[2:] if i.startswith("Gi") and not i.startswith("Gigabit") else i


def _index(ev):
    logs, show, probe = [], {}, {}
    for it in ev["items"]:
        if it["source"] == "log":
            logs.append(it)
        elif it["source"] == "show":
            show[(it["device"], it["cmd"])] = it
        elif it["source"] == "probe":
            probe[(it["device"], it["cmd"])] = it
    return logs, show, probe


def _result(rc, device=None, interface=None, conf="medium", refs=(), summary="", fix=()):
    return {"root_cause": rc, "device": device, "interface": interface, "confidence": conf,
            "evidence_refs": list(refs), "summary": summary, "fix_steps": list(fix)}


def _ospf_neighbors(item):
    rows = []
    for ln in item["text"].splitlines():
        m = re.match(r"^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+(\S+)\s+\S+\s+(\S+)\s+(\S+)\s*$", ln)
        if m:
            rows.append({"nbr": m.group(1), "state": m.group(2), "addr": m.group(3), "iface": m.group(4)})
    return rows


def _ip_interfaces(item):
    d, cur = {}, None
    for ln in item["text"].splitlines():
        m = re.match(r"^(\S+) is (.*), line protocol is (\S+)", ln)
        if m:
            cur = d.setdefault(m.group(1), {})
            cur["status"], cur["proto"] = m.group(2), m.group(3)
        elif cur is not None:
            m = re.search(r"MTU is (\d+) bytes", ln)
            if m:
                cur["mtu"] = int(m.group(1))
            m = re.search(r"Inbound\s+access list is (\S+)", ln)
            if m:
                cur["inbound"] = m.group(1)
    return d


def _vlan_ports(item):
    ports, cur = {}, None
    for ln in item["text"].splitlines():
        m = re.match(r"^(\d+)\s+(\S+)\s+(\S+)\s*(.*)$", ln)
        if m:
            cur = m.group(1)
            rest = m.group(4)
        elif ln.startswith(" ") and cur:
            rest = ln
        else:
            continue
        for p in re.findall(r"Gi\d/\d", rest):
            ports[p] = int(cur)
    return ports


def diagnose(ev):
    logs, show, probe = _index(ev)
    has_state = bool(show)       # muc C co `show`; muc A chi co log

    # ---- DHCP exhaustion (can show + probe) ----
    it = show.get(("R1", "show running-config | include excluded-address"))
    if it:
        for ln in it["text"].splitlines():
            m = re.match(r"^\s*ip dhcp excluded-address (\S+) (\S+)", ln)
            if m and (m.group(1), m.group(2)) not in BASELINE_EXCLUDED:
                a = m.group(1).split(".")
                vlan = {"10": "10", "20": "20"}.get(a[2])
                iface = VLAN_IF.get(vlan)
                pcs = [k for k, v in probe.items() if k[1] == "show ip" and "IP/MASK     : 0.0.0.0" in v["text"]]
                if pcs or True:
                    return _result("dhcp_exhaustion", "R1", iface, "high" if pcs else "medium",
                                   [it["id"]] + [probe[k]["id"] for k in pcs],
                                   f"Pool bi loai tru ({m.group(1)}-{m.group(2)}), client khong nhan dia chi.",
                                   [{"action": "remove_dhcp_exclusion", "device": "R1", "interface": iface,
                                     "params": {"range": f"{m.group(1)} {m.group(2)}"}}])

    # ---- ACL block (ACL ap vao interface khong thuoc baseline) ----
    for dev_ in ("R1", "R2"):
        it = show.get((dev_, "show ip interface | include line protocol|Inbound|MTU is"))
        if not it:
            continue
        for iface, info in _ip_interfaces(it).items():
            acl = info.get("inbound")
            if acl and acl not in BASELINE_ACL and acl != "not":
                return _result("acl_block", dev_, iface, "high", [it["id"]],
                               f"ACL {acl} ap vao chieu vao {iface} (khong thuoc cau hinh goc).",
                               [{"action": "remove_acl", "device": dev_, "interface": iface,
                                 "params": {"acl": acl, "direction": "in"}}])

    # ---- VLAN misconfig (SW) ----
    it = show.get(("SW", "show vlan brief"))
    if it:
        ports = _vlan_ports(it)
        for p, exp in EXPECTED_ACCESS_VLAN.items():
            if p in ports and ports[p] != exp:
                return _result("vlan_misconfig", "SW", _long(p), "high", [it["id"]],
                               f"Cong {p} nam trong VLAN {ports[p]}, du kien VLAN {exp}.",
                               [{"action": "set_access_vlan", "device": "SW", "interface": _long(p),
                                 "params": {"vlan": exp}}])
        for p, exp in EXPECTED_ACCESS_VLAN.items():      # cong access khong con trong bang VLAN nao
            if p not in ports and p in ("Gi0/1", "Gi0/2"):
                pass
    it = show.get(("SW", "show interfaces trunk"))
    if it:
        m = re.search(r"Vlans allowed on trunk\s*\n\s*Gi0/0\s+(\S+)", it["text"])
        if m:
            allowed = m.group(1)
            for need in ("10", "20"):
                if not re.search(rf"(^|,|-){need}(,|-|$)", allowed) and not _in_range(allowed, int(need)):
                    return _result("vlan_misconfig", "SW", "GigabitEthernet0/0", "high", [it["id"]],
                                   f"Trunk Gi0/0 khong cho phep VLAN {need} (allowed: {allowed}).",
                                   [{"action": "restore_trunk_vlan", "device": "SW", "interface": "GigabitEthernet0/0",
                                     "params": {"vlan": int(need)}}])

    # ---- MTU mismatch: OSPF ket EXSTART/EXCHANGE + MTU lech tren mot dau ----
    stuck = []
    for dev_ in ("R1", "R2"):
        it = show.get((dev_, "show ip ospf neighbor"))
        if it:
            for r in _ospf_neighbors(it):
                if any(s in r["state"] for s in ("EXSTART", "EXCHANGE")):
                    stuck.append((dev_, r, it))
    if stuck:
        dev_, r, it = stuck[0]
        culprit, refs = None, [it["id"]]
        for d2 in ("R1", "R2"):
            ii = show.get((d2, "show ip interface | include line protocol|Inbound|MTU is"))
            if ii:
                for iface, info in _ip_interfaces(ii).items():
                    if iface.startswith("GigabitEthernet0/") and info.get("mtu") not in (None, 1500) and "." not in iface:
                        culprit = (d2, iface)
                        refs.append(ii["id"])
        d, i = culprit or (dev_, r["iface"])
        return _result("mtu_mismatch", d, i, "high" if culprit else "medium", refs,
                       f"Adjacency OSPF ket {r['state']} tren {r['iface']}, MTU khong khop.",
                       [{"action": "restore_mtu", "device": d, "interface": i, "params": {}}])

    # ---- OSPF flapping (log: nhieu lan adjacency DOWN tren cung interface) ----
    downs = defaultdict(list)
    for l in logs:
        # adjacency roi xuong HOAC duoc dung lai nhieu lan tren cung interface = khong on dinh
        # (thiet bi ao khong bao ngat vat ly sang dau kia nen dau kia co the chi thay "to FULL" lap lai)
        m = re.search(r"%OSPF-5-ADJCHG: Process \d+, Nbr (\S+) on (\S+) from \w+ to (DOWN|FULL)", l["text"])
        if m:
            downs[(l["device"], m.group(2), m.group(3))].append(l)
    flap = [((k[0], k[1]), v) for k, v in downs.items() if len(v) >= 2]
    if flap:
        (d, i), v = max(flap, key=lambda kv: len(kv[1]))
        return _result("ospf_flapping", d, i, "high", [x["id"] for x in v],
                       f"Adjacency OSPF tren {i} roi xuong {len(v)} lan trong cua so.",
                       [{"action": "restore_ospf_state", "device": d, "interface": i, "params": {}}])

    # ---- Link failure (interface o trang thai admin down / disabled) ----
    for dev_ in ("R1", "R2"):
        it = show.get((dev_, "show ip interface brief"))
        if it:
            for ln in it["text"].splitlines():
                m = re.match(r"^(GigabitEthernet\d/\d)\s+\S+\s+\S+\s+\S+\s+administratively down", ln)
                if m and m.group(1) in EXPECTED_UP[dev_]:
                    return _result("link_failure", dev_, m.group(1), "high", [it["id"]],
                                   f"{m.group(1)} dang administratively down.",
                                   [{"action": "no_shutdown", "device": dev_, "interface": m.group(1), "params": {}}])
    it = show.get(("SW", "show interfaces status"))
    if it:
        for ln in it["text"].splitlines():
            m = re.match(r"^(Gi\d/\d)\s+.*\bdisabled\b", ln)
            if m and m.group(1) in EXPECTED_UP["SW"]:
                return _result("link_failure", "SW", _long(m.group(1)), "high", [it["id"]],
                               f"{m.group(1)} dang disabled.",
                               [{"action": "no_shutdown", "device": "SW", "interface": _long(m.group(1)), "params": {}}])

    # ---- Khong co bat thuong nao trong trang thai (muc C): khong co loi ----
    if has_state and _healthy(show, probe):
        return _result("no_fault", None, None, "medium", [], "Trang thai mang binh thuong, khong co loi.", [])

    # ---- Chi co log (muc A): suy luan tu syslog ----
    acl_logs = [l for l in logs if "SEC-6-IPACCESSLOG" in l["text"]]
    if acl_logs:
        return _result("acl_block", acl_logs[0]["device"], None, "low", [l["id"] for l in acl_logs[:3]],
                       "Log ACL deny, khong ro interface.", [])
    admin_down = [l for l in logs if "changed state to administratively down" in l["text"]]
    if admin_down:
        m = re.search(r"Interface (\S+), changed", admin_down[-1]["text"])
        return _result("link_failure", admin_down[-1]["device"], m.group(1) if m else None, "low",
                       [admin_down[-1]["id"]], "Log cho thay interface bi shutdown.", [])
    return _result("unknown", None, None, "low", [], "Khong du bang chung de ket luan.", [])


def _healthy(show, probe):
    it = show.get(("R1", "show ip ospf neighbor"))
    if not it or it["text"].count("FULL") < 2:
        return False
    for k, v in probe.items():
        if k[1].startswith("ping") and "bytes from" not in v["text"]:
            return False
        if k[1] == "show ip" and "IP/MASK     : 0.0.0.0" in v["text"]:
            return False
    return True


def _in_range(allowed, v):
    for part in allowed.split(","):
        if "-" in part:
            a, b = part.split("-")
            if int(a) <= v <= int(b):
                return True
        elif part == str(v):
            return True
    return False
