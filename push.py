#!/usr/bin/env python3
"""Day config / chay lenh show qua telnet console (PNETLAB).
Dung: python3 push.py HOST PORT CONFIG_FILE [SHOW_FILE]
  - Gui tung dong, cho prompt, thu loi bat dau bang '%', xu ly --More--.
  - Chi doc: neu chi muon chay show, dung CONFIG_FILE = - (bo qua) va SHOW_FILE.
"""
import re, socket, sys, time

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
PROMPT = re.compile(rb"[\w\-\.]+(\([\w\-/\.]+\))?[#>]\s*$")
MORE = re.compile(rb"--More--")


class Con:
    def __init__(self, host, port, timeout=8):
        self.s = socket.create_connection((host, port), timeout=timeout)
        self.s.settimeout(0.5)
        self.buf = b""

    def _read(self):
        try:
            d = self.s.recv(4096)
        except (socket.timeout, TimeoutError):
            return b""
        out = bytearray()
        i = 0
        while i < len(d):
            b = d[i]
            if b == IAC and i + 1 < len(d):
                c = d[i + 1]
                if c in (DO, DONT, WILL, WONT) and i + 2 < len(d):
                    opt = d[i + 2]
                    # tu choi moi option (tru khi can)
                    resp = WONT if c == DO else DONT if c == WILL else None
                    if resp:
                        self.s.sendall(bytes([IAC, resp, opt]))
                    i += 3
                    continue
                if c == SB:
                    j = d.find(bytes([IAC, SE]), i)
                    i = j + 2 if j >= 0 else len(d)
                    continue
                i += 2
                continue
            out.append(b)
            i += 1
        return bytes(out)

    def send(self, text):
        self.s.sendall(text.encode() if isinstance(text, str) else text)

    def wait_prompt(self, timeout=20):
        data = b""
        end = time.time() + timeout
        last = time.time()
        while time.time() < end:
            c = self._read()
            if c:
                data += c
                last = time.time()
                if MORE.search(c[-40:]):
                    self.send(" ")
                    continue
                tail = data.replace(b"\r", b"").split(b"\n")[-1]
                if PROMPT.search(tail):
                    return data.decode(errors="replace"), True
            elif time.time() - last > 3 and data:
                # thu kich prompt
                self.send("\r")
                last = time.time()
        return data.decode(errors="replace"), False

    def wake(self):
        """Dua console ve prompt. Tra ve True neu thay prompt."""
        self.send("\r")
        time.sleep(1)
        out, ok = self.wait_prompt(6)
        if ok:
            return True
        if "initial configuration dialog" in out.lower() or "[yes/no]" in out:
            self.send("no\r")
            time.sleep(20)  # cho PnP
            self.send("\r")
            out, ok = self.wait_prompt(30)
        return ok

    def cmd(self, line, timeout=20):
        self.send(line + "\r")
        out, ok = self.wait_prompt(timeout)
        return out, ok


def run(host, port, cfg=None, show=None):
    c = Con(host, int(port))
    if not c.wake():
        print("!! Khong thay prompt (node chua boot / console bi client khac giu)")
        return 2
    # neu dang o user exec (dau nhac '>') thi vao privileged exec
    c.send("\r")
    out, _ = c.wait_prompt(6)
    last = out.replace("\r", "").strip().split("\n")[-1] if out.strip() else ""
    if last.endswith(">") and "(" not in last:
        out, ok = c.cmd("enable", 10)
        if "assword" in out:
            print("!! enable can mat khau, dung lai")
            return 3
    errors = []
    if cfg:
        for line in open(cfg, encoding="utf-8"):
            line = line.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            slow = line.strip().startswith(("crypto key generate", "write", "copy "))
            out, ok = c.cmd(line, timeout=180 if slow else 20)
            for l in out.splitlines():
                if l.strip().startswith("%"):
                    errors.append((line, l.strip()))
            if not ok:
                errors.append((line, "KHONG THAY PROMPT"))
        print(f"== config xong, {len(errors)} loi")
        for l, e in errors:
            print(f"   {l!r} -> {e}")
    if show:
        c.cmd("terminal length 0")
        for line in open(show, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            out, ok = c.cmd(line)
            print(f"\n##### {line}\n{out}")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    h, p = sys.argv[1], sys.argv[2]
    cfg = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    sh = sys.argv[4] if len(sys.argv) > 4 else None
    sys.exit(run(h, p, cfg, sh))
