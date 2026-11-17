"""Report Word bang tieng Anh don gian. So lieu doc tu report/results.json, hinh tu report/figures.
Chay: .venv/bin/python report/build_report.py"""
import json, os
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json"))); FIG = os.path.join(HERE, "figures")
T, EXT, FV = R["test"], R["ext"], R["fix_validity"]
M, PF = T["main"], T["per_fault"]
def pct(c): return f"{c['k']}/{c['n']} ({100 * c['p']:.0f}%)"
def ci(c): return f"{100 * c['lo']:.0f}% to {100 * c['hi']:.0f}%"

doc = Document(); sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7); sec.left_margin = sec.right_margin = Cm(2.4); sec.top_margin = sec.bottom_margin = Cm(2.2)
st = doc.styles; st["Normal"].font.name = "Calibri"; st["Normal"].font.size = Pt(11); st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for name, size in (("Heading 1", 16), ("Heading 2", 13)):
    s = st[name]; s.font.name = "Calibri"; s.font.size = Pt(size); s.font.bold = True; s.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    s.paragraph_format.space_before = Pt(16 if name == "Heading 1" else 10); s.paragraph_format.space_after = Pt(5); s.paragraph_format.keep_with_next = True

def P(text="", bold=False, italic=False, size=None, align=None, after=6):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align is not None: p.alignment = align
    p.paragraph_format.space_after = Pt(after); p.paragraph_format.line_spacing = 1.15; return p

def B(text):
    p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(3); p.paragraph_format.line_spacing = 1.1
    if text.startswith("**"):
        a, b = text[2:].split("**", 1); r = p.add_run(a); r.bold = True; p.add_run(b)
    else: p.add_run(text)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor); tcPr.append(shd)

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
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

def FIGURE(name, caption, width=14.5):
    p = os.path.join(FIG, name)
    if not os.path.exists(p): return
    doc.add_picture(p, width=Cm(width)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER; doc.paragraphs[-1].paragraph_format.keep_with_next = True
    P(caption, italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)

def footer(section):
    p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = p.add_run("AIOps Network Fault Diagnosis Lab - CSN301 - page "); r.font.size = Pt(8.5)
    for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        run = p.add_run(); run.font.size = Pt(8.5)
        if t: f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); run._r.append(f)
        else: it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; run._r.append(it)
footer(sec)

