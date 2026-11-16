#!/usr/bin/env python3
"""Chay lenh tren VPCS qua telnet console. Dung: python3 vpcs.py PORT "cmd1" "cmd2" ..."""
import socket, sys, time
port = int(sys.argv[1]); cmds = sys.argv[2:]
s = socket.create_connection(("csc.eiu.edu.vn", port), timeout=8); s.settimeout(1)
def rd(t=1.0):
    d = b""; end = time.time() + t
    while time.time() < end:
        try:
            c = s.recv(4096)
            if not c: break
            d += c; end = time.time() + t
        except Exception: break
    return d.replace(b"\xff", b"").decode(errors="replace")
rd(0.5); s.sendall(b"\r"); rd(1)
for c in cmds:
    s.sendall(c.encode() + b"\r")
    print(rd(7 if c.startswith("ping") else 2))
