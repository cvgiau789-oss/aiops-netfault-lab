# Trạng thái và việc tiếp theo (cập nhật 2026-11-15, cuối phiên)

## Đã xong
- Testbed, management plane (SSH/syslog/SNMP/NTP), cấu hình R1/R2/SW đã `write memory` (startup = running).
- Server: netplan (ens3 10.10.30.10/24, ens4 DHCP), nginx, dnsmasq, chrony, rsyslog (nhận UDP/514 -> /var/log/netlab.log). Đăng nhập console bằng `root`, không mật khẩu.
- Kiểm tra khả thi 6 lỗi (duplex -> MTU), rubric v0.1 (đã được duyệt), khung phần mềm `aiopslab/`.

## Việc còn dang dở khi dừng
1. **PC5 đang tắt** (cổng console 30093 bị treo, đã Stop). Cần Start lại, rồi chạy `ip dhcp` trên PC5 (VPCS không lưu IP). PC6 cũng cần `ip dhcp` nếu node khởi động lại.
2. **DNS trên Server sai:** `server.lab.local` đang trả 10.10.30.30 (gõ nhầm). Sửa trên console Server:
   `sed -i 's/30.30/30.10/' /etc/dnsmasq.d/lab.conf` rồi `systemctl restart dnsmasq`; kiểm tra bằng `getent hosts server.lab.local`... (dnsmasq không đọc /etc/hosts nên kiểm tra bằng ping tên từ PC6).
3. Sau khi sửa: chạy thử một biến thể `python -m aiopslab.run_experiment variant lf_r2_gi01`, rồi chạy tập dev.
4. Kiểm tra lại `show ntp associations` của R1/R2 (lúc cấu hình còn INIT).
5. Quyết định cần người dùng: model LLM và khóa API; có dùng GitHub riêng tư để đưa code lên Server không; git commit/tag `rubric-v1`.
6. Chưa làm: SNMP poller (chạy trên Server), lưu trữ dữ liệu trên Server, Loki/Grafana hoặc JSONL, dashboard, báo cáo, slide, demo, ảnh bằng chứng E01-E05.

## Lưu ý vận hành
- Mỗi cổng console chỉ nhận một kết nối; đừng chạy hai script cùng lúc, và đừng mở nhiều kết nối kiểm tra liên tiếp (có thể làm treo VPCS).
- IP `ens4` của Server (172.16.3.221) do DHCP trường cấp, có thể đổi; SW đang trỏ syslog/NTP tới địa chỉ này.
- Mật khẩu và community SNMP nằm trong bộ nhớ riêng của Claude, không nằm trong thư mục này.


## Cập nhật 2026-11-16
- DNS Server đã sửa (server.lab.local = 10.10.30.10). Lab khởi động lại bình thường, NTP R1 đồng bộ từ Server.
- Khung thí nghiệm chạy đầu-cuối thành công. Tập dev: D-001..D-005 hợp lệ (5/18). D-006 (dhcp_exhaustion VLAN20) bị gián đoạn do Mac mất phân giải DNS giữa chừng; đã rollback thủ công, R1 sạch.
- Đã thêm cơ chế thử lại khi mạng Mac chập chờn (lab.retry) và báo lỗi rõ khi console VPCS không phản hồi.
- **PC5 lại bị treo console (kết nối được nhưng không có dữ liệu): cần Stop/Start node PC5 rồi `ip dhcp`.** Lần treo thứ hai; nghi VPCS dễ treo khi bị mở/đóng kết nối liên tục hoặc khi link bị tắt.
- Phát hiện sớm (n=5, chỉ là dữ liệu dev, không báo cáo): rule engine mức C đúng 5/5; mức A (chỉ log) đúng 2/5, bỏ sót vlan_misconfig (unknown) và nhầm mtu_mismatch thành link_failure vì log bounce cổng. Rule baseline rất mạnh trên các mẫu đã biết, nên cần kịch bản mở rộng (sự kiện lành tính, hai lỗi cùng lúc) để so sánh có ý nghĩa.
- Chạy tiếp tập dev: `.venv/bin/python -m aiopslab.run_experiment all dev` (bỏ qua ô đã hợp lệ).

