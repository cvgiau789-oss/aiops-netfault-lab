# Kế hoạch ngược từ ngày báo cáo (T4, 25/11/2026)

Giảng viên yêu cầu nộp: **Report (Word) + slide thuyết trình + code/file config**, báo cáo ngày 25/11/2026.
Giả định chờ xác nhận: hạn nộp file có thể sớm hơn ngày báo cáo; kế hoạch dưới đây chốt nội dung trước 23/11 để còn đệm.

| Ngày | Việc chính | Điều kiện/đầu ra |
|---|---|---|
| 16/11 (T2) | Xong tập dev (18 lần); rule engine chạy trên dev; clone repo lên Server; chạy SNMP poller; có khóa API Anthropic và chọn model | Dữ liệu dev đủ, Server có SNMP |
| 17/11 (T3) | Chạy LLM trên dev (mức A, C, và B khi có SNMP); sửa prompt/rule; thử chống chèn chỉ thị; **đóng băng** rules, prompt, evidence builder, tag git `engines-frozen`; commit lịch test | Tập test bắt đầu được |
| 18-19/11 | Chạy tập test chính 60 lần (khoảng 5-6 giờ nền) + chẩn đoán rule và LLM ba mức; đo nhất quán (18 lần x 5) | Dữ liệu test hoàn chỉnh |
| 20/11 | Kiểm tra fix validity (tập con 24 lần); chạy kịch bản mở rộng nếu còn thời gian (24 lần) | Dữ liệu phụ |
| 21/11 | Phân tích thống kê, biểu đồ, ma trận nhầm lẫn, phân tích lỗi | Bảng và hình cho báo cáo |
| 22-23/11 | Viết Report (Word), làm slide (pptx), đóng gói code/config, quay video demo ngắn | Bản nộp |
| 24/11 | Duyệt lại, tập thuyết trình, đệm | Sẵn sàng |
| 25/11 (T4) | Báo cáo | |

## Cắt giảm nếu chậm (theo thứ tự cắt trước)
1. (Đã nâng lên kế hoạch chính 16/11, vì mức C bão hòa) Kịch bản mở rộng E1/E2: nếu buộc phải cắt, cắt E2 (hai lỗi) trước, giữ E1 (no_fault) và thử chống chèn chỉ thị.
2. Đo fix validity bằng cách áp dụng thật: giảm còn 12 lần.
3. (Đã thực hiện 16/11) Mức SNMP bị bỏ: ablation hai mức A và C, nêu rõ giới hạn.
Không cắt: tập test chính 60 lần, so sánh rule và LLM, Wilson/McNemar, báo cáo Word, slide, code/config.

## Sản phẩm nộp (checklist)
- [ ] Report (Word): chương 1-9 theo `REPORT_DRAFT.md`, có kết quả và phân tích lỗi
- [ ] Slide (pptx), kèm hình/biểu đồ
- [ ] Code: repo `aiops-netfault-lab` (zip từ `git archive`), `requirements.txt`, README
- [ ] File config: `baseline/*_golden.cfg` (đã che bí mật)
- [ ] Bằng chứng: ảnh E01-E05 và kết quả khả thi
- [ ] (tuỳ chọn) video demo
