"""Injector: thuc thi cac buoc inject/rollback trong catalog va kiem tra trang thai sach."""
import os
import re
import time

from lab import cfg, pc, show

from .common import SERVER_IP, iso, utcnow


def run_steps(steps, log):
    for s in steps:
        if "cfg" in s:
            errs = cfg(s["cfg"], s["lines"])
            log.append({"step": "cfg", "dev": s["cfg"], "lines": s["lines"], "errors": errs, "t": iso(utcnow())})
        elif "sh" in s:
            out = show(s["sh"], s["cmd"])
            log.append({"step": "sh", "dev": s["sh"], "cmd": s["cmd"], "out": out[:200], "t": iso(utcnow())})
        elif "pc" in s:
            out = pc(s["pc"], s["cmd"], timeout=45)
            log.append({"step": "pc", "dev": s["pc"], "cmd": s["cmd"], "out": out[:200], "t": iso(utcnow())})
        elif "sleep" in s:
            time.sleep(s["sleep"])
        elif "repeat" in s:
            for _ in range(s["repeat"]):
                run_steps(s["steps"], log)
        else:
            raise ValueError(f"buoc khong hop le: {s}")


def inject(variant):
    log = []
    t0 = utcnow()
    run_steps(variant["inject"], log)
    return {"t_inject_start": iso(t0), "t_inject_end": iso(utcnow()), "steps": log}


def rollback(variant):
    log = []
    t0 = utcnow()
    run_steps(variant["rollback"], log)
    return {"t_rollback_start": iso(t0), "t_rollback_end": iso(utcnow()), "steps": log}


def clean_state():
    """Trang thai sach: OSPF FULL x2 (R1), PC5/PC6 co IP, ping duoc Server va phan giai duoc ten."""
    st = {}
    st["ospf_full"] = show("R1", "show ip ospf neighbor").count("FULL")
    for p in ("PC5", "PC6"):
        m = re.search(r"IP/MASK\s*:\s*(\S+)", pc(p, "show ip"))
        st[p + "_ip"] = m.group(1) if m else "?"
        st[p + "_ping_ok"] = pc(p, f"ping {SERVER_IP} -c 2").count("bytes from")
    st["PC6_dns_ok"] = pc("PC6", "ping server.lab.local -c 1").count("bytes from")
    if os.environ.get("AIOPS_SKIP_DNS"):      # chi dung khi DNS Server dang sua; khong dung cho thi nghiem that
        st["PC6_dns_ok"] = 1
        st["dns_check_skipped"] = True
    st["clean"] = bool(
        st["ospf_full"] == 2 and st["PC5_ping_ok"] >= 1 and st["PC6_ping_ok"] >= 1
        and not st["PC5_ip"].startswith("0.") and not st["PC6_ip"].startswith("0.")
        and st["PC6_dns_ok"] >= 1
    )
    st["t"] = iso(utcnow())
    return st
