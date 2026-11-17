"""Chay mot lan thi nghiem: kiem tra sach -> inject -> cho -> thu bang chung -> rollback -> kiem tra sach.
Dung (tu thu muc aiops/):
  .venv/bin/python -m aiopslab.run_experiment run dev D-004        # chay mot o trong lich
  .venv/bin/python -m aiopslab.run_experiment variant lf_r2_gi01   # chay thu mot bien the (split adhoc)
  .venv/bin/python -m aiopslab.run_experiment all dev              # chay ca lich dev (bo qua o da co)
Ground truth ghi vao truth.json TRUOC khi thu bang chung; engine khong bao gio doc file nay.
"""
import os
import sys
import time

from . import evidence, schedule
from .collector import collect_all
from .common import DATA, dump, iso, load, parse_iso, run_dir, utcnow, variant
from .injector import clean_state, inject, rollback

SETTLE_AFTER_INJECT = 25


def post_settle(fault):
    return 60 if fault in ("mtu_mismatch", "ospf_flapping") else 40


def run_one(split, run_id, vid, rep=1):
    fault, v = variant(vid)
    rd = run_dir(split, run_id)
    log = lambda m: print(f"[{run_id}] {m}", flush=True)  # noqa: E731
    run = {"run_id": run_id, "split": split, "fault": fault, "variant": vid, "t_start": iso(utcnow()), "status": None}
    log(f"fault={fault} variant={vid}")
    pre = clean_state()
    run["pre"] = pre
    if not pre["clean"]:
        run["status"] = "invalid_pre_not_clean"
        dump(os.path.join(rd, "run.json"), run)
        log("khong sach truoc khi inject, bo qua " + str(pre))
        return run
    truth = {"run_id": run_id, "fault": fault, "variant": vid, **v["truth"],
             "inject_steps": v["inject"], "pre_clean": True}
    try:
        inj = inject(v)
        truth.update({"t_inject": inj["t_inject_start"], "t_inject_end": inj["t_inject_end"]})
        dump(os.path.join(rd, "truth.json"), truth)
        log(f"inject xong {inj['t_inject_end']}; cho {SETTLE_AFTER_INJECT}s")
        time.sleep(SETTLE_AFTER_INJECT)
        raw = collect_all()
        dump(os.path.join(rd, "raw.json"), raw)
        log(f"thu xong {len(raw['items'])} muc")
    finally:
        rb = rollback(v)
        truth["t_rollback"] = rb["t_rollback_start"]
        time.sleep(post_settle(fault))
        post = clean_state()
        for _ in range(2):                    # cho hoi tu them neu chua sach
            if post["clean"]:
                break
            time.sleep(30)
            post = clean_state()
        run["post"] = post
        truth["post_clean"] = post["clean"]
        dump(os.path.join(rd, "truth.json"), truth)
    t_sym, why = evidence.find_symptom(raw, truth["t_inject"])
    if t_sym is None and fault == "no_fault":     # su kien lanh tinh: khong co trieu chung la dung; moc tham chieu = luc bat dau thu
        t_sym, why = parse_iso(raw["t_collect_start"]), "benign: khong co trieu chung, moc tham chieu = bat dau thu bang chung"
    run["t_symptom"] = iso(t_sym) if t_sym else None
    run["symptom_reason"] = why
    if t_sym:
        for lvl in ("A", "C"):                # muc B can SNMP tu Server (chua co)
            dump(os.path.join(rd, f"evidence_{lvl}.json"), evidence.build(raw, t_sym, lvl))
    run["t_end"] = iso(utcnow())
    if not post["clean"]:
        run["status"] = "invalid_post_not_clean"
    elif not t_sym:
        run["status"] = "invalid_no_symptom"
    else:
        run["status"] = "valid"
    dump(os.path.join(rd, "run.json"), run)
    log(f"status={run['status']} t_symptom={run['t_symptom']} ({why})")
    return run


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    mode = argv[0]
    if mode == "variant":
        run_one("adhoc", f"X-{argv[1]}-{int(time.time())}", argv[1])
    elif mode == "run":
        split, rid = argv[1], argv[2]
        rows = schedule.read(os.path.join(DATA, f"schedule_{split}.csv"))
        r = next(x for x in rows if x["run_id"] == rid)
        run_one(split, rid, r["variant"], int(r["rep"]))
    elif mode == "all":
        split = argv[1]
        rows = schedule.read(os.path.join(DATA, f"schedule_{split}.csv"))
        fails = 0
        for r in rows:
            p = os.path.join(DATA, split, r["run_id"], "run.json")
            if os.path.exists(p) and load(p).get("status") == "valid":
                continue
            try:
                run = run_one(split, r["run_id"], r["variant"], int(r["rep"]))
                fails = 0 if run and run.get("status") == "valid" else fails + 1
            except Exception as e:                  # loi ha tang (mang, console treo): ghi lai, thu o ke tiep
                fails += 1
                print(f"[{r['run_id']}] LOI HA TANG: {type(e).__name__}: {str(e)[:150]}", flush=True)
                os.makedirs(os.path.join(DATA, split, r["run_id"]), exist_ok=True)
                dump(os.path.join(DATA, split, r["run_id"], "run.json"),
                     {"run_id": r["run_id"], "split": split, "variant": r["variant"], "status": "invalid_infra_error",
                      "error": f"{type(e).__name__}: {str(e)[:200]}", "t_end": iso(utcnow())})
            if fails >= 3:                          # 3 o lien tiep hong: dung de khong pha lab
                print("3 o lien tiep khong hop le: DUNG de kiem tra lab", flush=True)
                break
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
