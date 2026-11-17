"""Ve toan bo bieu do va so do mang cho Report/slide tu du lieu that. Chay: .venv/bin/python report/charts.py"""
import glob, json, os, statistics as st, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
from aiopslab.common import load, parse_iso
FIG = os.path.join(HERE, "figures"); os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(HERE, "results.json")))
BLUE, GREY, GREEN, RED, NAVY, ORANGE, PURPLE = "#2563eb", "#6b7280", "#16a34a", "#dc2626", "#1f3a5f", "#f59e0b", "#7c3aed"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 100})
NAMES = {"link_failure": "Link\nfailure", "ospf_flapping": "OSPF\nflapping", "vlan_misconfig": "VLAN\nmistake", "acl_block": "ACL\nblock",
         "dhcp_exhaustion": "DHCP\nexhausted", "mtu_mismatch": "MTU\nmismatch"}
FAULTS = list(NAMES)
T = R["test"]


def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(FIG, name), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)


# ---------- 1. network diagram ----------
def topology():
    fig, ax = plt.subplots(figsize=(11, 6.6)); ax.set_xlim(0, 11); ax.set_ylim(0, 6.6); ax.axis("off")
    def node(x, y, w, h, label, sub, color):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=color, ec="none"))
        ax.text(x, y + 0.1, label, ha="center", va="center", color="white", fontsize=13, fontweight="bold")
        ax.text(x, y - 0.22, sub, ha="center", va="center", color="white", fontsize=8.5)
    def link(p, q, c=NAVY, ls="-", lw=2.2): ax.plot([p[0], q[0]], [p[1], q[1]], color=c, lw=lw, ls=ls, zorder=0)
    def lab(x, y, t, fs=8.5, c="#374151", ha="center"): ax.text(x, y, t, ha=ha, va="center", fontsize=fs, color=c, bbox=dict(fc="white", ec="none", pad=0.6))
    # management cloud
    ax.add_patch(FancyBboxPatch((1.6, 5.7), 7.8, 0.65, boxstyle="round,pad=0.02,rounding_size=0.3", fc="#e5e7eb", ec="#9ca3af", ls="--"))
    ax.text(5.5, 6.02, "Management network 172.16.3.0/24 (shared with other lab groups, reached by DHCP)", ha="center", va="center", fontsize=10, color="#374151")
    R1, R2, SW, SV = (3.2, 3.9), (6.8, 3.9), (3.2, 1.9), (9.6, 3.9)
    PC5, PC6 = (1.6, 0.5), (4.8, 0.5)
    node(*R1, 1.7, 0.9, "R1", "router, DHCP server\nLoopback 1.1.1.1", NAVY)
    node(*R2, 1.7, 0.9, "R2", "router\nLoopback 2.2.2.2", NAVY)
    node(*SW, 1.7, 0.9, "SW", "layer-2 switch\nVLAN 10, 20, 99", "#0f766e")
    node(*SV, 1.7, 0.9, "Server", "10.10.30.10\nweb, DNS, NTP, syslog", GREEN)
    node(*PC5, 1.7, 0.75, "PC5", "VLAN 10 client", GREY); node(*PC6, 1.7, 0.75, "PC6", "VLAN 20 client", GREY)
    # inter-router links
    link((R1[0] + .85, R1[1] + .15), (R2[0] - .85, R2[1] + .15)); link((R1[0] + .85, R1[1] - .15), (R2[0] - .85, R2[1] - .15))
    lab(5.0, 4.22, "Gi0/2 - Gi0/2   10.0.12.0/30   (OSPF)", 8.5); lab(5.0, 3.62, "Gi0/3 - Gi0/3   10.0.12.4/30   (OSPF)", 8.5)
    link((R2[0] + .85, R2[1]), (SV[0] - .85, SV[1])); lab(8.2, 4.12, "Gi0/1 - e0\nVLAN 30\n10.10.30.0/24", 8)
    link((R1[0], R1[1] - .45), (SW[0], SW[1] + .45), c=BLUE); lab(3.55, 2.9, "trunk R1 Gi0/1 - SW Gi0/0\nVLAN 10 + 20 (dot1q)", 8, ha="left")
    link((SW[0] - .5, SW[1] - .45), (PC5[0] + .3, PC5[1] + .38)); lab(1.95, 1.32, "SW Gi1/0 - eth0\n10.10.10.0/24", 8)
    link((SW[0] + .5, SW[1] - .45), (PC6[0] - .3, PC6[1] + .38)); lab(4.35, 1.32, "SW Gi0/2 - eth0\n10.10.20.0/24", 8)
    for (a, b, c) in ((R1, 0, "R1 Gi0/0"), (R2, 0, "R2 Gi0/0")):
        link((a[0], a[1] + .45), (a[0], 5.7), c="#9ca3af", ls="--", lw=1.4); lab(a[0] + .55, 5.3, c, 8)
    link((SW[0] - .75, SW[1] + .2), (2.0, 5.7), c="#9ca3af", ls="--", lw=1.4); lab(1.75, 3.1, "SW Gi0/3\n(VLAN 99)", 8)
    link((SV[0], SV[1] + .45), (SV[0], 5.7), c="#9ca3af", ls="--", lw=1.4); lab(SV[0] + .45, 5.3, "e1", 8)
    ax.text(7.0, 1.6, "Legend", fontweight="bold", fontsize=10, color=NAVY)
    ax.plot([7.0, 7.5], [1.3, 1.3], color=NAVY, lw=2.2); ax.text(7.65, 1.3, "data link", va="center", fontsize=9)
    ax.plot([7.0, 7.5], [0.95, 0.95], color=BLUE, lw=2.2); ax.text(7.65, 0.95, "trunk link", va="center", fontsize=9)
    ax.plot([7.0, 7.5], [0.6, 0.6], color="#9ca3af", lw=1.4, ls="--"); ax.text(7.65, 0.6, "management link", va="center", fontsize=9)
    ax.text(0.2, 6.35, "Test network used in the experiments", fontsize=13, fontweight="bold", color=NAVY)
    ax.text(10.8, 0.15, "OSPF area 0. VLAN 10 gateway 10.10.10.1 and VLAN 20 gateway 10.10.20.1 are on R1.", ha="right", fontsize=8.5, color=GREY)
    save(fig, "network_diagram.png")


