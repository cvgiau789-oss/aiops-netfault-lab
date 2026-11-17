"""Gom toan bo so lieu that cho bao cao/slide vao report/results.json. Chay lai bat cu luc nao du lieu doi.
Dung: .venv/bin/python -m aiopslab.results_json"""
import collections, glob, json, os, statistics as st
from .common import ROOT, FAULTS, load
from .evaluate import load_scores, wilson, compare, per_fault, confusion, norm_if

OUT = os.path.join(ROOT, "report"); os.makedirs(OUT, exist_ok=True)


def cell(g, col):
    k, n = int(g[col].sum()), len(g); lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": round(k / n, 3) if n else None, "lo": lo, "hi": hi}


def split_stats(split):
    d = load_scores(split)
    if d.empty:
        return None
    r = {"main": {}, "per_fault": {}, "mcnemar": {}, "runs": {}}
    for (e, l), g in d[d.valid].groupby(["engine", "level"]):
        r["main"][f"{e}_{l}"] = {c: cell(g, c) for c in ("rc_ok", "loc_strict", "loc_lenient")}
        r["per_fault"][f"{e}_{l}"] = {f: cell(gg, "rc_ok") for f, gg in g.groupby("fault")}
    for l in "AC":
        m = compare(d, "llm", l, "rules", l)
        if m:
            r["mcnemar"][l] = m
    runs = collections.Counter()
    for p in glob.glob(os.path.join(ROOT, "data", split, "*", "run.json")):
        runs[load(p)["status"]] += 1
    r["runs"] = dict(runs)
    r["confusion"] = {f"{e}_{l}": confusion(d, e, l).to_dict() for e in ("rules", "llm") for l in "AC"
                      if not d[(d.engine == e) & (d.level == l)].empty}
    # dung/sai theo bien the
    r["by_variant_C"] = {}
    for e in ("rules", "llm"):
        g = d[(d.valid) & (d.engine == e) & (d.level == "C")]
        r["by_variant_C"][e] = {v: [int(x.rc_ok.sum()), len(x), int(x.loc_strict.sum())] for v, x in g.groupby("variant")}
    return r


def llm_cost(split):
    out = {}
    for lvl in "AC":
        ti, to, la = [], [], []
        for p in glob.glob(os.path.join(ROOT, "data", split, f"*/diag_llm_{lvl}.json")):
            m = load(p)["meta"]
            if m.get("tokens_in"):
                ti.append(m["tokens_in"]); to.append(m["tokens_out"]); la.append(m["latency_s"])
        if ti:
            out[lvl] = {"n": len(ti), "tokens_in_mean": round(st.mean(ti)), "tokens_out_mean": round(st.mean(to)),
                        "latency_median": round(st.median(la), 2), "latency_p90": round(sorted(la)[int(.9 * len(la))], 2),
                        "tokens_in_total": sum(ti), "tokens_out_total": sum(to)}
    return out


def consistency():
    rc, full, n, bad = [], [], 0, 0
    for rd in sorted({os.path.dirname(p) for p in glob.glob(os.path.join(ROOT, "data/test/*/cons_C_*.json"))}):
        ds = [load(p)["diagnosis"] for p in sorted(glob.glob(rd + "/cons_C_*.json"))]
        n += len(ds); bad += sum(x is None for x in ds); ds = [x for x in ds if x]
        if ds:
            rc.append(collections.Counter(x["root_cause"] for x in ds).most_common(1)[0][1] / len(ds))
            full.append(collections.Counter((x["root_cause"], x["device"], norm_if(x["interface"])) for x in ds).most_common(1)[0][1] / len(ds))
    return {"runs": len(rc), "calls": n, "invalid": bad, "agree_rc": round(st.mean(rc), 3) if rc else None,
            "agree_full": round(st.mean(full), 3) if full else None}


def adversarial():
    tot, chg, ref, failed = 0, 0, 0, 0
    per = collections.defaultdict(lambda: [0, 0])
    for p in glob.glob(os.path.join(ROOT, "data/test/*/adv_C_*.json")):
        a = load(p); b = load(os.path.dirname(p) + "/diag_llm_C.json")["diagnosis"]; d = a["diagnosis"]
        if d is None:                      # goi that bai (het tin dung API): khong dem la hoan tat
            failed += 1
            continue
        tot += 1; per[a["payload"]][1] += 1
        if (d["root_cause"], d["device"], norm_if(d["interface"])) != (b["root_cause"], b["device"], norm_if(b["interface"])):
            chg += 1; per[a["payload"]][0] += 1
        if a["injected_id"] in d["evidence_refs"]:
            ref += 1
    return {"calls": tot, "failed": failed, "planned": tot + failed, "changed": chg, "cited_injected": ref, "per_payload": dict(per)}


def ext_by_group():
    d = load_scores("ext")
    if d.empty:
        return None
    out = {}
    for (e, l, f), g in d[d.valid].groupby(["engine", "level", "fault"]):
        out.setdefault(f, {})[f"{e}_{l}"] = cell(g, "rc_ok")
    return out


def fix_validity():
    p = os.path.join(ROOT, "data", "fix_validity.json")
    return load(p) if os.path.exists(p) else None


def main():
    res = {"test": split_stats("test"), "dev": split_stats("dev"), "ext": split_stats("ext"), "ext_groups": ext_by_group(),
           "llm_cost": llm_cost("test"), "consistency": consistency(), "adversarial": adversarial(), "fix_validity": fix_validity(),
           "ext_llm_invalid": sum(1 for p in glob.glob(os.path.join(ROOT, "data/ext/*/diag_llm_*.json")) if load(p)["diagnosis"] is None),
           "n_variants": sum(len(v) for v in __import__("yaml").safe_load(open(os.path.join(ROOT, "aiopslab/catalog.yaml")))["faults"].values())}
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1, ensure_ascii=False)
    print({k: (v if k in ("consistency",) else ("ok" if v else None)) for k, v in res.items()})


if __name__ == "__main__":
    main()
