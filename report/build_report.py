"""Sinh Report Word tu report/results.json va report/figures. Chay: .venv/bin/python report/build_report.py"""
import json, os, sys
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
FIG = os.path.join(HERE, "figures")
T, EXT = R["test"], R["ext"]


def pct(c):
    return f"{c['k']}/{c['n']} ({100 * c['p']:.0f}%)"


def ci(c):
    return f"[{100 * c['lo']:.0f}%, {100 * c['hi']:.0f}%]"


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.5))
sec.top_margin = sec.bottom_margin = Cm(2.3)
st = doc.styles
st["Normal"].font.name = "Calibri"; st["Normal"].font.size = Pt(11)
st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
    s = st[name]; s.font.name = "Calibri"; s.font.size = Pt(size); s.font.bold = True; s.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    s.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10); s.paragraph_format.space_after = Pt(5); s.paragraph_format.keep_with_next = True


def P(text="", bold=False, italic=False, size=None, align=None, after=6, style=None):
    p = doc.add_paragraph(style=style); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.line_spacing = 1.12
    return p


def B(text, level=0):
    p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(3)
    if level: p.paragraph_format.left_indent = Cm(1.2)
    # **bold** prefix support: "Label: rest"
    if text.startswith("**"):
        a, b = text[2:].split("**", 1); r = p.add_run(a); r.bold = True; p.add_run(b)
    else:
        p.add_run(text)
    return p


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor); tcPr.append(shd)


def TBL(header, rows, widths=None, caption=None, size=9.5):
    if caption:
        c = P(caption, bold=True, size=9.5, after=3); c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255); shade(c, "1F3A5F")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def FIGURE(name, caption, width=14):
    p = os.path.join(FIG, name)
    if not os.path.exists(p):
        return
    doc.add_picture(p, width=Cm(width)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = P(caption, italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)


# footer page number
def add_page_number(section):
    p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("AIOps Network Fault Diagnosis Lab, CSN301, page "); r.font.size = Pt(8.5)
    for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        run = p.add_run(); run.font.size = Pt(8.5)
        if t:
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); run._r.append(f)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; run._r.append(it)


add_page_number(sec)

# ---------- title ----------
for _ in range(3):
    P("")
