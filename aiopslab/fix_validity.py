"""Fix validity: tai tao loi, ap dung CHINH cac buoc sua ma engine de xuat (bang script), kiem tra hoi phuc + khong thay doi ngoai pham vi.
Engine khong bao gio tu chay lenh; chi nguoi thi nghiem (script nay) ap dung.
Dung: .venv/bin/python -m aiopslab.fix_validity   (12 lan: 2 moi loi, chon bang seed; ghi data/fix_validity.json)"""
import hashlib, json, os, random, re, time
from lab import cfg, show
from .common import DATA, FAULTS, dump, iso, load, utcnow, variant
from .injector import clean_state, inject, rollback
from .run_experiment import post_settle

SEED = 20261117


def lines_for(step):
    a, i, p = step["action"], step.get("interface"), step.get("params") or {}
    if a in ("no_shutdown", "restore_ospf_state"):
        return [f"interface {i}", "no shutdown"]
    if a == "remove_acl":
        return [f"interface {i}", f"no ip access-group {p['acl']} {p.get('direction', 'in')}", "exit", f"no ip access-list extended {p['acl']}"]
    if a == "set_access_vlan":
        return [f"interface {i}", f"switchport access vlan {p['vlan']}"]
    if a == "restore_trunk_vlan":
        return [f"interface {i}", f"switchport trunk allowed vlan add {p['vlan']}"]
    if a == "remove_dhcp_exclusion":
        return [f"no ip dhcp excluded-address {p['range']}"]
    if a == "restore_mtu":
        return [f"interface {i}", "no ip mtu", "shutdown", "no shutdown"]
    raise ValueError(a)


def cfg_hash(dev):
    txt = show(dev, "show running-config", 60)
    keep = [l for l in txt.splitlines() if l.strip() and not l.startswith(("!", "Building", "Current configuration", "ntp clock-period", "Compressed"))]
    return hashlib.sha256("\n".join(keep).encode()).hexdigest()[:12]


def main():
    rng = random.Random(SEED)
    by = {}
    for p in sorted(os.path.join(DATA, "test", x) for x in os.listdir(os.path.join(DATA, "test")) if x.startswith("T-")):
        t = load(p + "/truth.json")
        d = load(p + "/diag_llm_C.json")["diagnosis"]
        if d and d["root_cause"] == t["fault"] and d["fix_steps"]:
            by.setdefault(t["fault"], []).append((p, t, d))
    out_path = os.path.join(DATA, "fix_validity.json")
    res = load(out_path) if os.path.exists(out_path) else []
    done = {r["run_id"] for r in res}
    for f in FAULTS:
        for p, t, d in rng.sample(by[f], int(os.environ.get('AIOPS_FIX_N', '2'))):
            if t["run_id"] in done:
                continue
            _, v = variant(t["variant"])
            pre = {dv: cfg_hash(dv) for dv in ("R1", "R2", "SW")}
            rec = {"run_id": t["run_id"], "fault": f, "variant": t["variant"], "steps": d["fix_steps"], "t": iso(utcnow())}
            try:
                inject(v); time.sleep(25)
                errs = []
                for s in d["fix_steps"]:
                    errs += cfg(s["device"], lines_for(s))
                rec["cfg_errors"] = errs
                time.sleep(post_settle(f))
                st = clean_state()
                post = {dv: cfg_hash(dv) for dv in ("R1", "R2", "SW")}
                rec.update({"clean": st["clean"], "state": st, "config_unchanged": post == pre,
                            "changed_devices": [dv for dv in pre if pre[dv] != post[dv]]})
                rec["valid"] = bool(st["clean"] and post == pre and not errs)
            finally:
                rollback(v); time.sleep(20)
            res.append(rec); dump(out_path, res)
            print(rec["run_id"], f, "valid" if rec["valid"] else "NOT valid", rec["changed_devices"], flush=True)


if __name__ == "__main__":
    main()
