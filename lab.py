#!/usr/bin/env python3
"""Thu vien dieu khien thiet bi lab qua telnet console (PNETLAB).
Dung chung cho kiem tra kha thi, fault injection, collector.
Moi cong console chi nhan 1 client, nen moi ham mo/dong ket noi rieng.
"""
import os, re, sys, time
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from push import Con  # noqa: E402

HOST = "csc.eiu.edu.vn"
PORTS = {"R1": 30089, "R2": 30090, "SW": 30091, "PC5": 30164, "PC6": 30094}


@contextmanager
def dev(name):
    """Mo console thiet bi IOS, dua ve privileged exec, tat phan trang."""
    c = Con(HOST, PORTS[name])
    try:
        if not c.wake():
            raise RuntimeError(f"{name}: khong thay prompt")
        c.send("\r")
        out, _ = c.wait_prompt(6)
        last = out.replace("\r", "").strip().split("\n")[-1] if out.strip() else ""
        if "(" in last:               # dang ket o che do config
            c.cmd("end", 8)
        elif last.endswith(">"):
            c.cmd("enable", 10)
        c.cmd("terminal length 0", 8)
        yield c
    finally:
        try:
            c.s.close()
        except Exception:
            pass


def _clean(out, cmd):
    lines = out.replace("\r", "").split("\n")
    if lines and cmd.strip() in lines[0]:
        lines = lines[1:]
    if lines and re.search(r"[\w\-\.]+(\([\w\-/\.]+\))?[#>]\s*$", lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def retry(fn):
    """Thu lai khi mang Mac chap chon (loi socket/DNS/timeout) hoac console tam thoi khong san sang."""
    import functools, socket as _s

    @functools.wraps(fn)
    def w(*a, **k):
        last = None
        for i in range(5):
            try:
                return fn(*a, **k)
            except (OSError, RuntimeError) as e:       # gaierror, TimeoutError, ConnectionError, khong thay prompt
                last = e
                time.sleep(5 * (i + 1))
        raise last
    return w


@retry
def show(name, cmd, timeout=25):
    with dev(name) as c:
        out, _ = c.cmd(cmd, timeout)
        return _clean(out, cmd)


@retry
def cfg(name, lines):
    """Gui danh sach lenh cau hinh (khong gom configure terminal/end). Tra ve loi (dong bat dau bang %)."""
    errs = []
    with dev(name) as c:
        c.cmd("configure terminal", 10)
        for l in lines:
            out, ok = c.cmd(l, 20)
            for x in out.replace("\r", "").splitlines():
                if x.strip().startswith("%"):
                    errs.append((l, x.strip()))
        c.cmd("end", 10)
    return errs


@retry
def pc(name, cmd, timeout=25):
    """Chay lenh tren VPCS."""
    c = Con(HOST, PORTS[name])
    try:
        c.wake()
        while c._read():          # xa du lieu du
            pass
        c.send(cmd + "\r")
        data = b""
        end = time.time() + timeout
        last = time.time()
        idle = 3.5 if cmd.startswith(("ping", "ip dhcp")) else 1.5
        while time.time() < end:
            d = c._read()
            if d:
                data += d
                last = time.time()
            elif data and time.time() - last > idle:
                break
        if not data:
            raise RuntimeError(f"{name}: console khong phan hoi (VPCS co the bi treo, can Stop/Start node)")
        return _clean(data.decode(errors="replace"), cmd)
    finally:
        c.s.close()


def tail(txt, n=20):
    lines = [l for l in txt.splitlines() if l.strip()]
    return "\n".join(lines[-n:])