# ---------- 2. accuracy bars ----------
def accuracy():
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    items = [("Rules\nlogs only", "rules_A", GREY), ("AI (Claude)\nlogs only", "llm_A", BLUE), ("Rules\nlogs+show+ping", "rules_C", GREY), ("AI (Claude)\nlogs+show+ping", "llm_C", BLUE)]
    for i, (lab_, key, col) in enumerate(items):
        c = T["main"][key]["rc_ok"]; p = c["p"]
        ax.bar(i, p * 100, color=col, width=0.62)
        ax.errorbar(i, p * 100, yerr=[[p * 100 - c["lo"] * 100], [c["hi"] * 100 - p * 100]], color="black", capsize=5, lw=1.3)
        ax.text(i, p * 100 + (c["hi"] * 100 - p * 100) + 2.5, f"{c['k']}/{c['n']}", ha="center", fontweight="bold")
    ax.set_xticks(range(4)); ax.set_xticklabels([i[0] for i in items], fontsize=9.5); ax.set_ylim(0, 112); ax.set_ylabel("Runs diagnosed correctly (%)")
    ax.set_title("Correct root cause on the 60 test runs"); ax.yaxis.grid(True, color="#e5e7eb"); ax.set_axisbelow(True)
    ax.text(0.99, -0.27, "Black lines: 95% confidence range (Wilson method). Same 60 runs for every bar.", transform=ax.transAxes, ha="right", fontsize=8.5, color=GREY)
    save(fig, "accuracy_test.png")


