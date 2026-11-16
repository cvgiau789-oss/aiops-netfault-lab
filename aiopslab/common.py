"""Tien ich dung chung: duong dan, catalog, thoi gian, JSON."""
import datetime as dt
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)            # thu muc aiops/
sys.path.insert(0, ROOT)                # de import lab.py, push.py
DATA = os.path.join(ROOT, "data")       # du lieu thi nghiem (runs, evidence, diagnoses)

FAULTS = ["link_failure", "ospf_flapping", "vlan_misconfig", "acl_block", "dhcp_exhaustion", "mtu_mismatch"]
ROOT_CAUSES = FAULTS + ["no_fault", "unknown"]   # no_fault: su kien lanh tinh (kich ban mo rong E1)
SERVER_IP = "10.10.30.10"


def _doc():
    with open(os.path.join(HERE, "catalog.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_catalog():
    return _doc()["faults"]


def variant(vid):
    """Tra ve (nhom, variant). nhom la ten loi, 'benign' hoac 'dual'. Bien the dual duoc ghep tu hai loi don."""
    d = _doc()
    for fault, vs in d["faults"].items():
        for v in vs:
            if v["id"] == vid:
                return fault, v
    for v in d["extensions"]["benign"]:
        if v["id"] == vid:
            v = dict(v)
            v["truth"] = dict(v["truth"], faults=[])
            return "no_fault", v
    for v in d["extensions"]["dual"]:
        if v["id"] == vid:
            parts = [variant(x) for x in v["compose"]]
            inj = [s for _, p in parts for s in p["inject"]]
            rb = [s for _, p in reversed(parts) for s in p["rollback"]]
            faults = [dict(fault=f, **{k: p["truth"].get(k) for k in ("device", "interface", "link_peer")}) for f, p in parts]
            return "dual", {"id": vid, "truth": {"device": faults[0]["device"], "interface": faults[0]["interface"],
                                                 "link_peer": None, "faults": faults}, "inject": inj, "rollback": rb}
    raise KeyError(vid)


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def parse_iso(s):
    return dt.datetime.strptime(s.rstrip("Z"), "%Y-%m-%dT%H:%M:%S.%f")


def run_dir(split, run_id):
    p = os.path.join(DATA, split, run_id)
    os.makedirs(p, exist_ok=True)
    return p


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def short_if(name):
    """GigabitEthernet0/1.10 -> Gi0/1.10"""
    return name.replace("GigabitEthernet", "Gi").replace("Loopback", "Lo")


def long_if(name):
    if name.startswith("Gi") and not name.startswith("Gigabit"):
        return "GigabitEthernet" + name[2:]
    return name
