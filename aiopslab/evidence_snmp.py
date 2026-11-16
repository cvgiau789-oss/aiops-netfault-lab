"""Bien du lieu SNMP tho (JSONL tu Server) thanh bang chung muc B trong cua so thoi gian.
Khong dua so lieu tho; dua tom tat co y nghia: thay doi trang thai interface, tang bo dem loi, trang thai lang gieng OSPF.
"""
import json
from collections import defaultdict

from .common import iso, parse_iso

OPER = {"1": "up", "2": "down", "3": "testing", "4": "unknown", "5": "dormant", "6": "notPresent", "7": "lowerLayerDown"}
ADMIN = {"1": "up", "2": "down", "3": "testing"}
OSPF_NBR = {"1": "down", "2": "attempt", "3": "init", "4": "twoWay", "5": "exchangeStart", "6": "exchange", "7": "loading", "8": "full"}


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def summarize(records, lo, hi):
    """records: mau SNMP; lo/hi: datetime UTC. Tra ve list item {device, text} (id se duoc evidence.build gan)."""
    by = defaultdict(list)
    names = {}
    for r in records:
        if r["name"] == "ifDescr":
            names[(r["device"], r["index"])] = r["value"]
    for r in records:
        t = parse_iso(r["ts"])
        if lo <= t <= hi and r["name"] != "ifDescr":
            by[(r["device"], r["name"], r["index"])].append((t, r["value"]))
    lines = defaultdict(list)
    for (d, n, idx), vals in sorted(by.items()):
        vals.sort()
        first, last = vals[0][1], vals[-1][1]
        label = names.get((d, idx), idx)
        if n in ("ifOperStatus", "ifAdminStatus", "ospfNbrState"):
            m = {"ifOperStatus": OPER, "ifAdminStatus": ADMIN, "ospfNbrState": OSPF_NBR}[n]
            seq = []
            for _, v in vals:
                s = m.get(v, v)
                if not seq or seq[-1] != s:
                    seq.append(s)
            if len(seq) > 1:
                lines[d].append(f"{n} {label}: " + " -> ".join(seq))
            elif n == "ospfNbrState" and seq[0] != "full":
                lines[d].append(f"{n} {label}: {seq[0]}")
            elif n != "ospfNbrState" and seq[0] != "up":
                lines[d].append(f"{n} {label}: {seq[0]}")
        elif n in ("ifInErrors", "ifOutErrors"):
            try:
                dlt = int(last) - int(first)
            except ValueError:
                continue
            if dlt > 0:
                lines[d].append(f"{n} {label}: +{dlt} in window")
        elif n == "ifMtu":
            if last != "1500":
                lines[d].append(f"ifMtu {label}: {last}")
    items = []
    for d, ls in lines.items():
        items.append({"device": d, "cmd": "snmp-summary", "text": "\n".join(ls)})
    return items
