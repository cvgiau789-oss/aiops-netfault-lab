"""Sinh bang (CSV) va bieu do (PNG) cho bao cao tu data/<split>. Dung: .venv/bin/python -m aiopslab.report_assets test"""
import os, sys, glob, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from .common import ROOT, ROOT_CAUSES, load
from .evaluate import load_scores, per_fault, confusion, wilson

OUT = os.path.join(ROOT, "report", "figures"); os.makedirs(OUT, exist_ok=True)
COL = {"rules": "#6b7280", "llm": "#2563eb"}


def fig_accuracy(d, split):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    xs = [("A", "rules"), ("A", "llm"), ("C", "rules"), ("C", "llm")]
    for i, (lvl, eng) in enumerate(xs):
        g = d[(d.level == lvl) & (d.engine == eng) & d.valid]; k, n = int(g.rc_ok.sum()), len(g)
        lo, hi = wilson(k, n); p = k / n
        ax.bar(i, p, color=COL[eng], width=0.6); ax.errorbar(i, p, yerr=[[p - lo], [hi - p]], color="black", capsize=4)
        ax.text(i, 0.02, f"{k}/{n}", ha="center", color="white", fontsize=9)
    ax.set_xticks(range(4)); ax.set_xticklabels(["A rule", "A LLM", "C rule", "C LLM"]); ax.set_ylim(0, 1.05)
    ax.set_ylabel("Root-cause accuracy (Wilson 95% CI)"); ax.set_title("Evidence level A (logs) vs C (logs+show+probes)")
    fig.tight_layout(); fig.savefig(f"{OUT}/accuracy_{split}.png", dpi=200); plt.close(fig)


def fig_per_fault(d, split):
    fig, ax = plt.subplots(figsize=(7, 3.6)); w = 0.38
    faults = [f for f in ROOT_CAUSES if f not in ("unknown", "no_fault")]
    for j, eng in enumerate(("rules", "llm")):
        pf = per_fault(d, eng, "A").set_index("fault").reindex(faults).fillna(0)
        ax.bar([i + (j - .5) * w for i in range(len(faults))], pf.correct / pf.n.replace(0, 1), w, color=COL[eng], label=eng)
    ax.set_xticks(range(len(faults))); ax.set_xticklabels([f.replace("_", "\n") for f in faults], fontsize=8)
    ax.set_ylabel("Accuracy, logs only (level A)"); ax.legend(); ax.set_ylim(0, 1.05)
    ax.set_title("Logs alone miss faults that leave no syslog trace"); fig.tight_layout(); fig.savefig(f"{OUT}/per_fault_A_{split}.png", dpi=200); plt.close(fig)


def fig_confusion(d, eng, lvl, split):
    cm = confusion(d, eng, lvl); cm.to_csv(f"{OUT}/confusion_{eng}_{lvl}_{split}.csv")
    fig, ax = plt.subplots(figsize=(6.2, 4)); ax.imshow(cm.values, cmap="Blues")
    ax.set_xticks(range(cm.shape[1])); ax.set_xticklabels([c.replace("_", "\n") for c in cm.columns], fontsize=7)
    ax.set_yticks(range(cm.shape[0])); ax.set_yticklabels(cm.index, fontsize=8)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            if cm.values[i, j]: ax.text(j, i, cm.values[i, j], ha="center", va="center", fontsize=8)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Ground truth"); ax.set_title(f"Confusion matrix: {eng}, level {lvl}")
    fig.tight_layout(); fig.savefig(f"{OUT}/confusion_{eng}_{lvl}_{split}.png", dpi=200); plt.close(fig)


def cost_table(split):
    rows = []
    for lvl in "AC":
        ti, to, la = [], [], []
        for p in glob.glob(os.path.join(ROOT, "data", split, f"T-*/diag_llm_{lvl}.json")):
            m = load(p)["meta"]; ti.append(m["tokens_in"]); to.append(m["tokens_out"]); la.append(m["latency_s"])
        rows.append({"level": lvl, "n": len(ti), "tokens_in_mean": round(st.mean(ti)), "tokens_out_mean": round(st.mean(to)),
                     "latency_median_s": round(st.median(la), 2), "latency_p90_s": round(sorted(la)[int(.9 * len(la))], 2),
                     "tokens_in_total": sum(ti), "tokens_out_total": sum(to)})
    pd.DataFrame(rows).to_csv(f"{OUT}/llm_cost_{split}.csv", index=False)
    return rows


if __name__ == "__main__":
    split = sys.argv[1]; d = load_scores(split)
    fig_accuracy(d, split); fig_per_fault(d, split)
    for e in ("rules", "llm"):
        for l in "AC": fig_confusion(d, e, l, split)
    print(cost_table(split)); print(sorted(os.listdir(OUT)))
