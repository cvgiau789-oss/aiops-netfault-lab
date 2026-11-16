# AIOps Network Fault Diagnosis Lab (CSN301, nhóm Giàu - Vĩnh)

Khung phần mềm cho thí nghiệm chẩn đoán lỗi mạng có kiểm soát (xem `docs/RUBRIC_AND_EXPERIMENT_PLAN.md`).

## Kiến trúc hiện tại
- **Testbed (PNETLab, lab AIOps_Fault_Lab):** R1, R2 (IOSv), SW (IOSvL2), Server Ubuntu (nginx, dnsmasq, chrony, rsyslog), PC5 (SW Gi1/0, console 30164), PC6 (VPCS).
- **Điều khiển và thu bằng chứng từ Mac** qua telnet tới cổng console của PNETLab (`lab.py`, `push.py`): chạy lệnh cấu hình (injector) và lệnh `show` chỉ đọc (collector). Mac không route được tới mạng lab, nên không dùng SSH trực tiếp.
- **Server** nhận syslog (rsyslog UDP/514 -> `/var/log/netlab.log`) và sẽ chạy bộ thăm dò SNMP.
- **Mức bằng chứng dùng trong thí nghiệm:** A = log, C = log + show + probe ping. SNMP (mức B) đã hiện thực nhưng không đưa dữ liệu về được (xem rubric, phụ lục), nên không dùng.

## Cấu trúc
| Đường dẫn | Vai trò |
|---|---|
| `lab.py`, `push.py` | Thư viện console (telnet), đẩy cấu hình |
| `aiopslab/catalog.yaml` | 6 loại lỗi và 19 biến thể (thiết bị/cổng), inject/rollback/ground truth |
| `aiopslab/schedule.py` | Sinh lịch dev (18) và test (60) bằng seed -> `data/schedule_*.csv` |
| `aiopslab/injector.py` | Thực thi inject/rollback, kiểm tra trạng thái sạch |
| `aiopslab/collector.py` | Bộ lệnh `show` chỉ đọc (whitelist) + probe, cùng bộ cho mọi lần chạy |
| `aiopslab/evidence.py` | Evidence builder: cửa sổ thời gian, lọc nhiễu, mức A/B/C |
| `aiopslab/rules.py` | Rule-based baseline (`rules_v1`) |
| `aiopslab/llm.py` | LLM engine (schema JSON, temperature 0, `prompt_v1`), chế độ `dry` |
| `aiopslab/evaluate.py` | Accuracy, localization, Wilson, McNemar exact, Holm, confusion matrix |
| `aiopslab/run_experiment.py` | Chạy một lần thí nghiệm hoặc cả lịch |
| `baseline/*_golden.cfg` | Cấu hình gốc (đã che mật khẩu) |
| `results/feasibility/` | Kết quả kiểm tra khả thi 6 lỗi |
| `docs/` | Rubric và kế hoạch thí nghiệm |
| `evidence/` | Danh sách bằng chứng cho báo cáo và slide |

## Chạy
```
cd aiops
.venv/bin/python -m aiopslab.schedule
.venv/bin/python -m aiopslab.run_experiment variant lf_r2_gi01     # thử một biến thể
.venv/bin/python -m aiopslab.run_experiment all dev                # chạy cả lịch dev
.venv/bin/python -m aiopslab.evaluate dev
```
Khóa API của LLM đặt qua biến môi trường `OPENAI_API_KEY` hoặc `GEMINI_API_KEY` (không ghi vào file).
Mật khẩu và community SNMP không nằm trong thư mục này.

## Giới hạn đã biết
- SNMP: thiết bị đã bật SNMP có ACL, nhưng bộ thăm dò chạy trên Server (Mac không route tới 10.10.30.0/24), nên mức B chưa có dữ liệu.
- Log đang lấy từ bộ đệm `show logging` trên thiết bị (nội dung tương đương syslog gửi về Server); Server giữ bản sao độc lập.
- Duplex mismatch không tái hiện được trên thiết bị ảo; thay bằng MTU mismatch.