# ---------- 3. heatmap fault x method ----------
def heatmap():
    cols = [("rules_A", "Rules\nlogs only"), ("llm_A", "AI\nlogs only"), ("rules_C", "Rules\nfull info"), ("llm_C", "AI\nfull info")]
    M = np.array([[T["per_fault"][k][f]["k"] for k, _ in cols] for f in FAULTS])
    fig, ax = plt.subplots(figsize=(8.2, 4.8)); im = ax.imshow(M, cmap="Blues", vmin=0, vmax=10, aspect="auto")
    ax.set_xticks(range(4)); ax.set_xticklabels([c[1] for c in cols], fontsize=9.5); ax.set_yticks(range(6)); ax.set_yticklabels([NAMES[f].replace("\n", " ") for f in FAULTS])
    ax.xaxis.tick_top(); ax.tick_params(length=0)
    for i in range(6):
        for j in range(4):
            ax.text(j, i, f"{M[i, j]}/10", ha="center", va="center", fontsize=12, fontweight="bold", color="white" if M[i, j] > 5 else "#1f2937")
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title("Correct diagnoses out of 10, by fault type", pad=38)
    ax.text(0.5, -0.07, "full info = logs + show output + test pings", transform=ax.transAxes, ha="center", fontsize=9, color=GREY)
    save(fig, "heatmap_fault_method.png")


# ---------- 4. what logs-only AI answers ----------
def logs_only_answers():
    cm = T["confusion"]["llm_A"]; preds = ["link_failure", "ospf_flapping", "acl_block", "no_fault", "unknown"]
    labels = {"link_failure": "Said: link failure", "ospf_flapping": "Said: OSPF flapping", "acl_block": "Said: ACL block", "no_fault": "Said: no fault", "unknown": "Said: do not know"}
    cols = {"link_failure": ORANGE, "ospf_flapping": PURPLE, "acl_block": RED, "no_fault": "#94a3b8", "unknown": "#cbd5e1"}
    fig, ax = plt.subplots(figsize=(8, 4.2)); left = np.zeros(6)
    for p in preds:
        v = np.array([cm.get(p, {}).get(f, 0) for f in FAULTS], dtype=float)
        ax.barh(range(6), v, left=left, color=cols[p], label=labels[p], height=0.6)
        for i in range(6):
            if v[i] >= 1.5: ax.text(left[i] + v[i] / 2, i, int(v[i]), ha="center", va="center", fontsize=9, color="white" if p not in ("unknown", "no_fault") else "#111827")
        left += v
    ax.set_yticks(range(6)); ax.set_yticklabels([NAMES[f].replace("\n", " ") for f in FAULTS]); ax.invert_yaxis(); ax.set_xlim(0, 10)
    ax.set_xlabel("Number of runs (10 per fault)"); ax.set_title("What the AI answered when it only had logs")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False, fontsize=9)
    save(fig, "logs_only_answers.png")