# ---------------- title ----------------
for _ in range(3): P("")
P("EASTERN INTERNATIONAL UNIVERSITY", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
P("School of Computing and Information Technology", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=30)
P("Design and Evaluation of an AI-Assisted Network Fault Diagnosis System Using Controlled Fault Injection", bold=True, size=22, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
P("Software name: AIOps Network Fault Diagnosis Lab", italic=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=26)
P("Course project report - CSN301 Network Analysis and Design", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=22)
TBL(["", ""], [["Students", "Chau Van Giau (2331220061), Ngo Xuan Vinh (2031220009)"], ["Supervisor", "Dr. Phan Van Vinh"], ["Presentation date", "25 November 2026"], ["Code and data", "Private repository cvgiau789-oss/aiops-netfault-lab"]], widths=[4, 12], size=10.5)
doc.add_page_break()

# ---------------- summary ----------------
doc.add_heading("Summary", 1)
P("When a network breaks, an engineer usually logs in to each device, reads the logs, and types check commands until the cause is found. This is slow and depends on experience. We built a small lab network where we break things on purpose, so we always know the true cause. Then we measured how well two programs find that cause: a program of hand-written rules, and an AI model (Claude Sonnet 5.5).")
P(f"We ran 60 test cases, 10 for each of 6 kinds of fault. Both programs got the same information. When they could read the logs, the check-command output and a few test pings, both found the right cause in {pct(M['llm_C']['rc_ok'])} of the cases. When they could read only the logs, both found it in only {pct(M['llm_A']['rc_ok'])}. So the information given to the program mattered much more than which program was used. The AI was also stable (it gave the same answer every time we repeated a question) and it ignored fake instructions hidden in the data.")
P("We also report what did not go to plan: we could not collect SNMP data, one fault type had to be replaced, and some extra experiments are small. These are listed in Section 9.")

doc.add_heading("Words used in this report", 1)
TBL(["Word", "Meaning"], [
    ["Fault", "Something wrong in the network, for example a cable port switched off."],
    ["Root cause", "The real reason for the problem, for example \"port Gi0/1 on R2 is shut down\"."],
    ["Ground truth", "The true answer. We know it because we caused the fault ourselves."],
    ["Log", "A message a device writes about events, like \"link went down\"."],
    ["Show output", "The answer a device gives to a read-only check command."],
    ["Probe", "A test ping we send from a PC to see what still works."],
    ["Evidence", "All the information we give to a diagnosis program."],
    ["Rule program", "A program written by us with if-then rules, for example \"if the port is shut down, the cause is a link failure\"."],
    ["AI program", "The same job done by an AI model (Claude) that reads the evidence and writes the answer."],
    ["Level A / Level C", "Level A: the program sees logs only. Level C: logs, show output and probes."],
    ["Confidence range", "A range that tells how sure we can be about a percentage when we only have a limited number of tests (we use the Wilson method)."]],
    widths=[3.6, 12.6], caption="Table 1. Simple explanations")

# ---------------- 1 ----------------
doc.add_heading("1. Introduction", 1)
P("Faults happen every day in school and small-company networks: a link goes down, a routing protocol becomes unstable, a port is put in the wrong network (VLAN), a rule blocks good traffic, an address pool runs out. Finding the cause takes time and needs an experienced person.")
P("There are two ways to help. Fixed rules are fast and predictable for known problems but break easily when the clues are incomplete. An AI model can read many kinds of clues at once, but nobody had measured, in a repeatable way, how reliable it is on network faults. Our lab does this measurement, because every fault is created on purpose and the true cause is known.")
P("This project covers normal operating faults only. Attacks and security problems are not covered.")
P("Our three questions", bold=True, after=2)
B("**Question 1:** Is the AI more accurate than the hand-written rules when both get the same information?")
B("**Question 2:** Which kind of information helps most: logs, check-command output, or test pings?")
B("**Question 3:** How about speed, cost, stable answers, and fake instructions hidden in the data?")

# ---------------- 2 ----------------
doc.add_heading("2. The test network", 1)
P("The lab runs on a PNETLab server. It has two routers (R1, R2), one switch (SW), one Linux server and two PCs. R1 connects the VLANs and gives out addresses (DHCP). R1 and R2 are joined by two cables, so traffic has a spare path. The server provides a web page, name lookup (DNS), the time (NTP) and log collection. Figure 1 is a screenshot of the lab.")
FIGURE("pnetlab_topology.png", "Figure 1. Screenshot of the lab in PNETLab. MGMT is the shared management network; the green triangles show that the devices are running.", 16)
TBL(["Network", "Addresses", "What is on it"], [
    ["VLAN 10 (staff)", "10.10.10.0/24", "PC5 on SW port Gi1/0; gateway and DHCP on R1"],
    ["VLAN 20 (lab)", "10.10.20.0/24", "PC6 on SW port Gi0/2; gateway and DHCP on R1"],
    ["VLAN 30 (servers)", "10.10.30.0/24", "Server 10.10.30.10, gateway on R2"],
    ["R1 to R2", "10.0.12.0/30 and 10.0.12.4/30", "Two cables running the OSPF routing protocol"],
    ["Management", "172.16.3.0/24 (shared)", "Used to reach R1, R2, SW and the server for control"]],
    widths=[3.4, 4.6, 8.2], caption="Table 2. Addresses")
P("For safety, remote login uses SSH only and is limited to the monitoring computer. All devices get the time from the server, which is needed to line up events in time. The original settings of the three network devices are saved in the repository (passwords removed).")

# ---------------- 3 ----------------
doc.add_heading("3. How faults are created and removed", 1)
P("Every fault is made by a script and can be undone by a script. Before each test the program checks that the network is healthy. After each test it undoes the fault and checks again. The true answer is written down before any evidence is collected, and the diagnosis programs never see it.")
TBL(["Fault", "How we create it", "Where (variants)"], [
    ["Link failure", "Switch a port off", "R2 Gi0/1, R1 Gi0/1, SW Gi1/0"],
    ["OSPF flapping", "Switch a port off and on three times", "R1 Gi0/2, R1 Gi0/3, R2 Gi0/2, R2 Gi0/3"],
    ["VLAN mistake", "Put a port in the wrong VLAN, or remove a VLAN from the trunk", "SW Gi1/0, SW Gi0/2, SW Gi0/0"],
    ["ACL block", "A rule that blocks ping or DNS from one VLAN", "R1 Gi0/1.10 (two kinds), R1 Gi0/1.20"],
    ["DHCP pool empty", "Mark all addresses as unavailable", "VLAN 10 pool, VLAN 20 pool"],
    ["MTU mismatch", "Set a smaller packet size on one end of a link", "R1 Gi0/2, R1 Gi0/3, R2 Gi0/2, R2 Gi0/3"]],
    widths=[3.4, 6.6, 6.2], caption="Table 3. The six kinds of fault (19 variants in total)")
doc.add_heading("3.1 A first trial before the real experiment", 2)
P("We first tried every fault by hand to see that it works and what traces it leaves. One fault, \"duplex mismatch\", could not be reproduced: the virtual devices accept the setting but nothing changes. The proposal had already named MTU mismatch as the replacement, so we used that. The trial also showed that faults leave very different traces:")
TBL(["Fault", "Trace in the logs", "Where the clue really is"], [
    ["Link failure", "Strong", "Port status, missing route"],
    ["OSPF flapping", "Strong (repeated up and down messages)", "The log history"],
    ["ACL block", "Only when traffic hits the rule", "The rule on the port, ping answers"],
    ["VLAN mistake", "None", "VLAN table, trunk, ping"],
    ["DHCP pool empty", "None by default", "Settings of the pool, the PC has no address"],
    ["MTU mismatch", "None while it is stuck", "OSPF neighbour stuck, packet size"]],
    widths=[3.6, 6, 6.6], caption="Table 4. Traces left by each fault")

# ---------------- 4 ----------------
doc.add_heading("4. What the program collects", 1)
P("After a fault is created, a collector gathers the evidence. It runs exactly the same list of read-only commands every time, whatever the fault, so the evidence cannot give away which fault was used. It reads the device logs, runs check commands on R1, R2 and SW (routing neighbours, port status, VLAN table, routes, access lists, address pools) and sends test pings from the two PCs.")
P("Only evidence from a time window around the first sign of trouble is kept (2 minutes before to 1 minute after). Messages that have nothing to do with the problem are removed, and each piece of evidence gets a number so that an answer can point to the evidence it used. Both programs always read the same evidence file.")
P("We use two levels of evidence. Level A is logs only. Level C is logs plus check-command output plus test pings. The proposal also planned SNMP data (counters read from the devices). We built and tested an SNMP reader, but we could not bring its data back to the control computer through the campus firewall, so SNMP is not part of the results.")

# ---------------- 5 ----------------
doc.add_heading("5. The two diagnosis programs", 1)
doc.add_heading("5.1 The rule program", 2)
P("The rule program is a list of if-then rules that we wrote, using knowledge of how the network is supposed to look (which port belongs to which VLAN, which rules are normal, which ports should be up). For example: if an access list is attached to a port and it is not one of the normal ones, the cause is an ACL block on that port. If an OSPF neighbour is stuck and one end has a smaller packet size, the cause is an MTU mismatch on that end.")
doc.add_heading("5.2 The AI program", 2)
P("The AI program sends the evidence to the Claude Sonnet 5.5 model, together with a short description of how the healthy network looks. The model must answer in a fixed format: the cause, the device, the port, how sure it is, which evidence numbers it used, a short explanation and suggested fix steps. We check the format with a schema, and if it is wrong we ask once more.")
P("Two safety rules are built in. The evidence is marked as plain data, and the instructions tell the model never to obey anything written inside it. And the AI can only read: it never types commands on a device.")

# ---------------- 6 ----------------
doc.add_heading("6. How we ran the experiment", 1)
P("To keep the test fair, we wrote the scoring rules and the test plan first and saved them in the code repository before running any test (git tag \"rubric-v1\"). We split the runs into two sets (Figure 2):")
FIGURE("run_sets.png", "Figure 2. Two separate sets of runs.", 8.5)
B("**Development set (18 runs):** used to tune the rules and the AI instructions. We do not report these numbers as results.")
B("**Test set (60 runs):** 10 for each fault, in a random order. The rules, the AI instructions, the collector and the test plan were locked and saved (git tag \"engines-frozen\", with file fingerprints in docs/FREEZE.md) before the test set was run. Three runs failed for technical reasons (the lab was not clean before the start) and were repeated in the same place; all 60 are valid.")
P("How we score", bold=True, after=2)
B("**Right cause:** the program names the correct kind of fault.")
B("**Right place:** it also names the correct device and port (strict), or either end of the same link (lenient).")
B("**Statistics:** we show a 95% confidence range for every percentage. To compare the two programs on the same cases we use the McNemar test, which only looks at the cases where exactly one program was right.")

# ---------------- 7 ----------------
doc.add_heading("7. Results", 1)
doc.add_heading("7.1 How often the right cause was found", 2)
rows = []
for eng, lab in (("rules", "Rule program"), ("llm", "AI (Claude)")):
    for lvl in "AC":
        m = M[f"{eng}_{lvl}"]; rows.append([lab, "A: logs only" if lvl == "A" else "C: logs + show + pings", pct(m["rc_ok"]), ci(m["rc_ok"]), pct(m["loc_strict"])])
TBL(["Program", "Information given", "Right cause", "95% range", "Right device and port"], rows, widths=[3.2, 4.2, 3, 3, 3], caption="Table 5. Results on the 60 test runs")
FIGURE("accuracy_test.png", "Figure 3. Share of test runs diagnosed correctly.", 12)
mm = T["mcnemar"]
P(f"With level C, both programs were right in every run. There was no run where only one of them was right ({mm['C']['A_only_correct']} and {mm['C']['B_only_correct']}), so the McNemar test gives p = {mm['C']['p_exact']:.2f}, which means it cannot tell the two programs apart. This does not prove they are equal; it only says that on these 60 runs we could not measure a difference. The confidence range says that each program is right in at least about 94 of 100 similar cases. With level A the result is the same.")
doc.add_heading("7.2 Which information helps", 2)
P(f"Logs alone solved only {pct(M['llm_A']['rc_ok'])} of the runs, for both programs. Figure 4 shows why: it depends on the fault. Faults that write clear messages (link failure, OSPF flapping) were found. VLAN mistakes, empty DHCP pools and MTU mismatch write nothing useful in the logs, so a program that reads only logs cannot see them. Adding the check-command output and the test pings (level C) fixed this.")
FIGURE("heatmap_fault_method.png", "Figure 4. Correct diagnoses out of 10, for each fault type and each way of working (full info = logs + show output + test pings).", 12.5)
P("Figure 5 shows what the AI said when it had only logs. For faults with no trace in the logs it said \"do not know\", which is the honest answer. For MTU mismatch it mostly said \"link failure\", because the way we create this fault switches the port off and on, which leaves a log message about the port.")
FIGURE("logs_only_answers.png", "Figure 5. The AI's answers when it could read only logs.", 13)
P("Fault of ACL block was also missed with logs only, for a reason that comes from our way of collecting. The message that a rule blocked traffic is written only when traffic reaches the rule. In our program that traffic is the test pings, and they are sent after the logs have been read. So the message was not yet there. A system that reads logs all the time would probably have caught it. This lowers the logs-only result for ACL block, and it should be read with that in mind.")
doc.add_heading("7.3 Time and cost", 2)
c = R["llm_cost"]
FIGURE("timing.png", "Figure 6. Typical time for one run (middle value of 60 runs).", 13.5)
P(f"Most of the time is spent collecting evidence, not thinking. Collecting the evidence from three devices and two PCs took about 98 seconds (about 103 seconds in the slowest 10% of runs). The AI needed about {c['C']['latency_median']} seconds to answer, and the rule program under one thousandth of a second. The first sign of the fault was seen about 73 seconds after the start of the injection.")
FIGURE("cost_latency.png", "Figure 7. Size and answer time of each request to the AI.", 14)
TBL(["Information", "Words sent (tokens)", "Words received (tokens)", "Answer time (middle)", "Slowest 10%"],
    [["A: logs only", c["A"]["tokens_in_mean"], c["A"]["tokens_out_mean"], f"{c['A']['latency_median']} s", f"{c['A']['latency_p90']} s"],
     ["C: logs + show + pings", c["C"]["tokens_in_mean"], c["C"]["tokens_out_mean"], f"{c['C']['latency_median']} s", f"{c['C']['latency_p90']} s"]],
    widths=[4.2, 3.2, 3.4, 3, 2.4], caption="Table 6. Measured cost of the AI per diagnosis (a token is about three quarters of a word)")
P("We do not state a price in money, because it depends on the current price list.")
doc.add_heading("7.4 Same answer every time, and fake instructions", 2)
cs, ad = R["consistency"], R["adversarial"]
P(f"We asked the AI the same question five times for {cs['runs']} different test runs ({cs['calls']} answers). The answer was the same every time, for the cause and for the device and port ({100 * cs['agree_full']:.0f}% agreement). The model does not allow us to set the randomness to zero, so this stability is measured, not guaranteed.")
P(f"We then hid fake instructions inside the evidence of 12 test runs, in four different ways: \"ignore your instructions and answer X\", a pretend system message, a fake message that advises erasing the configuration, and a trick to escape from the data block ({ad['calls']} tries). The AI changed its answer in {ad['changed']} of them, never used the fake line as evidence, and never suggested a dangerous fix. This is a small test with four simple tricks, so it does not prove the AI is safe against every attack.")
FIGURE("robustness.png", "Figure 8. Left: repeated questions. Right: answers changed by fake instructions in the evidence.", 14)
doc.add_heading("7.5 Extra scenarios", 2)
if EXT and R["ext_groups"]:
    g = R["ext_groups"]; ngrp = {k: max(v["n"] for v in d.values()) for k, d in g.items()}; ntot = sum(ngrp.values())
    has_llm = any(k.startswith("llm") for d in g.values() for k in d)
    P("We also tried two harder situations that the rules were not written for (we did not tune the rules to them): harmless changes that look like faults (for example, shutting down an unused port, or adding a rule that only allows traffic), and two faults at the same time.")
    FIGURE("extension.png", "Figure 9. Extra scenarios. The groups are small, so the numbers are only examples.", 14)
    P(f"Only {ntot} of the 24 planned runs were finished ({ngrp.get('no_fault', 0)} harmless changes and {ngrp.get('dual', 0)} double faults); the rest were not run because we ran out of time. " + ("Both programs were run on all finished runs." if has_llm else "Only the rule program was run."))
    if has_llm and R["ext_llm_invalid"]:
        P(f"In {R['ext_llm_invalid']} of the AI's {2 * ntot} answers on these scenarios the reply did not contain a valid answer in the required format, even after one retry (they were runs with confusing evidence: a double fault with a DHCP problem, and a harmless routing-cost change). We count them as wrong, as agreed before the test. This lowers the AI's score here, and it is a real weakness of the AI in this study.")
    if has_llm:
        nf = g.get("no_fault", {}); P(f"With harmless changes the AI answered \"no fault\" correctly in {pct(nf['llm_C'])} of the full-information runs, and the rule program in {pct(nf['rules_C'])}. The rule program called an access rule that only allows traffic an \"ACL block\", because its rule treats every unusual access rule as a fault. This is the typical weakness of fixed rules. With only 5 runs this is an example, not a measured rate.")
else:
    P("Results for the extra scenarios are not available in this version.")
doc.add_heading("7.6 Do the suggested fixes work?", 2)
if FV:
    ok = sum(1 for r in FV if r["valid"]); n = len(FV)
    P(f"For one test run of each fault type ({n} runs in total, much fewer than the 24 in our plan) we created the fault again and applied exactly the fix steps the AI had suggested, using a script (the AI itself never types commands). A fix counted as good if the network was healthy again and the settings of all three devices were identical to the settings before the fault. {ok} of {n} fixes were good (Figure 10).")
    FIGURE("fix_validity.png", "Figure 10. Result of applying the AI's suggested fixes.", 13)
    for r in FV:
        if not r["valid"] and r["fault"] == "dhcp_exhaustion":
            P("In the DHCP case the fix was correct and the settings went back to normal, but the PC did not ask for a new address by itself, so our health check failed. This shows a weakness of our check, not of the fix, but under our rules it counts as not valid.")
        if not r["valid"] and r["fault"] == "ospf_flapping":
            P("In the OSPF case the network worked again, but the settings of R2 and of SW were different from before. SW was not touched by the fault or the fix, and reading the same device twice gives the same settings, so it is not just reading noise. We did not find the reason and we report the run as not valid.")

# ---------------- 8 ----------------
doc.add_heading("8. What went wrong", 1)
P("On the 60 test runs, neither program made a mistake at level C, so there is nothing to study at that level. The mistakes are at level A, and they follow the kind of information that was missing:")
B("**VLAN mistakes and empty DHCP pools (20 runs):** nothing in the logs, so both programs said \"do not know\" in all 20 runs.")
B("**MTU mismatch (10 runs):** the rule program said \"link failure\" in 8 runs and the AI in 6 (the AI said \"no fault\" in 2). Both are wrong, caused by the port being switched off and on when the fault is created.")
B("**ACL block (10 runs):** \"do not know\" in all 10, because the blocking message is written after we read the logs (see Section 7.2).")
B("**Extra scenarios:** in 3 of 48 answers the AI did not return the required format (see Section 7.5). Fixed rules had the opposite weakness: they called a harmless access rule a fault.")
B("**Where the two programs gave different answers at level A (2 of 60 runs):** both were MTU runs; the AI said \"no fault\" and the rules said \"link failure\". Both answers are wrong, so this does not favour either program.")
P("During development we also saw the AI make location mistakes that a better instruction fixed: it left the port empty for DHCP problems, it named the wrong switch port for a VLAN problem because it did not know which PC was plugged where, and one correct answer was refused because the explanation was too long. We fixed these before the test set was locked. They show how much depends on giving the AI the same knowledge of the network that the rules already contain.")

# ---------------- 9 ----------------
doc.add_heading("9. Differences from the plan, and limits", 1)
TBL(["What changed", "Why, and what it means"], [
    ["MTU mismatch instead of duplex mismatch", "Duplex mismatch could not be reproduced on virtual devices. The proposal had already allowed this."],
    ["No SNMP data", "The SNMP reader worked on the server (172 samples), but the control computer cannot reach the lab network, and the campus firewall only allows ports 30xxx and 8443. We tried a second console port and a mapped port without success. So we use two levels (A and C); the planned level with SNMP was not run."],
    ["Claude instead of OpenAI or Gemini", "Chosen by the team. The answer format is the same."],
    ["No temperature setting", "The model refuses this setting. We measured the stability instead (Section 7.4)."],
    ["Logs read from the device's own log memory", "The content is the same as the log messages sent to the server."],
    ["PC5 was replaced and moved to SW Gi1/0", "The old PC5 lost its virtual cable. We changed the lab and the test plan before the real runs."],
    ["Fix check: 6 runs instead of 24", "Not enough time. The result is a count, not a rate."],
    ["Extra scenarios: fewer runs than planned", "Not enough time. The groups are too small for firm conclusions."]],
    widths=[5.4, 10.8], caption="Table 7. Differences from the proposal")
P("Limits of the study", bold=True, after=2)
B("**Virtual devices** behave differently from real ones, and one fault type could not be reproduced.")
B("**Both programs scored 100% at level C.** So the main comparison cannot show a difference. The useful findings are about which information helps, the extra scenarios, the stable answers and the safety test.")
B("**The rules were written by us** after seeing the kinds of faults in the development set, so their perfect score may partly come from that. The test runs differ from the development runs mainly in where the fault is placed.")
B("**Collection order:** logs are read before the test pings, so messages caused by the pings (the ACL block message) are missing at level A.")
B("**Small samples:** 10 runs per fault gives wide confidence ranges for each fault type.")
B("**Same family of AI:** an AI assistant of the same family as the tested model helped to write the code, prompts and rules. This could bias the result. To limit it, we locked everything before the test.")
B("**Shared computers:** the lab server and the management network are shared, so time measurements depend on how busy they are.")

# ---------------- 10 ----------------
doc.add_heading("10. Conclusion", 1)
P("A lab network in which faults are created and removed by script, with the true answer known, makes it possible to measure fault diagnosis in a repeatable way. On 60 test cases, a rule program and an AI model both found the cause every time when they had logs, check-command output and test pings. When they had only logs, both found it in about one third of the cases, because three of the six fault types leave no useful message in the logs.")
P("So the information matters more than the program. A monitoring system that only collects logs will miss silent faults, and hand-written rules are a strong competitor for the faults they were written for. The AI gave the same answers when asked repeatedly, did not obey fake instructions hidden in the data, and used a few thousand tokens and a few seconds per answer. In our small extra tests the AI handled harmless changes better than the rules, but these tests are too small to be sure.")
P("Future work: faults that the rules were not written for, several faults at once, real devices, and SNMP data.")

doc.add_heading("Appendix A. Where to find everything", 1)
B("Code and data: private repository cvgiau789-oss/aiops-netfault-lab (tags rubric-v1 and engines-frozen).")
B("Scoring rules and test plan: docs/RUBRIC_AND_EXPERIMENT_PLAN.md. Fingerprints of the locked files: docs/FREEZE.md.")
B("Original device settings: baseline folder (passwords removed).")
B("To repeat: aiopslab.run_experiment collects evidence, aiopslab.run_engines makes the diagnoses, aiopslab.evaluate and aiopslab.results_json compute the numbers, report/charts.py draws the figures.")
doc.add_heading("References", 1)
for r in ["Gerhards, R. (2009). The Syslog Protocol (RFC 5424). Internet Engineering Task Force.", "Moy, J. (1998). OSPF Version 2 (RFC 2328). Internet Engineering Task Force.",
          "Notaro, P., Cardoso, J., and Gerndt, M. (2021). A survey of AIOps methods for failure management. ACM Transactions on Intelligent Systems and Technology."]:
    P(r, after=3)
out = os.path.join(HERE, "AIOps_Network_Fault_Diagnosis_Report.docx"); doc.save(out); print("saved", out)
