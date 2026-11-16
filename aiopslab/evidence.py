"""Evidence builder: tu du lieu tho -> bang chung co id, loc theo cua so thoi gian va nhieu.
Cung mot bang chung cho moi engine. Muc: A = log; B = log + SNMP; C = log + SNMP + show (+ probe).
"""
import datetime as dt
import re

from .common import iso, parse_iso, utcnow

LOG_RE = re.compile(r"^[*.]?\s*([A-Z][a-z]{2})\s+(\d+)\s+(\d\d:\d\d:\d\d(?:\.\d+)?):\s+(%[\w\-]+):\s*(.*)$")
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}

# Nhieu da biet, khong lien quan den loi mang (loc truoc khi dua cho engine)
NOISE = ("GRUB-5-CONFIG", "CDP-4-NATIVE_VLAN_MISMATCH", "PNP-6", "LOGGINGHOST_STARTSTOP", "SYS-6-LOGGINGHOST")
# Su kien duoc coi la canh bao (dung de xac dinh t_symptom)
ALERT = re.compile(r"%(LINK-\d-|LINEPROTO-\d-UPDOWN|OSPF-\d-(ADJCHG|ERRRCV)|SEC-6-IPACCESSLOG|DHCPD-)")

WINDOW_BEFORE = 120   # giay
WINDOW_AFTER = 60


def parse_logs(text, year):
    """-> list {ts(datetime UTC), tag, msg, line}"""
    out = []
    for line in text.splitlines():
        m = LOG_RE.match(line.strip())
        if not m:
            continue
        mon, day, hms, tag, msg = m.groups()
        hms = hms if "." in hms else hms + ".000"
        try:
            ts = dt.datetime(year, MONTHS[mon], int(day), int(hms[0:2]), int(hms[3:5]), int(hms[6:8]),
                             int(float("0" + hms[8:]) * 1e6))
        except ValueError:
            continue
        out.append({"ts": ts, "tag": tag, "msg": msg, "line": line.strip()})
    return out


def probe_failed(item):
    t = item["text"]
    if item["cmd"].startswith("ping"):
        return "bytes from" not in t or "timeout" in t or "not reachable" in t or "prohibited" in t
    if item["cmd"] == "show ip":
        return "IP/MASK     : 0.0.0.0" in t
    return False


def find_symptom(raw, t_inject_start):
    """t_symptom = som nhat cua: log canh bao dau tien sau t_inject, probe/kiem tra trang thai that bai dau tien."""
    t0 = parse_iso(t_inject_start) - dt.timedelta(seconds=2)
    year = t0.year
    cands = []
    for it in raw["items"]:
        if it["source"] == "log":
            for e in parse_logs(it["text"], year):
                if e["ts"] >= t0 and ALERT.search(e["tag"] + " ") and not any(n in e["tag"] for n in NOISE):
                    cands.append((e["ts"], f"log {it['device']} {e['tag']}"))
        elif it["source"] == "probe" and probe_failed(it):
            cands.append((parse_iso(it["t"]), f"probe {it['device']} {it['cmd']}"))
        elif it["source"] == "show" and it["cmd"] == "show ip ospf neighbor" and it["device"] == "R1":
            if it["text"].count("FULL") < 2:
                cands.append((parse_iso(it["t"]), "state R1 ospf neighbor khong du FULL"))
    if not cands:
        return None, "khong phat hien trieu chung"
    cands.sort()
    return cands[0][0], cands[0][1]


def build(raw, t_symptom, level="C", snmp_items=None):
    """Tra ve dict bang chung cho engine. t_symptom: datetime UTC."""
    year = t_symptom.year
    lo = t_symptom - dt.timedelta(seconds=WINDOW_BEFORE)
    hi = t_symptom + dt.timedelta(seconds=WINDOW_AFTER)
    items, n = [], {"L": 0, "S": 0, "P": 0, "N": 0}

    def add(prefix, rec):
        n[prefix] += 1
        rec["id"] = f"{prefix}{n[prefix]:03d}"
        items.append(rec)

    seen = set()
    for it in raw["items"]:
        if it["source"] != "log":
            continue
        for e in parse_logs(it["text"], year):
            if not (lo <= e["ts"] <= hi) or any(x in e["tag"] for x in NOISE):
                continue
            key = (it["device"], e["ts"], e["tag"], e["msg"])
            if key in seen:
                continue
            seen.add(key)
            add("L", {"source": "log", "device": it["device"], "ts": iso(e["ts"]), "text": e["line"]})
    items.sort(key=lambda r: r["ts"])
    for i, r in enumerate(items, 1):
        r["id"] = f"L{i:03d}"
    if level in ("B", "C") and snmp_items:
        for r in snmp_items:
            add("N", dict(r, source="snmp"))
    if level == "C":
        for it in raw["items"]:
            if it["source"] == "show":
                add("S", {"source": "show", "device": it["device"], "cmd": it["cmd"], "text": it["text"]})
        for it in raw["items"]:
            if it["source"] == "probe":
                add("P", {"source": "probe", "device": it["device"], "cmd": it["cmd"], "text": it["text"]})
    return {"level": level, "t_symptom": iso(t_symptom),
            "window": {"from": iso(lo), "to": iso(hi)}, "items": items}