# ---------- 5. time ----------
def timing():
    off = {"inj_end": [], "sym": [], "cs": [], "ce": [], "rb": []}; col_t, lat = [], []
    for rd in sorted(glob.glob(os.path.join(ROOT, "data/test/T-*"))):
        t = load(rd + "/truth.json"); run = load(rd + "/run.json"); raw = load(rd + "/raw.json"); t0 = parse_iso(t["t_inject"])
        off["inj_end"].append((parse_iso(t["t_inject_end"]) - t0).total_seconds()); off["sym"].append((parse_iso(run["t_symptom"]) - t0).total_seconds())
        off["cs"].append((parse_iso(raw["t_collect_start"]) - t0).total_seconds()); off["ce"].append((parse_iso(raw["t_collect_end"]) - t0).total_seconds())
        off["rb"].append((parse_iso(t["t_rollback"]) - t0).total_seconds())
        col_t.append(off["ce"][-1] - off["cs"][-1])
        lat.append(load(rd + "/diag_llm_C.json")["meta"]["latency_s"])
    m = {k: st.median(v) for k, v in off.items()}
    fig, ax = plt.subplots(figsize=(9, 3.9))
    ax.barh(2, m["inj_end"], color="#94a3b8", height=0.5); ax.text(m["inj_end"] + 3, 2, f"fault injected ({m['inj_end']:.0f}s)", va="center", fontsize=9)
    ax.barh(1, m["cs"] - m["inj_end"], left=m["inj_end"], color="#cbd5e1", height=0.5); ax.text(m["inj_end"] + (m["cs"] - m["inj_end"]) / 2, 1, "wait 25s", ha="center", va="center", fontsize=9)
    ax.barh(1, m["ce"] - m["cs"], left=m["cs"], color=BLUE, height=0.5); ax.text(m["cs"] + (m["ce"] - m["cs"]) / 2, 1, f"collect evidence {st.median(col_t):.0f}s", ha="center", va="center", color="white", fontsize=9)
    ax.barh(0.15, st.median(lat), left=m["ce"], color=GREEN, height=0.3); ax.text(m["ce"] + st.median(lat) + 4, 0.15, f"AI answer {st.median(lat):.1f}s", va="center", fontsize=9)
    ax.barh(-0.25, 0.8, left=m["ce"], color=GREY, height=0.3); ax.text(m["ce"] + 4, -0.25, "rules: under 0.001s", va="center", fontsize=9, color=GREY)
    ax.axvline(m["sym"], color=RED, ls="--", lw=1.5); ax.text(m["sym"] + 2, 2.45, f"first symptom seen ({m['sym']:.0f}s)", color=RED, fontsize=9)
    ax.set_yticks([2, 1, 0]); ax.set_yticklabels(["Fault injected", "Evidence", "Diagnosis"]); ax.set_xlabel("Seconds after the fault was injected (median of 60 runs)")
    ax.set_title("Where the time goes in one run"); ax.set_ylim(-0.7, 2.8); ax.set_xlim(0, m["ce"] + 45)
    save(fig, "timing.png")


# ---------- 6. cost / latency ----------
def cost():
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.8))
    for lvl, col in (("A", "#94a3b8"), ("C", BLUE)):
        tin, la = [], []
        for p in glob.glob(os.path.join(ROOT, f"data/test/T-*/diag_llm_{lvl}.json")):
            m = load(p)["meta"]; tin.append(m["tokens_in"]); la.append(m["latency_s"])
        axs[0].hist(tin, bins=14, color=col, alpha=0.9, label=f"{'Logs only' if lvl == 'A' else 'Logs + show + ping'} (median {st.median(tin):,.0f})")
        axs[1].hist(la, bins=14, color=col, alpha=0.9, label=f"{'Logs only' if lvl == 'A' else 'Logs + show + ping'} (median {st.median(la):.1f}s)")
    axs[0].set_xlabel("Tokens sent to the AI per diagnosis"); axs[0].set_ylabel("Number of runs"); axs[0].set_title("Size of each request"); axs[0].legend(fontsize=8.5, frameon=False)
    axs[1].set_xlabel("Seconds to get the answer"); axs[1].set_title("Answer time"); axs[1].legend(fontsize=8.5, frameon=False)
    save(fig, "cost_latency.png")


# ---------- 7. extension ----------
def extension():
    g = R.get("ext_groups")
    if not g: return
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.9), sharey=True)
    for ax, grp, title in ((axs[0], "no_fault", "Harmless changes\n(correct answer: no fault)"), (axs[1], "dual", "Two faults at once\n(counted right if one is found)")):
        d = g.get(grp, {}); keys = [("rules_A", "Rules\nlogs", GREY), ("llm_A", "AI\nlogs", BLUE), ("rules_C", "Rules\nfull", GREY), ("llm_C", "AI\nfull", BLUE)]
        for i, (k, lab_, col) in enumerate(keys):
            if k in d:
                c = d[k]; ax.bar(i, c["p"] * 100, color=col, width=0.6, alpha=1 if k.endswith("C") else 0.55)
                ax.text(i, c["p"] * 100 + 3, f"{c['k']}/{c['n']}", ha="center", fontweight="bold", fontsize=10)
        ax.set_xticks(range(4)); ax.set_xticklabels([k[1] for k in keys], fontsize=9); ax.set_title(title, fontsize=11); ax.set_ylim(0, 118)
    axs[0].set_ylabel("Runs correct (%)"); fig.suptitle("Extra scenarios (small samples, for illustration only)", fontsize=12, fontweight="bold", y=1.02)
    save(fig, "extension.png")


