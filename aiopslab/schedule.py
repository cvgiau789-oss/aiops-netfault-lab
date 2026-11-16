"""Sinh lich chay co seed (dev va test). Lich duoc commit truoc khi chay.
Dung: python -m aiopslab.schedule  (tu thu muc aiops/)  -> data/schedule_dev.csv, data/schedule_test.csv
"""
import csv
import os
import random

from .common import DATA, FAULTS, load_catalog

SEED_DEV, SEED_TEST = 20261115, 20261116
N_DEV, N_TEST = 3, 10


def make(split, n_per_fault, seed):
    rng = random.Random(seed)
    cat = load_catalog()
    rows = []
    for fault in FAULTS:
        vs = [v["id"] for v in cat[fault]]
        order = []
        while len(order) < n_per_fault:       # luan phien can bang cac bien the
            block = vs[:]
            rng.shuffle(block)
            order += block
        for i, vid in enumerate(order[:n_per_fault]):
            rows.append({"fault": fault, "variant": vid, "rep": i + 1})
    rng.shuffle(rows)                         # ngau nhien hoa thu tu chay
    for k, r in enumerate(rows, 1):
        r["run_id"] = f"{'D' if split == 'dev' else 'T'}-{k:03d}"
        r["split"] = split
    return rows


def make_ext(n_rep, seed):
    """Lich mo rong: moi bien the benign/dual chay n_rep lan, ngau nhien hoa thu tu."""
    from .common import _doc
    rng = random.Random(seed)
    ext = _doc()["extensions"]
    rows = []
    for group in ("benign", "dual"):
        for v in ext[group]:
            for i in range(n_rep):
                rows.append({"fault": "no_fault" if group == "benign" else "dual", "variant": v["id"], "rep": i + 1})
    rng.shuffle(rows)
    for k, r in enumerate(rows, 1):
        r["run_id"] = f"E-{k:03d}"
        r["split"] = "ext"
    return rows


def write(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["run_id", "split", "fault", "variant", "rep"])
        w.writeheader()
        w.writerows(rows)


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    write(make("dev", N_DEV, SEED_DEV), os.path.join(DATA, "schedule_dev.csv"))
    write(make("test", N_TEST, SEED_TEST), os.path.join(DATA, "schedule_test.csv"))
    write(make_ext(3, 20261117), os.path.join(DATA, "schedule_ext.csv"))
    print("ok")
