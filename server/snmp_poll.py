#!/usr/bin/env python3
"""SNMP poller chay tren Server (Python 3 + net-snmp CLI: apt-get install -y snmp).
Doc community tu bien moi truong AIOPS_SNMP_COMMUNITY (khong ghi vao file). Chi GET/WALK (chi doc).
Ghi JSONL: moi dong la mot mau {ts, device, name, index, value}.
Dung: AIOPS_SNMP_COMMUNITY=... python3 snmp_poll.py [--interval 15] [--out /var/lib/aiops/snmp.jsonl] [--once]
"""
import argparse
import json
import os
import subprocess
import sys
import time
import datetime as dt

# Server toi thiet bi qua dia chi on dinh: R1 (VLAN10 gw), R2 (VLAN30 gw), SW (SVI VLAN99 qua ens4)
TARGETS = {"R1": "10.10.10.1", "R2": "10.10.30.1", "SW": "172.16.3.222"}
# Bang chi doc (MIB-II va OSPF-MIB)
WALKS = {
    "ifDescr": "1.3.6.1.2.1.2.2.1.2",
    "ifMtu": "1.3.6.1.2.1.2.2.1.4",
    "ifAdminStatus": "1.3.6.1.2.1.2.2.1.7",
    "ifOperStatus": "1.3.6.1.2.1.2.2.1.8",
    "ifInOctets": "1.3.6.1.2.1.2.2.1.10",
    "ifInErrors": "1.3.6.1.2.1.2.2.1.14",
    "ifOutErrors": "1.3.6.1.2.1.2.2.1.20",
    "ospfNbrState": "1.3.6.1.2.1.14.10.1.6",
}
GETS = {"sysUpTime": "1.3.6.1.2.1.1.3.0"}


def snmp(cmd, host, oid, comm):
    r = subprocess.run([cmd, "-v2c", "-c", comm, "-On", "-Oq", "-t", "3", "-r", "1", host, oid],
                       capture_output=True, text=True, timeout=30)
    return r.stdout.strip().splitlines() if r.returncode == 0 else []


def poll(comm):
    ts = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    recs = []
    for dev_, host in TARGETS.items():
        for name, oid in WALKS.items():
            for line in snmp("snmpwalk", host, oid, comm):
                try:
                    o, v = line.split(" ", 1)
                except ValueError:
                    continue
                recs.append({"ts": ts, "device": dev_, "name": name, "index": o[len("." + oid) + 1:], "value": v.strip('" ')})
        for name, oid in GETS.items():
            for line in snmp("snmpget", host, oid, comm):
                try:
                    o, v = line.split(" ", 1)
                except ValueError:
                    continue
                recs.append({"ts": ts, "device": dev_, "name": name, "index": "0", "value": v.strip('" ')})
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=int, default=15)
    ap.add_argument("--out", default="/var/lib/aiops/snmp.jsonl")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    comm = os.environ.get("AIOPS_SNMP_COMMUNITY")
    if not comm:
        sys.exit("Thieu AIOPS_SNMP_COMMUNITY")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    while True:
        recs = poll(comm)
        with open(a.out, "a", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")
        print(f"{len(recs)} mau", flush=True)
        if a.once:
            break
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