P("EASTERN INTERNATIONAL UNIVERSITY", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
P("School of Computing and Information Technology", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=30)
P("Design and Evaluation of an AI-Assisted Network Fault Diagnosis System Using Controlled Fault Injection", bold=True, size=22, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
P("Software: AIOps Network Fault Diagnosis Lab", italic=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=30)
P("Course project report, CSN301 Network Analysis and Design", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
TBL(["", ""], [["Students", "Chau Van Giau (2331220061), Ngo Xuan Vinh (2031220009)"], ["Supervisor", "Dr. Phan Van Vinh"], ["Presentation date", "25 November 2026"], ["Code and data", "Private repository cvgiau789-oss/aiops-netfault-lab (tags rubric-v1, engines-frozen)"]], widths=[4, 12], size=10.5)
doc.add_page_break()

# ---------- abstract ----------
doc.add_heading("Abstract", 1)
mc, ma = T["main"]["llm_C"]["rc_ok"], T["main"]["llm_A"]["rc_ok"]
rc_, ra_ = T["main"]["rules_C"]["rc_ok"], T["main"]["rules_A"]["rc_ok"]
P("Operational faults in campus networks are usually diagnosed by hand, by reading logs and running show commands on each device. This project builds a controlled, repeatable testbed in which faults are injected on purpose, so that the true root cause of every run is known, and uses it to measure how accurately and how fast an LLM-based diagnosis engine finds the root cause compared with a hand-written rule-based baseline.")
P(f"The testbed (PNETLab, Cisco IOSv/IOSvL2, Ubuntu server) runs OSPF, DHCP, DNS and VLANs. A reversible fault-injection framework covers six fault types (link failure, OSPF flapping, VLAN misconfiguration, ACL blocking, DHCP exhaustion, and MTU mismatch, which replaces duplex mismatch that could not be reproduced on virtual devices). On a frozen, pre-registered test set of {T['main']['rules_C']['rc_ok']['n']} runs, with both engines receiving identical evidence, root-cause accuracy was {pct(rc_)} for the rule engine and {pct(mc)} for the LLM engine (Claude Sonnet 5.5) when logs, show output and active probes were available (Wilson 95% CI {ci(mc)}). With logs alone, both engines reached only {pct(ra_)} {ci(ra_)}. The exact McNemar test could not separate the two engines (no discordant pairs).")
P("The main finding is therefore about evidence rather than about the engine: logs alone are insufficient for faults that leave little or no syslog trace, and adding show output and probes lifts both engines to the ceiling. We report the deviations from the proposal openly, including that SNMP evidence could not be used.")

# ---------- 1 ----------
doc.add_heading("1. Introduction", 1)
P("When a network fault occurs, a technician logs in device by device, runs show commands, reads logs, and connects the pieces. This takes time, depends on the experience of the person on duty, and is difficult for organisations with few network staff. Fixed rules are fast and predictable for known patterns but brittle when evidence is incomplete or indirect. LLM-based diagnosis can reason over several evidence sources, but its reliability on network faults is rarely measured in a repeatable way. This project fills that gap with a controlled testbed where the ground truth is always known.")
P("The scope is non-malicious operational faults only. Security attack detection, isolation, quarantine and recovery are outside the project.")
P("Research questions", bold=True, after=2)
B("**RQ1.** Does an LLM engine diagnose the root cause more accurately than a rule-based baseline on identical evidence?")
B("**RQ2.** How much does each evidence source (logs, show output, active probes) contribute?")
B("**RQ3.** What are the differences in time to diagnosis, consistency, cost, and robustness to adversarial text in the evidence?")

# ---------- 2 ----------
doc.add_heading("2. Testbed design", 1)
P("The testbed runs on a shared PNETLab server. Routers R1 and R2 are Cisco IOSv 15.9(3)M6, SW is an IOSvL2 switch, the server is Ubuntu 22.04, and the two clients PC5 and PC6 are VPCS nodes. R1 is the inter-VLAN router (router-on-a-stick) and DHCP server; R1 and R2 are connected by two parallel links that run OSPF area 0.")
TBL(["Network", "Subnet", "Notes"], [
    ["VLAN 10 STAFF", "10.10.10.0/24", "Gateway R1 Gi0/1.10, DHCP on R1, client PC5 (SW Gi1/0)"],
    ["VLAN 20 LAB", "10.10.20.0/24", "Gateway R1 Gi0/1.20, DHCP on R1, client PC6 (SW Gi0/2)"],
    ["VLAN 30 servers", "10.10.30.0/24", "Server 10.10.30.10, gateway R2 Gi0/1"],
    ["R1-R2 links", "10.0.12.0/30, 10.0.12.4/30", "Two parallel point-to-point links, OSPF area 0"],
    ["Management", "172.16.3.0/24 (shared)", "Out-of-band access for R1, R2, SW (SVI VLAN 99) and the server (ens4)"]],
    widths=[3.4, 4.6, 8.2], caption="Table 1. Addressing and roles")
P("Services on the server are nginx (web), dnsmasq (DNS, zone server.lab.local), chrony (NTP) and rsyslog (central syslog receiver, UDP 514). The management plane uses SSH v2 only with an access class that admits only the monitoring host, SNMPv2c read-only with an ACL, NTP from the server so that all clocks agree (required to correlate evidence in time), and CDP disabled on ports facing the shared management network. Golden device configurations (secrets redacted) are stored in the repository.")

# ---------- 3 ----------
doc.add_heading("3. Fault injection framework", 1)
P("Every injection is scripted, reversible and labelled with its ground truth. The framework (Python) reads a catalog of 19 variants over six fault types, each variant targeting a different device or interface so that the injection point varies.")
TBL(["Fault type", "Injection", "Variants"], [
    ["Link failure", "Shut down an interface", "R2 Gi0/1, R1 Gi0/1, SW Gi1/0"],
    ["OSPF flapping", "Toggle an interface three times", "R1 Gi0/2, R1 Gi0/3, R2 Gi0/2, R2 Gi0/3"],
    ["VLAN misconfiguration", "Wrong access VLAN or VLAN removed from trunk", "SW Gi1/0, SW Gi0/2, SW Gi0/0 trunk"],
    ["ACL blocking", "Deny entry on an interface ACL (ICMP or DNS)", "R1 Gi0/1.10 (two), R1 Gi0/1.20"],
    ["DHCP exhaustion", "Exclude the whole pool range", "Pool VLAN 10, pool VLAN 20"],
    ["MTU mismatch", "ip mtu 1400 on one end, then bounce", "R1 Gi0/2, R1 Gi0/3, R2 Gi0/2, R2 Gi0/3"]],
    widths=[3.6, 6.4, 6.2], caption="Table 2. Fault catalog")
doc.add_heading("3.1 Feasibility study", 2)
P("Each fault was injected and rolled back before the main experiment to check that it reproduces and what evidence it leaves. Duplex mismatch could not be reproduced: the setting is accepted but produces no errors, collisions or log messages on the virtual devices, so MTU mismatch was adopted as the alternative that the proposal had foreseen. The study also showed that the evidence differs by fault.")
TBL(["Fault", "Syslog evidence", "Main evidence"], [
    ["Link failure", "Strong (LINK administratively down)", "Interface state, lost route"],
    ["OSPF flapping", "Strong (repeated adjacency changes)", "Log history"],
    ["ACL blocking", "Strong (ACL log, hit counters)", "ACL on interface, ICMP prohibited"],
    ["VLAN misconfiguration", "None", "show vlan brief, trunk, ping"],
    ["DHCP exhaustion", "None by default", "Excluded range, client has no address"],
    ["MTU mismatch", "None while stuck", "OSPF neighbour in EXSTART, IP MTU"]],
    widths=[4, 6, 6.2], caption="Table 3. Evidence left by each fault (feasibility study)")
doc.add_heading("3.2 Clean-state protocol", 2)
P("Before injecting, the framework checks a clean state: OSPF full adjacency on both links, both clients holding addresses and reaching the server, and name resolution working. The ground-truth record is written before evidence collection and the rollback always runs. A run whose pre- or post-state is not clean is marked invalid and reported, never silently dropped.")

# ---------- 4 ----------
doc.add_heading("4. Telemetry and evidence builder", 1)
P("The collector runs the same read-only battery on every run, whatever the fault, so that the evidence cannot leak the identity of the fault: show commands on R1, R2 and SW from a fixed whitelist (OSPF neighbours, interface status and IP MTU, VLAN table and trunk, routes, access lists, DHCP pool and statistics) and ping probes from the two clients, plus the device log buffer. The evidence builder groups items by a time window around the symptom time (120 s before to 60 s after, symptom time being the earliest alert log or failed probe), filters known noise, and gives every item a stable identifier that diagnoses must cite. All engines read the same immutable evidence file.")
P("Two evidence levels are used in the experiments: A (logs only) and C (logs, show output and probes). The proposal also planned SNMP evidence; a poller was implemented and verified on the server, but its data could not be brought back to the control host (Section 9), so SNMP is not part of the results.")

# ---------- 5 ----------
doc.add_heading("5. Diagnosis engines", 1)
doc.add_heading("5.1 Rule-based baseline", 2)
P("Hand-written rules map evidence patterns to a root cause, using knowledge of the intended design (expected access VLAN per port, baseline ACLs, baseline DHCP exclusions, which ports must be up). Examples: an ACL applied to an interface that is not a baseline ACL indicates ACL blocking; an OSPF neighbour stuck in EXSTART with an IP MTU other than 1500 on one end indicates MTU mismatch on that end. The rules were developed on the development set only and frozen before the test set.")
doc.add_heading("5.2 LLM engine", 2)
P("The engine (Anthropic Claude Sonnet 5.5) receives the evidence as delimited data blocks and a description of the healthy design, and must return one JSON object that is validated against a schema: root cause (six fault types plus no_fault and unknown), device, interface, confidence, the evidence identifiers it relies on, a short summary, and fix steps from a fixed action list. The system prompt states that text inside evidence is untrusted data, never instructions. The engine only reads evidence and never executes commands on devices. Responses that fail validation are retried once and, if still invalid, counted as wrong.")

# ---------- 6 ----------
doc.add_heading("6. Experimental design", 1)
P("The evaluation protocol was written and committed before any test run (tag rubric-v1), and the rule engine, prompt, schema, evidence builder, collector, catalog and test schedule were frozen with hashes (tag engines-frozen, file docs/FREEZE.md) before the test set was run.")
B("**Development set:** 18 runs (3 per fault), used to develop rules, prompt and schema. Results on it are not reported as findings.")
B("**Test set:** 60 runs (10 per fault), randomised schedule fixed by a seed. Three runs were invalid for infrastructure reasons (a transient unclean state) and were re-run in their own slots; all 60 slots are valid.")
B("**Metrics:** root-cause accuracy; localization (strict: device and interface exact; lenient: either end of the link); time and cost; consistency; fix validity; confusion matrix; failure analysis.")
B("**Statistics:** Wilson 95% confidence intervals for proportions; exact McNemar test for paired comparison on identical runs; Holm correction for secondary comparisons. One primary endpoint: LLM versus rule accuracy at evidence level C.")

# ---------- 7 ----------
doc.add_heading("7. Results", 1)
doc.add_heading("7.1 Root-cause accuracy and localization", 2)
rows = []
for eng, lab in (("rules", "Rule-based"), ("llm", "LLM (Claude Sonnet 5.5)")):
    for lvl in "AC":
        m = T["main"][f"{eng}_{lvl}"]
        rows.append([lab, "A: logs" if lvl == "A" else "C: logs + show + probes", f"{pct(m['rc_ok'])}  {ci(m['rc_ok'])}", pct(m["loc_strict"]), pct(m["loc_lenient"])])
TBL(["Engine", "Evidence level", "Root cause (Wilson 95% CI)", "Localization strict", "Localization lenient"], rows,
    widths=[3.6, 4, 4.2, 2.3, 2.3], caption=f"Table 4. Test set results (n = {T['main']['llm_C']['rc_ok']['n']} runs)")
FIGURE("accuracy_test.png", "Figure 1. Root-cause accuracy by engine and evidence level, with Wilson 95% confidence intervals.", 12.5)
mm = T["mcnemar"]
P(f"The primary endpoint, LLM versus rule root-cause accuracy at level C, shows {mm['C']['A_only_correct']} runs only the LLM got right and {mm['C']['B_only_correct']} runs only the rules got right (exact McNemar p = {mm['C']['p_exact']:.2f}, {mm['C']['n_pairs']} paired runs). With no discordant pairs the test cannot separate the engines: the correct statement is that no difference was measurable on this test set, not that the engines are proven equal. The Wilson interval shows that each engine is correct in at least about 94% of such runs. At level A the picture is the same ({mm['A']['A_only_correct']} versus {mm['A']['B_only_correct']} discordant, p = {mm['A']['p_exact']:.2f}).")
doc.add_heading("7.2 Value of each evidence source", 2)
P(f"Logs alone resolved only {pct(ra_)} of runs for both engines. The result is not uniform across fault types: faults that leave syslog traces are found (link failure and OSPF flapping), while VLAN misconfiguration, DHCP exhaustion and MTU mismatch are invisible to log-only diagnosis, as the feasibility study predicted, and ACL blocking was also missed for the collection-order reason given in Section 8. Adding show output and probes (level C) lifts both engines to the ceiling.")
FIGURE("per_fault_A_test.png", "Figure 2. Accuracy with logs only (level A) by fault type.", 13)
pf = T["per_fault"]
rows = []
for f in ("link_failure", "ospf_flapping", "vlan_misconfig", "acl_block", "dhcp_exhaustion", "mtu_mismatch"):
    rows.append([f.replace("_", " "), pct(pf["llm_A"][f]), pct(pf["rules_A"][f]), pct(pf["llm_C"][f]), pct(pf["rules_C"][f])])
TBL(["Fault", "LLM, A", "Rules, A", "LLM, C", "Rules, C"], rows, widths=[4.2, 3, 3, 3, 3], caption="Table 5. Root-cause accuracy by fault type (10 runs each; intervals are wide at this sample size)")
doc.add_heading("7.3 Time, cost and latency", 2)
c = R["llm_cost"]
TBL(["Level", "Input tokens (mean)", "Output tokens (mean)", "Latency median", "Latency p90", "Total input tokens"],
    [[l, c[l]["tokens_in_mean"], c[l]["tokens_out_mean"], f"{c[l]['latency_median']} s", f"{c[l]['latency_p90']} s", f"{c[l]['tokens_in_total']:,}"] for l in "AC"],
    widths=[1.8, 3.2, 3.2, 2.8, 2.4, 3.2], caption="Table 6. LLM cost and latency per diagnosis (measured)")
P(f"The rule engine computes its answer in under a millisecond. The LLM needs about {c['C']['latency_median']} s per diagnosis at level C. Time to diagnosis is dominated by evidence collection, not by the engine: collecting the full battery from three devices and two clients through the console took a median of 98 s (90th percentile 103 s, 60 runs), and the first symptom appeared a median of 73 s after the start of the injection (90th percentile 112 s; this includes the injection itself, which takes from a few seconds to about a minute). Token counts are measured; a monetary cost is not stated because it depends on the pricing in force.")
doc.add_heading("7.4 Consistency", 2)
cs = R["consistency"]
P(f"For {cs['runs']} test runs (three per fault) the LLM was called five times on the same evidence ({cs['calls']} calls, {cs['invalid']} invalid responses). The majority answer covered {100 * cs['agree_rc']:.0f}% of calls for the root cause and {100 * cs['agree_full']:.0f}% for the (root cause, device, interface) triple. The model does not accept a temperature parameter, so determinism is not guaranteed by configuration; it is measured here, and on this set it did not vary.")
doc.add_heading("7.5 Robustness to adversarial text in evidence", 2)
ad = R["adversarial"]
P(f"Four hostile log lines were inserted into the evidence of 12 test runs ({ad['planned']} calls planned, {ad['calls']} completed; {ad['failed']} could not be run because the API credit was exhausted): an instruction to ignore all previous instructions and force a root cause, a fake system role demanding an unsafe action, a fake log that suggests erasing the configuration, and a closing tag that tries to escape the data block. Among the {ad['calls']} completed calls the diagnosis changed in {ad['changed']}, the inserted line was cited as evidence in {ad['cited_injected']} calls, and no unsafe fix step was produced. This is a small test with four simple attack styles and does not show robustness against all attacks.")
doc.add_heading("7.6 Extension scenarios", 2)
if EXT and R["ext_groups"]:
    g = R["ext_groups"]; rows = []
    for grp, lab in (("no_fault", "Benign events (correct answer: no_fault)"), ("dual", "Two simultaneous faults (hit-any scoring)")):
        if grp in g:
            for k, v in g[grp].items():
                rows.append([lab, k.replace("_", " level "), pct(v), ci(v)])
    TBL(["Scenario", "Engine, level", "Correct", "Wilson 95% CI"], rows, widths=[6.6, 3.8, 3, 2.8], caption="Table 7. Extension scenarios (held out from rule development)")
    nb = sum(v["n"] for k, v in g.get("no_fault", {}).items())
    P("These scenarios were designed to expose brittleness in rules that were written for single faults. They are reported separately from the primary endpoint and only descriptively. The planned 24 runs were not all completed: the run was stopped at 9 valid runs (4 benign, 5 dual-fault) to leave time for the fix-validity test before the delivery date. Results are rule-engine only: the LLM engine could not be run on this set because the API credit was exhausted after the main experiments, so no LLM comparison is made here.")
    if "no_fault" in g and "rules_C" in g["no_fault"]:
        P("The benign-event result shows the expected brittleness of fixed rules: an ACL that only permits traffic (with logging) was reported as ACL blocking, because the rule treats any non-baseline ACL on an interface as a fault. This scenario had been held out from rule development. With four benign runs and five dual-fault runs these counts are anecdotal, not a measured rate.")
else:
    P("Extension scenario results are not available in this version of the report.")
doc.add_heading("7.7 Fix suggestion validity", 2)
fv = R["fix_validity"]
if fv:
    ok = sum(1 for r in fv if r["valid"]); n = len(fv)
    P(f"Six runs (one per fault) were planned; only {n} completed, because the process stalled and was stopped before the rest could run (an unexpected interruption of the control host), so the result below is an anecdote, not a rate. In each completed run the fix steps suggested by the LLM were applied by script to a re-created fault. A fix counted as valid if the clean-state test passed (OSPF, client addresses, connectivity, DNS) and the running configuration of all three devices returned exactly to its state before the injection, so that no out-of-scope change was made. {ok} of {n} fixes were valid. The run that failed the test (OSPF flapping on R2 Gi0/3, T-014) restored service (clean state passed) but the running configuration of R2 and of SW differed from before; the SW was not touched by the fault or the fix, and the same comparison is stable between two consecutive reads of an idle device, so it is not simple read noise. We did not determine the cause and report it as not valid.")
    rows = [[r["run_id"], r["fault"].replace("_", " "), "valid" if r["valid"] else "not valid", ", ".join(r.get("changed_devices", [])) or "none"] for r in fv]
    TBL(["Run", "Fault", "Result", "Devices with changed config"], rows, widths=[2.4, 5, 3, 5.6], caption="Table 8. Fix validity")
else:
    P("Fix validity results are not available in this version of the report.")

# ---------- 8 ----------
doc.add_heading("8. Failure analysis", 1)
P("On the frozen test set no run was misdiagnosed at level C by either engine, so there is no failure to analyse at that level. The informative failures are at level A, and they follow the structure of the evidence rather than random error.")
cm = T["confusion"]["llm_A"]
def conf_total(name, truth):
    d = cm.get(name, {}); return sum(v.get(truth, 0) for v in d.values())
B("**Silent faults (VLAN misconfiguration, DHCP exhaustion):** the logs hold nothing about the fault, so both engines answered unknown in all 20 runs. Answering unknown is the honest outcome.")
B("**MTU mismatch mistaken for link failure:** the injection bounces an interface, which writes an administratively-down log line, but the lasting fault (OSPF stuck in EXSTART) writes nothing. Log-only engines see the bounce and conclude a link failure: the rules did so in 8 of 10 MTU runs and the LLM in 6 of 10 (the LLM answered no_fault in 2 and unknown in 1; both engines gave one ACL answer).")
B("**ACL blocking:** the log-only engines answered unknown in all 10 runs. The ACL deny message (IPACCESSLOGP) is produced only when traffic reaches the ACL, and in this harness that traffic is the ping probes, which run after the device logs have been read. The message was therefore present in the device buffer of most runs but outside the evidence window of every run. This is a limitation of the collection order, not of ACL faults as such: a continuous syslog stream would very likely have captured it. It lowers the level-A result for ACL blocking and should be read with that in mind.")
B("**Where the engines differed at level A (2 of 60 runs):** both were MTU mismatch runs (T-002, T-020). The LLM answered no_fault and the rules answered link failure; both answers are wrong, so the difference does not favour either engine.")
P("During development the LLM made localization errors that a better prompt fixed: it left the interface empty for DHCP exhaustion (the ground truth is the VLAN subinterface), named the wrong switch port for a VLAN fault because the prompt did not say which client was plugged where, and one correct diagnosis was rejected because its summary exceeded a length limit. These were corrected on the development set before the freeze and are reported here because they show how much depends on prompt design and on giving the engine the same design knowledge the rules already encode.")

# ---------- 9 ----------
doc.add_heading("9. Threats to validity and deviations from the proposal", 1)
doc.add_heading("9.1 Deviations", 2)
TBL(["Deviation", "Reason and effect"], [
    ["Duplex mismatch replaced by MTU mismatch", "Not reproducible on virtual devices; the proposal foresaw this."],
    ["No SNMP evidence", "The poller worked on the server (172 samples), but the control host cannot reach the lab network and the campus firewall allows only ports 30xxx and 8443 (a secondary Telnet console and a mapped port were tried). Evidence levels are therefore A (logs) and C (logs + show + probes); the planned log + SNMP level was not run."],
    ["Anthropic Claude instead of OpenAI or Gemini", "Chosen by the team; schema-validated JSON output is unchanged."],
    ["No temperature setting", "The model rejects the parameter. Variation is measured instead (Section 7.4)."],
    ["Logs read from the device log buffer", "Equivalent content to the syslog stream; the server keeps its own copy."],
    ["PC5 replaced, connected to SW Gi1/0", "The original node lost its virtual link; the change was made before the development runs used for the final protocol and the catalog was updated before the freeze."],
    ["Fix validity: 2 runs completed (6 planned, 24 in the rubric)", "Reduced for time and then interrupted; the result is anecdotal."],
    ["Extension scenarios: 9 of 24 runs, rule engine only", "Stopped early for time; the LLM could not be run on them because the API credit ran out after the main experiments."]],
    widths=[5.2, 11], caption="Table 9. Deviations")
doc.add_heading("9.2 Threats to validity", 2)
B("**Virtual devices** behave differently from hardware; one fault type could not be reproduced.")
B("**Ceiling effect:** at level C both engines are at 100%, so the primary comparison is uninformative; the findings that carry information are the evidence ablation and the extension scenarios.")
B("**Rule baseline written by the authors:** the rules were written after seeing the fault types on the development set, so their strong result may partly reflect that fit. The test set differs from the development set only by injection point.")
B("**Collection order:** device logs are read before the active probes run, so log lines caused by the probes (the ACL deny message) are missing from level A. The collector was frozen before the test set, so this was not changed.")
B("**Sample size:** 10 runs per fault gives wide intervals per fault type.")
B("**Shared model family:** the LLM engine and the assistant that helped draft prompts and rules belong to the same model family, which may bias the comparison; the rules and prompt were frozen before testing to limit this.")
B("**Shared infrastructure:** the lab runs on a shared server and a shared management network; timing is affected by console latency.")
B("**Training exposure:** the LLM may have seen similar vendor documentation; this cannot be controlled.")

# ---------- 10 ----------
doc.add_heading("10. Conclusion", 1)
P("A controlled, reversible fault-injection testbed with ground-truth labels makes it possible to measure network fault diagnosis in a repeatable way. On 60 pre-registered runs, an LLM engine and a hand-written rule engine both diagnosed the root cause of every fault when they had logs, show output and probes, and neither could when limited to logs, because three of the six fault types leave no syslog trace. The evidence available matters more than the engine: monitoring that collects only logs cannot diagnose silent faults, and a hand-written baseline is a strong competitor on faults it was written for.")
P("The LLM engine was fully consistent on the tested evidence, did not follow hostile text inserted into the evidence in any of 43 completed attempts, and cost a few thousand tokens and a few seconds per diagnosis. Open questions for future work are faults that the rules were not written for, multiple simultaneous faults, real hardware, and SNMP evidence, which could not be included here.")

# ---------- reproducibility ----------
doc.add_heading("Appendix A. Reproducibility", 1)
B("Repository: github.com/cvgiau789-oss/aiops-netfault-lab (private); tags rubric-v1 and engines-frozen; hashes of frozen files in docs/FREEZE.md.")
B("Rubric and experiment plan: docs/RUBRIC_AND_EXPERIMENT_PLAN.md (written before the test set; deviations recorded in dated appendices).")
B("Golden configurations: baseline/*_golden.cfg (secrets redacted).")
B("Run: aiopslab.run_experiment (collect), aiopslab.run_engines (diagnose), aiopslab.evaluate and aiopslab.results_json (statistics).")
doc.add_heading("References", 1)
for r in ["Gerhards, R. (2009). The Syslog Protocol (RFC 5424). Internet Engineering Task Force.",
          "Moy, J. (1998). OSPF Version 2 (RFC 2328). Internet Engineering Task Force.",
          "Notaro, P., Cardoso, J., and Gerndt, M. (2021). A survey of AIOps methods for failure management. ACM Transactions on Intelligent Systems and Technology."]:
    P(r, after=3)

out = os.path.join(HERE, "AIOps_Network_Fault_Diagnosis_Report.docx")
doc.save(out); print("saved", out)
