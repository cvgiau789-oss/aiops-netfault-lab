"""Chay engine tren cac lan chay da co du lieu va ghi data/<split>/<run>/diag_<engine>_<level>.json.
Dung: .venv/bin/python -m aiopslab.run_engines <split> rules|llm [--levels A,C]
Engine chi doc evidence_<level>.json (khong doc truth.json).
"""
import glob
import os
import sys
import time

from . import llm, rules
from .common import DATA, dump, load


def main(argv):
    split, engine = argv[0], argv[1]
    levels = ["A", "C"]
    if "--levels" in argv:
        levels = argv[argv.index("--levels") + 1].split(",")
    for rd in sorted(glob.glob(os.path.join(DATA, split, "*"))):
        rp = os.path.join(rd, "run.json")
        if not os.path.exists(rp) or load(rp).get("status") != "valid":
            continue
        for lvl in levels:
            ep = os.path.join(rd, f"evidence_{lvl}.json")
            if not os.path.exists(ep):
                continue
            ev = load(ep)
            out = os.path.join(rd, f"diag_{engine}_{lvl}.json")
            if os.path.exists(out):
                continue
            t0 = time.time()
            if engine == "rules":
                d, meta = rules.diagnose(ev), {"version": rules.RULES_VERSION}
            else:
                d, meta = llm.diagnose(ev)
            meta["t_engine_s"] = round(time.time() - t0, 4)
            if d is None and meta.get("dry_run"):
                continue                         # dry-run khong tao ket qua
            dump(out, {"engine": engine, "level": lvl, "diagnosis": d, "meta": meta})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
