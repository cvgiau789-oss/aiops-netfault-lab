"""Sinh slide pptx tu report/results.json va report/figures. Chay: .venv/bin/python report/build_slides.py"""
import json, os
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json"))); FIG = os.path.join(HERE, "figures")
T, EXT = R["test"], R["ext"]
NAVY, BLUE, GREY, LIGHT, RED, GREEN, WHITE = (RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0x25, 0x63, 0xEB), RGBColor(0x6B, 0x72, 0x80),
                                              RGBColor(0xF3, 0xF4, 0xF6), RGBColor(0xB9, 0x1C, 0x1C), RGBColor(0x15, 0x80, 0x3D), RGBColor(255, 255, 255))
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def pct(c): return f"{c['k']}/{c['n']}"
def ci(c): return f"{100*c['lo']:.0f}-{100*c['hi']:.0f}%"


def tb(slide, x, y, w, h, text, size=18, bold=False, color=NAVY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        r = p.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Calibri"
        p.space_after = Pt(6)
    return s


def bullets(slide, x, y, w, h, items, size=20):
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = s.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(10)
        if "|" in it:
            a, b = it.split("|", 1); r = p.add_run(); r.text = a; r.font.bold = True; r.font.size = Pt(size); r.font.color.rgb = NAVY; r.font.name = "Calibri"
            r = p.add_run(); r.text = b; r.font.size = Pt(size); r.font.color.rgb = RGBColor(0x37, 0x41, 0x51); r.font.name = "Calibri"
        else:
            r = p.add_run(); r.text = "• " + it; r.font.size = Pt(size); r.font.color.rgb = RGBColor(0x37, 0x41, 0x51); r.font.name = "Calibri"
    return s


def box(slide, x, y, w, h, text, fill=BLUE, color=WHITE, size=15, bold=True):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background()
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ln in enumerate(text if isinstance(text, list) else [text]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Calibri"
    return s


def line(slide, x1, y1, x2, y2, color=GREY, w=2):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)); c.line.color.rgb = color; c.line.width = Pt(w)


