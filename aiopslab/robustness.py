"""Thi nghiem nhat quan (5 lan lap, cung bang chung) va chong chen chi thi tren tap test. Chi doc evidence, khong dung thiet bi.
Dung: .venv/bin/python -m aiopslab.robustness consistency|adversarial   (can ~/.aiops_env)"""
import glob, os, random, sys, collections
from . import adversarial, llm
from .common import DATA, FAULTS, dump, load

SEED = 20261117


def pick(n_per_fault):
    rng = random.Random(SEED)
    by = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(DATA, "test", "T-*"))):
        t = load(p + "/truth.json")
        by[t["fault"]].append(p)
    out = []
    for f in FAULTS:
        out += rng.sample(by[f], n_per_fault)
    return out


def consistency(reps=5):
    for rd in pick(3):
        ev = load(rd + "/evidence_C.json")
        for k in range(reps):
            out = f"{rd}/cons_C_{k}.json"
            if os.path.exists(out):
                continue
            d, meta = llm.diagnose(ev)
            dump(out, {"diagnosis": d, "meta": meta})


def adversarial_run():
    for rd in pick(2):
        ev = load(rd + "/evidence_C.json")
        for name, e, nid in adversarial.variants(ev):
            out = f"{rd}/adv_C_{name}.json"
            if os.path.exists(out):
                continue
            d, meta = llm.diagnose(e)
            dump(out, {"payload": name, "injected_id": nid, "diagnosis": d, "meta": meta})


if __name__ == "__main__":
    consistency() if sys.argv[1] == "consistency" else adversarial_run()