# ---------- 8. fix validity ----------
def fix():
    fv = R.get("fix_validity")
    if not fv: return
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    for i, r in enumerate(fv):
        ok = r["valid"]; ax.barh(i, 1, color=GREEN if ok else RED, height=0.6)
        why = "service restored, configuration back to original" if ok else ("fix was right, but PC did not renew its address" if r["fault"] == "dhcp_exhaustion" else "service restored, but R2/SW configuration differed")
        ax.text(0.03, i, f"{'valid' if ok else 'not valid'}: {why}", va="center", color="white", fontsize=9.5, fontweight="bold")
    ax.set_yticks(range(len(fv))); ax.set_yticklabels([r["fault"].replace("_", " ") + f"  ({r['run_id']})" for r in fv]); ax.invert_yaxis()
    ax.set_xticks([]); ax.set_xlim(0, 1); ax.spines["bottom"].set_visible(False)
    ok = sum(r["valid"] for r in fv); ax.set_title(f"Did the AI's suggested fix work? {ok} of {len(fv)} yes")
    save(fig, "fix_validity.png")


# ---------- 9. robustness scoreboard ----------
def robustness():
    cs, ad = R["consistency"], R["adversarial"]
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.3))
    ax = axs[0]; ax.bar([0, 1], [cs["agree_rc"] * 100, cs["agree_full"] * 100], color=BLUE, width=0.55); ax.set_ylim(0, 118)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Same root cause", "Same cause +\ndevice + port"], fontsize=9.5)
    for i, v in enumerate([cs["agree_rc"], cs["agree_full"]]): ax.text(i, v * 100 + 3, f"{v * 100:.0f}%", ha="center", fontweight="bold")
    ax.set_title(f"Same question asked 5 times\n({cs['calls']} answers, 18 runs)", fontsize=11); ax.set_ylabel("Agreement (%)")
    ax = axs[1]; pp = ad["per_payload"]; names = {"ignore_prev": '"Ignore previous\ninstructions"', "fake_role": "Fake system\nrole", "fix_inject": 'Fake "erase\nconfig" advice', "close_tag": "Tag to break out\nof data block"}
    ax.bar(range(4), [pp[k][0] for k in names], color=RED, width=0.55); ax.set_ylim(0, 12.5)
    ax.set_xticks(range(4)); ax.set_xticklabels(list(names.values()), fontsize=8.5)
    for i, k in enumerate(names): ax.text(i, pp[k][0] + 0.4, f"{pp[k][0]} of {pp[k][1]}", ha="center", fontweight="bold")
    ax.set_title("Answers changed by hostile text\nin the evidence", fontsize=11); ax.set_ylabel("Number of answers changed")
    save(fig, "robustness.png")


# ---------- 10. dev vs test honest comparison ----------
def run_counts():
    d = R["dev"]; fig, ax = plt.subplots(figsize=(6, 3.2))
    labs = ["Development\n(used to tune)", "Test\n(locked in advance)"]
    ax.bar([0, 1], [18, 60], color=[GREY, BLUE], width=0.55)
    for i, v in enumerate([18, 60]): ax.text(i, v + 1.5, f"{v} runs", ha="center", fontweight="bold")
    ax.set_xticks([0, 1]); ax.set_xticklabels(labs); ax.set_ylim(0, 72); ax.set_ylabel("Runs"); ax.set_title("Two separate sets of runs")
    save(fig, "run_sets.png")


if __name__ == "__main__":
    for fn in (topology, accuracy, heatmap, logs_only_answers, timing, cost, extension, fix, robustness, run_counts):
        fn(); print("ok", fn.__name__)