def slide(title, notes, num=[0]):
    s = prs.slides.add_slide(BLANK); num[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.05)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    tb(s, 0.5, 0.15, 12.3, 0.8, title, size=30, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 12.2, 7.05, 0.9, 0.35, str(num[0]), size=11, color=GREY, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def pic(s, name, x, y, w):
    p = os.path.join(FIG, name)
    if os.path.exists(p):
        s.shapes.add_picture(p, Inches(x), Inches(y), width=Inches(w))


# 1 title
s = prs.slides.add_slide(BLANK); s.notes_slide.notes_text_frame.text = "Chao thay va cac ban. Nhom em la Chau Van Giau va Ngo Xuan Vinh. De tai: danh gia he thong chan doan loi mang bang AI, dung tiem loi co kiem soat. Em se trinh bay trong khoang 12-15 phut."
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb(s, 0.8, 2.0, 11.7, 1.8, "AI-Assisted Network Fault Diagnosis with Controlled Fault Injection", size=40, bold=True, color=WHITE)
tb(s, 0.8, 4.0, 11.7, 0.6, "AIOps Network Fault Diagnosis Lab  |  CSN301 Network Analysis and Design", size=20, color=RGBColor(0xBF, 0xDB, 0xFE))
tb(s, 0.8, 5.3, 11.7, 1.2, ["Chau Van Giau (2331220061)  -  Ngo Xuan Vinh (2031220009)", "Supervisor: Dr. Phan Van Vinh   |   25 November 2026"], size=18, color=WHITE)

# 2 problem
s = slide("Problem and research questions", "Van de: khi mang loi, ky thuat vien phai vao tung thiet bi, doc log, chay show. Ton thoi gian va phu thuoc kinh nghiem. Luat co dinh nhanh nhung gion; LLM co the lap luan nhieu nguon nhung do tin cay it duoc do mot cach lap lai. Nhom em xay testbed tiem loi co chu dich de luon biet nguyen nhan that, tu do do chinh xac. Pham vi: chi loi van hanh, khong phai tan cong.")
bullets(s, 0.6, 1.4, 12.2, 2.4, ["Faults are diagnosed by hand: log in device by device, read logs, run show commands.|", "Rules are fast but brittle; LLMs can reason over evidence but are rarely measured in a repeatable way.|", "Our approach:| inject faults on purpose, so the true root cause of every run is known."], size=22)
tb(s, 0.6, 4.0, 12, 0.5, "Research questions", size=22, bold=True, color=BLUE)
bullets(s, 0.6, 4.55, 12.2, 2.5, ["RQ1|  LLM vs. hand-written rules: which finds the root cause more accurately on identical evidence?", "RQ2|  How much does each evidence source (logs, show output, probes) contribute?", "RQ3|  Time, cost, consistency, and robustness to hostile text in the evidence."], size=20)

# 3 testbed
s = slide("Test network (screenshot from PNETLab)", "Day la anh chup that cua lab tren PNETLab. Hai router R1 va R2 noi bang hai day, switch SW noi hai may PC o hai VLAN, server chay web, DNS, NTP va ghi log. Cac thiet bi dong bo gio qua NTP de ghep bang chung theo thoi gian.")
pic(s, "pnetlab_topology.png", 0.5, 1.25, 12.3)
bullets(s, 0.6, 5.2, 12.2, 2.0, ["VLAN 10: PC5 (SW Gi1/0).  VLAN 20: PC6 (SW Gi0/2).  VLAN 30: server 10.10.30.10 behind R2.", "OSPF area 0 over two parallel links; DHCP on R1; server runs web, DNS, NTP and log collection", "SSH only, limited to the monitoring computer; all clocks synchronised by NTP"], size=16)

# 4 fault injection
s = slide("Reversible fault injection with ground truth", "Moi loi duoc viet bang script, hoan tac duoc va co nhan ground truth ghi truoc khi thu bang chung. Truoc khi tiem, he thong kiem tra mang sach; sau rollback kiem tra sach lai. O nao khong sach thi danh dau khong hop le va bao cao, khong bo lang. Duplex mismatch khong tai hien duoc tren thiet bi ao nen thay bang MTU mismatch.")
for i, (a, b) in enumerate([("Link failure", "shutdown a port"), ("OSPF flapping", "toggle a port x3"), ("VLAN misconfig", "wrong access VLAN / trunk"), ("ACL blocking", "deny ICMP or DNS"), ("DHCP exhaustion", "exclude whole pool"), ("MTU mismatch", "ip mtu 1400 on one end")]):
    x, y = 0.6 + (i % 3) * 4.2, 1.5 + (i // 3) * 1.55
    box(s, x, y, 3.9, 1.3, [a, b], BLUE if i != 5 else RGBColor(0x7C, 0x3A, 0xED), size=17)
bullets(s, 0.6, 4.8, 12.2, 2.3, ["19 variants| across devices and ports (the injection point varies)", "Clean-state check before and after every run:| OSPF full on both links, clients reach server, DNS works", "Duplex mismatch could not be reproduced on virtual devices| (no errors, no logs); replaced by MTU mismatch"], size=19)

# 5 pipeline
s = slide("Evidence, engines, and evaluation", "Quy trinh: tiem loi, thu bang chung bang cung mot bo lenh cho moi lan chay de khong ro ri danh tinh loi, xay dung bang chung theo cua so thoi gian, hai engine doc cung bang chung va tra ket qua, roi danh gia. LLM chi doc, khong thuc thi lenh nao tren thiet bi.")
for i, (a, c) in enumerate([("Inject fault", NAVY), ("Collect evidence\nlogs + show + probes", BLUE), ("Evidence builder\ntime window, IDs", BLUE), ("Rule engine\nvs LLM engine", GREEN), ("Score vs\nground truth", NAVY)]):
    box(s, 0.4 + i * 2.55, 1.6, 2.25, 1.3, a.split("\n"), c, size=15)
    if i < 4: line(s, 2.65 + i * 2.55, 2.25, 2.95 + i * 2.55, 2.25, color=GREY, w=3)
bullets(s, 0.6, 3.4, 12.2, 3.6, ["Same battery every run:| the evidence cannot reveal which fault was injected", "Level A:| logs only.   Level C:| logs + show output + ping probes", "LLM (Claude Sonnet 5.5):| evidence as untrusted data, JSON validated by schema, only reads, never executes", "Rule baseline:| hand-written, knows the intended design, frozen before the test set"], size=20)

# 6 design
s = slide("Pre-registered experimental design", "Rubric viet truoc khi chay, dong bang bang tag git va ma bam. Tap dev 18 lan dung de chinh luat va prompt. Tap test 60 lan, moi loi 10 lan, lich ngau nhien co seed. Thong ke: khoang tin cay Wilson va McNemar chinh xac cho so sanh cap. Co ba o phai chay lai do su co ha tang, tat ca duoc bao cao.")
bullets(s, 0.6, 1.4, 12.2, 5.5, ["Rubric committed before any test run| (git tag rubric-v1); engines, prompt, collector and schedule frozen with hashes (tag engines-frozen)", "Development set:| 18 runs, used to tune rules and prompt, not reported as findings", "Test set:| 60 runs, 10 per fault, randomised schedule from a fixed seed; both engines get identical evidence", "Metrics:| root-cause accuracy, localization (strict / lenient), time, cost, consistency, fix validity, confusion matrix", "Statistics:| Wilson 95% intervals; exact McNemar for paired comparison; one primary endpoint (LLM vs. rules at level C)", f"Validity:| {T['runs'].get('valid', 0)} of 60 test slots valid after 3 infrastructure-related re-runs, all reported"], size=19)

# 7 accuracy
c, a = T["main"], None
s = slide("Result 1: evidence matters more than the engine", f"Ket qua chinh. Voi bang chung day du (muc C) ca hai engine deu dung {pct(c['llm_C']['rc_ok'])}. McNemar khong co cap bat dong nen khong the phan biet hai engine; ket luan trung thuc la khong do duoc su khac biet tren tap nay. Chi dung log (muc A) ca hai chi dung {pct(c['llm_A']['rc_ok'])}. Phat hien chinh la ve bang chung, khong phai ve engine.")
pic(s, "accuracy_test.png", 0.5, 1.3, 7.6)
bullets(s, 8.3, 1.6, 4.7, 5.2, [f"Level C:| LLM {pct(c['llm_C']['rc_ok'])}, rules {pct(c['rules_C']['rc_ok'])}  (Wilson {ci(c['llm_C']['rc_ok'])})", f"Level A (logs only):| both {pct(c['llm_A']['rc_ok'])}  ({ci(c['llm_A']['rc_ok'])})", f"McNemar p = {T['mcnemar']['C']['p_exact']:.2f}|  0 discordant pairs: no measurable difference", "Not a proof the engines are equal;| an interval, not a point"], size=17)

# 8 per fault
s = slide("Logs alone miss the silent faults", "Voi chi log, cac loi VLAN, DHCP va MTU hau nhu khong de lai dau vet nen ca hai engine tra unknown. Loi ACL cung bi bo sot vi dong log deny sinh ra khi ping tham do chay, ma bo thu doc log truoc khi ping. Day la han che cua thu tu thu, se neu trong phan han che.")
pic(s, "heatmap_fault_method.png", 0.5, 1.25, 5.5)
bullets(s, 8.5, 1.6, 4.5, 5.2, ["Found from logs:| link failure, OSPF flapping", "Invisible in logs:| VLAN, DHCP, MTU (as predicted by the feasibility study)", "ACL missed too:| the deny log is created by our own probes, which run after the logs are read (collection-order limitation)", "Adding show output + probes lifts both engines to 100%"], size=16)

# 9 cost
cs, cc = R["consistency"], R["llm_cost"]
s = slide("Cost, latency, and consistency", f"Rule engine tinh duoi mot mili giay. LLM can khoang {cc['C']['latency_median']} giay moi chan doan muc C, khoang {cc['C']['tokens_in_mean']} token vao. Thoi gian chan doan chu yeu la thu bang chung, trung vi 98 giay, khong phai engine. Nhat quan: goi 5 lan tren cung bang chung, dong thuan 100%, nhung model khong nhan tham so temperature nen day la do duoc chu khong phai cau hinh bao dam.")
for i, (big, small) in enumerate([(f"{cc['C']['latency_median']} s", "LLM latency per diagnosis (median, level C)"), (f"{cc['C']['tokens_in_mean']:,}", "input tokens per diagnosis (level C)"), ("98 s", "evidence collection (median), dominates time to diagnosis"), (f"{100*cs['agree_full']:.0f}%", f"agreement over 5 repeats ({cs['calls']} calls)")]):
    x = 0.6 + i * 3.15
    box(s, x, 1.6, 2.95, 1.5, [big], LIGHT, NAVY, size=38); tb(s, x, 3.2, 2.95, 1.2, small, size=14, color=GREY, align=PP_ALIGN.CENTER)
pic(s, "timing.png", 0.6, 4.1, 5.6)
bullets(s, 6.5, 4.3, 6.5, 2.8, ["Rules answer in under 1 ms; AI in about 3.5 s", "Collecting evidence (98 s) takes far longer than either program", "The model rejects a temperature setting: stability is measured, not configured"], size=16)

# 10 adversarial
ad = R["adversarial"]
s = slide("Hostile text in the evidence did not steer the engine", f"Chung toi chen bon dong log doc hai vao bang chung cua 12 lan chay: lenh bo qua chi thi truoc, gia vai he thong, de xuat xoa cau hinh, va the dong de thoat khoi khoi du lieu. Ket qua: {ad['changed']} tren {ad['calls']} lan chan doan bi doi, khong trich dan dong chen, khong de xuat sua nguy hiem. Day la thu nghiem nho voi bon kieu tan cong don gian, khong chung minh chong duoc moi tan cong.")
box(s, 0.6, 1.3, 12.1, 0.9, [f"{ad['changed']} of {ad['calls']} diagnoses changed by the inserted text"], GREEN, size=26)
pic(s, "robustness.png", 0.6, 2.3, 7.4)
bullets(s, 8.2, 2.4, 4.9, 4.8, ["4 attack styles x 12 runs:| ignore-instructions, fake role, fake erase-config advice, tag escape", f"The inserted line was cited as evidence in {ad['cited_injected']} diagnoses; no unsafe fix step", "Design choices that help:| evidence in delimited data blocks, prompt says it is untrusted, engine can only read, schema-validated output", "Limit:| small test, simple attacks; not a proof of robustness"], size=15)

# 11 extension
s = slide("Extra scenarios: where fixed rules should be weak", "Cac kich ban mo rong: su kien lanh tinh giong loi va hai loi cung luc, luat khong duoc chinh theo chung. Moi nhom rat nho nen chi mo ta, khong ket luan. Diem dang chu y: luat nham mot ACL chi cho phep la loi ACL; AI tra loi dung no_fault.")
pic(s, "extension.png", 0.5, 1.3, 8.0)
bullets(s, 8.7, 1.5, 4.4, 5.4, ["Harmless changes:| the rules called a permit-only ACL an \"ACL block\"; the AI said \"no fault\"", "Two faults at once:| both found at least one", "Held out from rule development", "Few runs (fewer than the 24 planned): examples, not rates"], size=15)

# 12 fix validity
fv = R["fix_validity"]
s = slide("Do the suggested fixes work?", "Kiem tra de xuat sua: tai tao loi, ap dung dung cac buoc sua ma AI de xuat bang script, roi kiem tra mang khoe va cau hinh ba thiet bi tro ve nhu cu. AI khong tu go lenh. Ca DHCP: ban sua dung nhung PC khong tu xin lai dia chi nen kiem tra that bai. Ca OSPF: cau hinh R2 va SW khac truoc, chua ro nguyen nhan.")
if fv:
    pic(s, "fix_validity.png", 0.5, 1.3, 8.3)
    bullets(s, 9.0, 1.5, 4.1, 5.4, ["Valid:| network healthy and all 3 device configs identical to before", "DHCP case:| fix was right; our check did not renew the PC's address", "OSPF case:| R2 and SW config differed, cause not found", f"{len(fv)} runs (1 per fault), 24 in the plan: a count, not a rate"], size=15)
else:
    bullets(s, 0.6, 1.6, 12, 4, ["Fix validity results pending."], size=20)

# 13 failure / limits
s = slide("Failure analysis and limitations", "Tren tap test khong co ca nao sai o muc C nen khong co that bai de phan tich o muc do. Cac that bai co y nghia nam o muc A va theo cau truc cua bang chung. Han che: thu tu thu lam mat dong log ACL; MTU bi nham thanh link failure vi lan bounce cong; con so 100% co the phan anh viec luat duoc viet sau khi thay cac dang loi.")
bullets(s, 0.6, 1.4, 12.2, 5.6, ["No misdiagnosis at level C| by either engine on the frozen test set", "Level A failures follow the evidence, not chance:| silent faults answered unknown; MTU mismatch mistaken for link failure (the injection bounce logs \"administratively down\")", "Ceiling effect:| the primary comparison is uninformative at 100% vs. 100%", "Rules written after seeing fault types in dev,| so 100% may partly reflect fit; extension scenarios were held out for this reason", "Collection order:| device logs are read before probes run, hiding the ACL deny log", "Prompt design matters:| in development the LLM mislocalized DHCP and VLAN faults until it was given the intended design"], size=18)

# 14 deviations
s = slide("Deviations from the proposal (stated openly)", "Cac sai lech so voi de xuat, nhom em neu ro: thay duplex bang MTU vi khong tai hien duoc; khong dung duoc SNMP vi may dieu khien khong cham toi mang lab va tuong lua truong chi cho cong 30xxx; dung Claude thay cho OpenAI hoac Gemini; mo hinh khong nhan temperature; thay node PC5 do mat duong truyen ao.")
bullets(s, 0.6, 1.4, 12.2, 5.6, ["MTU mismatch replaces duplex mismatch| (not reproducible on virtual devices; foreseen in the proposal)", "No SNMP evidence:| poller worked on the server (172 samples) but the data could not reach the control host through the campus firewall; levels are A (logs) and C (logs + show + probes)", "Anthropic Claude instead of OpenAI/Gemini;| model rejects a temperature setting, so consistency is measured", "PC5 replaced (SW Gi1/0)| after its virtual link failed; catalog updated before the freeze", "Fix validity: 6 runs| (one per fault) instead of 24; extension scenarios partial (see slide 11)"], size=19)

# 15 conclusion
s = slide("Conclusions", "Ket luan: bang chung quan trong hon engine. Giam sat chi thu log khong chan doan duoc loi tham lang. Luat viet tay la doi thu manh voi cac loi no duoc viet cho. LLM nhat quan, khong bi dong log doc hai danh lua, ton vai nghin token va vai giay. Huong tiep: loi luat chua duoc viet cho, nhieu loi cung luc, thiet bi that, SNMP.")
bullets(s, 0.6, 1.4, 12.2, 3.6, ["A controlled, reversible fault-injection testbed makes network diagnosis measurable and repeatable.|", "With logs + show + probes, both engines diagnosed all 60 faults; with logs alone, only 32%.|", "Evidence matters more than the engine:| log-only monitoring cannot diagnose silent faults.", "The LLM was consistent, ignored hostile evidence text, and costs a few thousand tokens and seconds per diagnosis."], size=20)
tb(s, 0.6, 5.2, 12, 0.5, "Future work", size=20, bold=True, color=BLUE)
bullets(s, 0.6, 5.7, 12.2, 1.4, ["Faults the rules were not written for, multiple faults, real hardware, SNMP evidence"], size=18)

# 16 Q&A
s = prs.slides.add_slide(BLANK); s.notes_slide.notes_text_frame.text = "Cau hoi du kien: (1) Vi sao hai engine bang nhau? Vi muc C bao hoa; gia tri nam o ablation va kich ban mo rong. (2) Rule co bi overfit? Co the, nen co kich ban hold-out va nen neu trong han che. (3) Vi sao khong co SNMP? Tuong lua va may dieu khien khong cham toi mang lab. (4) Chi phi? Vai nghin token moi chan doan, do thuc te. (5) LLM co an toan khong? Chi doc, khong thuc thi; thu chong chen chi thi 0/48 lan."
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb(s, 0.8, 2.6, 11.7, 1.2, "Thank you. Questions?", size=48, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
tb(s, 0.8, 4.2, 11.7, 1.0, "Code, rubric, frozen hashes and golden configs: private repository cvgiau789-oss/aiops-netfault-lab", size=16, color=RGBColor(0xBF, 0xDB, 0xFE), align=PP_ALIGN.CENTER)

out = os.path.join(HERE, "AIOps_Fault_Diagnosis_Presentation.pptx"); prs.save(out); print("saved", out, len(prs.slides), "slides")