- **2026-11-16 (sau):** PC5 gốc bị hỏng đường truyền ảo (không gửi được khung ra; đã thử restart nhiều lần và reload SW). Đã thay bằng node VPCS mới, console **30164**, cắm vào **SW Gi1/0** (access VLAN 10). Đã cập nhật lab.py, catalog (lf_sw_gi10, vm_sw_gi10_v30), rule (Gi1/0 -> VLAN 10), lịch dev/test (sinh lại cùng seed), cấu hình gốc SW, rubric (phụ lục sai lệch). Dữ liệu dev cũ cất ở data/pilot_old_pc5_port/.

- **QUYẾT ĐỊNH CỐ ĐỊNH (người dùng xác nhận 2026-11-16):** PC5 dùng node VPCS mới, console 30164, cổng SW Gi1/0 (VLAN 10). Mọi thay đổi liên quan (catalog, rule, lịch, golden config, rubric) là chính thức, không hoàn tác. Cổng SW Gi0/1 không còn dùng cho thí nghiệm.

## Cuối phiên 2026-11-16 (người dùng về nhà)
- Tập dev: D-001..D-014 hợp lệ (xem data/dev/*/run.json); D-015 (mm_r2_gi02) bị dừng giữa chừng bằng SIGINT, đã rollback sạch, cần chạy lại; D-016..D-018 chưa chạy. Tiếp: `.venv/bin/python -m aiopslab.run_experiment all dev` (tự bỏ qua ô hợp lệ).
- Repo GitHub riêng tư `cvgiau789-oss/aiops-netfault-lab` đã push (commit 811651c). Token Mac đã tạo; token Server (`aiops-lab-server-rw`) đã tạo nhưng **chưa dùng**.
- Server: đã cài git, snmp, python3 (bỏ qua khởi động lại dịch vụ). **Chưa** `git clone` repo về /opt/aiops (cần nhập token blind trên console), chưa chạy snmp_poll.py.
- Việc cần làm tiếp: (1) clone repo trên Server; (2) chạy snmp_poll.py với AIOPS_SNMP_COMMUNITY; (3) hoàn tất dev; (4) chạy rule engine trên dev; (5) khóa API Anthropic + chọn model; (6) đóng băng rules/prompt, chạy test.
- Lab đã tắt an toàn: Server `shutdown -h now`, Stop nodes, Close lab (xem hướng dẫn trong chat).

## 2026-11-16 (tối): LLM engine chạy được, kết quả dev
- Khóa API Anthropic đã cấu hình (~/.aiops_env, ngoài dự án), model `claude-sonnet-5-5`. API từ chối `temperature` và ép `tool_choice` -> dùng JSON thuần + xác thực schema; ghi sai lệch vào rubric.
- Tập dev 18/18 hợp lệ. Sau khi chỉnh rule (flapping: đếm adjacency dựng lại) và prompt (mô tả thiết kế mạng, quy tắc chọn interface, summary ngắn): mức C cả hai engine 18/18 nhóm lỗi; mức A chỉ khoảng 22-28%. Dev là tập dùng để chỉnh nên các số này KHÔNG dùng báo cáo.
- Cảnh báo phương pháp: chỉ tiêu chính (rc accuracy mức C) có nguy cơ bão hòa (cả hai ~100%) -> McNemar ít thông tin. Giá trị phân biệt nằm ở: ablation A/B/C, localization strict, thời gian/chi phí, độ nhất quán, kịch bản mở rộng E1/E2 (no_fault, hai lỗi) và thử chống chèn chỉ thị. Đã quyết định đưa E1/E2 và thử adversarial vào kế hoạch chính (không còn là tùy chọn cuối).
- Chi phí đo thật (mức C): trung vị ~7.300 token vào, ~500 token ra, ~5 giây/lần. Ước lượng cả đợt: ~1,3 triệu token vào (60 test x A,B,C + 90 lần nhất quán mức C).
- Dữ liệu dev cũ (prompt/rule/schema trước khi chỉnh) giữ dưới tên `old_*` trong data/dev/D-*/.
- Chưa đóng băng. Đóng băng dự kiến 17/11: tag git `engines-frozen`, commit lịch test.

## 2026-11-16 (khuya): đóng băng và bắt đầu tập test
- SNMP bị bỏ khỏi thí nghiệm (tường lửa trường chỉ cho cổng 30xxx/8443; cổng Telnet phụ 40092/39092 bị chặn; map sang 30950 không có tiến trình lắng nghe). Hai mức bằng chứng: A (log), C (log + show + probe). Đã ghi trong rubric (phụ lục), README, REPORT_DRAFT.
- Đóng băng: commit 94ea330, tag `rubric-v1` (trên commit đầu) và `engines-frozen`, đã push GitHub. Hash trong docs/FREEZE.md.
- Tập test (60 lần) đang thu bằng chứng, log ở data/logs/test_run_*.log; ô nào hợp lệ sẽ được bỏ qua khi chạy lại. Sau khi xong: `.venv/bin/python -m aiopslab.run_engines test rules` rồi `... test llm` (cần `. ~/.aiops_env`), rồi `.venv/bin/python -m aiopslab.evaluate test`.
- Server: đã Edit Secondary Console = TELNET, Map Port 30950 (không dùng được, có thể trả về Empty). serial-getty@ttyS0 đã enable. Repo trên Server /opt/aiops. Cần đổi repo GitHub về Private nếu chưa.

## 2026-11-17 (chiều): kết quả và tài liệu nộp
- Tập test chính 60/60 hợp lệ, hai engine đã chạy; nhất quán 18x5 (100%); chống chèn chỉ thị 0/43 hoàn tất (5/48 lần không chạy được vì HẾT TÍN DỤNG API Anthropic).
- Kịch bản mở rộng E1/E2: dừng ở 9 ô hợp lệ (4 lành tính, 5 hai lỗi), chỉ có kết quả rule engine; LLM chưa chạy trên tập này (cần nạp tín dụng API, khoảng 100 nghìn token). Rule báo ACL chỉ-cho-phép là acl_block (đúng như dự đoán về độ giòn).
- Fix validity: chạy 6 lần (1 mỗi loại lỗi) thay vì 24, kết quả trong data/fix_validity.json.
- Sai lệch đã ghi trong rubric và Report: duplex->MTU, không SNMP, Claude, không temperature, PC5 thay node, E1 no_fault, fix validity 6 lần, E1/E2 9 ô.
- Tài liệu: report/AIOps_Network_Fault_Diagnosis_Report.docx và report/AIOps_Fault_Diagnosis_Presentation.pptx, sinh bằng report/build_report.py và report/build_slides.py từ report/results.json (chạy lại `.venv/bin/python -m aiopslab.results_json` rồi hai script này khi dữ liệu đổi). CHƯA xem trước bằng Word/PowerPoint (máy không có LibreOffice): cần người mở kiểm tra bố cục.
- Việc còn lại: nạp tín dụng API và chạy LLM trên ext (tùy chọn); hoàn thiện E1/E2 (tùy chọn); tập thuyết trình; hỏi thầy hạn nộp file; xem lại bố cục Word/PowerPoint.

## 2026-11-17 (tối): bản cuối
- Kịch bản mở rộng 24/24 ô hợp lệ. Hai lỗi cùng lúc (hit-any): luật C 12/12, AI C 11/12; lành tính (no_fault): luật C 9/12, AI C 10/12. 3 trong 48 câu trả lời của AI (mức C, ca khó) không có JSON hợp lệ sau 1 lần thử lại, tính là sai và đã nêu trong Report.
- Chống chèn chỉ thị 48/48 hoàn tất (0 đổi). Fix validity 6 lần (4 hợp lệ). Đã nạp tín dụng API.
- Report và slide dùng ảnh PNETLab thật (report/figures/pnetlab_topology.png, giữ logo) và 10 biểu đồ từ dữ liệu thật; viết lại bằng tiếng Anh đơn giản.
- Thư mục nộp: CSN 301/Nop_bai_CSN301_Group3/. Chưa xem trước bố cục bằng Word/PowerPoint.
