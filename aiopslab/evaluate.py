"""Danh gia theo rubric: accuracy, localization (strict/lenient), Wilson CI, McNemar exact, Holm, confusion matrix.
Dung (tu aiops/): .venv/bin/python -m aiopslab.evaluate <split>
Doc data/<split>/<run_id>/{truth.json,run.json,diag_<engine>_<level>.json}
"""
import glob
import os
import sys

import pandas as pd
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

from .common import DATA, ROOT_CAUSES, load


def norm_if(i):
    if not i:
        return None
    return i.replace("GigabitEthernet", "Gi").replace("gigabitethernet", "Gi").replace(" ", "")


def score(truth, diag):
    """diag co the la None (JSON khong hop le) -> sai."""
    if not diag:
        return {"rc_ok": 0, "loc_strict": 0, "loc_lenient": 0, "pred": None}
    if truth["fault"] == "no_fault":              # su kien lanh tinh: dung khi engine khong bao loi
        ok = int(diag["root_cause"] == "no_fault")
        return {"rc_ok": ok, "loc_strict": ok, "loc_lenient": ok, "pred": diag["root_cause"]}
    if truth["fault"] == "dual":                  # hai loi: tinh trung neu doan trung bat ky loi nao (hit-any)
        hit = [f for f in truth["faults"] if f["fault"] == diag["root_cause"]]
        strict = int(any(diag.get("device") == f["device"] and norm_if(diag.get("interface")) == norm_if(f["interface"]) for f in hit))
        return {"rc_ok": int(bool(hit)), "loc_strict": strict, "loc_lenient": int(any(diag.get("device") in (f["device"], f.get("link_peer")) for f in hit)), "pred": diag["root_cause"]}
    rc_ok = int(diag["root_cause"] == truth["fault"])
    dev_ok = diag.get("device") == truth["device"]
    if_ok = norm_if(diag.get("interface")) == norm_if(truth["interface"])
    strict = int(rc_ok and dev_ok and if_ok)
    peer = truth.get("link_peer")
    lenient = strict
    if rc_ok and not strict and truth["fault"] in ("link_failure", "ospf_flapping", "mtu_mismatch"):
        # hai dau cua link: thiet bi la link_peer va cong doi dien khong the suy ra -> chi chap nhan dung thiet bi dau kia
        lenient = int(diag.get("device") in (truth["device"], peer))
    if rc_ok and not lenient and truth["fault"] == "dhcp_exhaustion":
        lenient = int(dev_ok)
    return {"rc_ok": rc_ok, "loc_strict": strict, "loc_lenient": int(lenient), "pred": diag["root_cause"]}


def wilson(k, n):
    if n == 0:
        return (float("nan"), float("nan"))
    lo, hi = proportion_confint(k, n, alpha=0.05, method="wilson")
    return (round(lo, 3), round(hi, 3))


def mcnemar_exact(a, b):
    """a, b: list 0/1 cung do dai (cap theo run). Tra ve (b01, b10, p)."""
    n11 = sum(1 for x, y in zip(a, b) if x and y)
    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n01 = sum(1 for x, y in zip(a, b) if not x and y)
    n00 = sum(1 for x, y in zip(a, b) if not x and not y)
    res = mcnemar([[n11, n10], [n01, n00]], exact=True)
    return n10, n01, float(res.pvalue)


def load_scores(split):
    rows = []
    for rd in sorted(glob.glob(os.path.join(DATA, split, "*"))):
        tp, rp = os.path.join(rd, "truth.json"), os.path.join(rd, "run.json")
        if not (os.path.exists(tp) and os.path.exists(rp)):
            continue
        run = load(rp)
        truth = load(tp)
        for dp in glob.glob(os.path.join(rd, "diag_*.json")):
            name = os.path.basename(dp)[5:-5]            # engine_level
            engine, level = name.rsplit("_", 1)
            d = load(dp)
            s = score(truth, d.get("diagnosis"))
            rows.append({"run_id": run["run_id"], "fault": truth["fault"], "variant": truth["variant"],
                         "engine": engine, "level": level, "valid": run["status"] == "valid", **s})
    return pd.DataFrame(rows)


def summary(df):
    out = []
    for (engine, level), g in df[df.valid].groupby(["engine", "level"]):
        n = len(g)
        row = {"engine": engine, "level": level, "n": n}
        for col in ("rc_ok", "loc_strict", "loc_lenient"):
            k = int(g[col].sum())
            lo, hi = wilson(k, n)
            row[col] = f"{k}/{n} ({k / n:.2f}) CI[{lo},{hi}]"
        out.append(row)
    return pd.DataFrame(out)


def per_fault(df, engine, level):
    g = df[(df.valid) & (df.engine == engine) & (df.level == level)]
    rows = []
    for f, gg in g.groupby("fault"):
        k, n = int(gg.rc_ok.sum()), len(gg)
        lo, hi = wilson(k, n)
        rows.append({"fault": f, "n": n, "correct": k, "wilson_lo": lo, "wilson_hi": hi})
    return pd.DataFrame(rows)


def confusion(df, engine, level):
    g = df[(df.valid) & (df.engine == engine) & (df.level == level)].copy()
    g["pred"] = g["pred"].fillna("invalid")
    labels = ROOT_CAUSES + ["invalid"]
    return pd.crosstab(g["fault"], g["pred"]).reindex(index=ROOT_CAUSES[:-1], columns=labels, fill_value=0)


def compare(df, e1, l1, e2, l2, col="rc_ok"):
    a = df[(df.valid) & (df.engine == e1) & (df.level == l1)].set_index("run_id")[col]
    b = df[(df.valid) & (df.engine == e2) & (df.level == l2)].set_index("run_id")[col]
    ids = sorted(set(a.index) & set(b.index))
    if not ids:
        return None
    n10, n01, p = mcnemar_exact([int(a[i]) for i in ids], [int(b[i]) for i in ids])
    return {"A": f"{e1}_{l1}", "B": f"{e2}_{l2}", "n_pairs": len(ids), "A_only_correct": n10, "B_only_correct": n01, "p_exact": p}


def holm(pvals):
    if not pvals:
        return []
    return list(multipletests(pvals, alpha=0.05, method="holm")[1])


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    d = load_scores(split)
    if d.empty:
        print("chua co chan doan nao")
    else:
        pd.set_option("display.width", 200)
        print(summary(d).to_string(index=False))
        for (e, l), _ in d.groupby(["engine", "level"]):
            print(f"\n== confusion {e}_{l}")
            print(confusion(d, e, l).to_string())
