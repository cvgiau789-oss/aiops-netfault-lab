# Rubric chấm và kế hoạch thí nghiệm (v0.1, đã được nhóm duyệt 2026-11-15)

Đề tài: AIOps Network Fault Diagnosis Lab (CSN301, nhóm Châu Văn Giàu và Ngô Xuân Vĩnh, GVHD Dr. Phan Van Vinh).
Ngày soạn: 2026-11-15. Trạng thái: **DRAFT**. Sau khi nhóm (và nếu được, GVHD) duyệt, đóng băng bằng git tag `rubric-v1` **trước khi chạy bất kỳ thí nghiệm kiểm tra nào**. Mọi thay đổi sau đó phải ghi lại như một sai lệch (deviation) trong báo cáo.

Mục đích tài liệu: định nghĩa trước cách chấm, cỡ mẫu, so sánh và phương pháp thống kê, để kết quả không bị điều chỉnh theo kết quả đã thấy.

## 1. Câu hỏi nghiên cứu và giả thuyết

- RQ1: Engine LLM có chẩn đoán đúng nguyên nhân gốc chính xác hơn engine rule-based trên cùng bằng chứng không?
- RQ2: Mỗi nguồn bằng chứng (log, SNMP, `show`) đóng góp bao nhiêu cho độ chính xác của LLM (ablation)?
- RQ3: Chênh lệch về thời gian chẩn đoán, độ nhất quán và chi phí là bao nhiêu?

Chỉ tiêu chính (primary endpoint, chỉ một): **root-cause accuracy của LLM(C) so với Rule(C) trên tập test, so sánh cặp bằng McNemar (exact)**, C là mức bằng chứng đầy đủ (log + SNMP + show).
Mọi so sánh khác là chỉ tiêu phụ (secondary), báo cáo với hiệu chỉnh Holm và khoảng tin cậy, không tuyên bố ý nghĩa thống kê nếu không đạt.
Không đặt giả thuyết định hướng quá mạnh: nếu rule-based thắng hoặc hòa, báo cáo đúng như vậy.

## 2. Danh mục lỗi và nhãn ground truth

Sáu loại lỗi (nguyên nhân gốc, `root_cause`):

| Mã | Loại lỗi | Cách inject (đã kiểm tra khả thi 2026-11-15) |
|---|---|---|
| `link_failure` | Link failure | shutdown cổng |
| `ospf_flapping` | OSPF flapping | shut/no shut cổng lặp lại 3 chu kỳ |
| `vlan_misconfig` | VLAN misconfig | đặt cổng access vào VLAN sai, hoặc bỏ VLAN khỏi trunk |
| `acl_block` | ACL chặn nhầm | ACL deny trên subinterface/cổng |
| `dhcp_exhaustion` | DHCP pool cạn | loại trừ toàn bộ pool bằng `ip dhcp excluded-address` |
| `mtu_mismatch` | MTU mismatch (thay duplex mismatch) | `ip mtu 1400` một phía rồi bounce cổng |

Duplex mismatch bị loại vì không tái hiện được trên thiết bị ảo (xem `results/feasibility/SUMMARY.md`); thay bằng MTU mismatch theo phương án dự phòng của đề bài.
Engine được phép trả thêm nhãn `unknown` (không kết luận). Nhãn `unknown` được tính là sai khi chấm độ chính xác, nhưng tách riêng trong bảng lỗi để phân tích.

Mỗi lần chạy phải có bản ghi ground truth (JSON), do injector ghi **trước** khi engine nhìn thấy bằng chứng, và engine không bao giờ đọc file này:

```json
{
  "run_id": "R-0042",
  "fault": "acl_block",
  "device": "R1",
  "interface": "GigabitEthernet0/1.10",
  "link_peer": null,
  "params": {"acl": "FAULT-ACL", "match": "icmp 10.10.10.0/24 -> 10.10.30.10"},
  "t_inject": "2026-11-20T14:03:49Z",
  "t_rollback": "2026-11-20T14:06:10Z",
  "pre_clean": true,
  "post_clean": true
}
```

## 3. Kịch bản (các biến thể thiết bị/cổng)

Để thay đổi thiết bị/cổng bị lỗi (docx 3.4), mỗi loại lỗi có nhiều đích:

| Lỗi | Các đích (device, interface) |
|---|---|
| `link_failure` | R2 Gi0/1 (về Server); R1 Gi0/1 (trunk tới SW); SW Gi1/0 (cổng PC5) |
| `ospf_flapping` | R1 Gi0/2; R1 Gi0/3; R2 Gi0/2; R2 Gi0/3 |
| `vlan_misconfig` | SW Gi1/0 (cổng PC5) vào VLAN 30; SW Gi0/2 vào VLAN 30; SW Gi0/0 bỏ VLAN 10 khỏi trunk |
| `acl_block` | R1 Gi0/1.10 chặn ICMP tới Server; R1 Gi0/1.20 chặn ICMP tới Server; R1 Gi0/1.10 chặn UDP 53 (DNS) |
| `dhcp_exhaustion` | pool VLAN10 (R1); pool VLAN20 (R1) |
| `mtu_mismatch` | R1 Gi0/2; R1 Gi0/3; R2 Gi0/2; R2 Gi0/3 |

Một lần chạy chỉ có một lỗi. Mở rộng tùy chọn (chỉ nếu còn thời gian, báo cáo riêng, không nằm trong chỉ tiêu chính): hai lỗi cùng lúc, sự kiện lành tính (thay đổi có kế hoạch giống lỗi), thử tiêm chỉ thị giả vào log (prompt injection).

## 4. Thiết kế thí nghiệm

- **Hai tập chạy tách biệt:**
  - Tập **dev**: 3 lần mỗi lỗi = 18 lần. Dùng để viết rule, soạn prompt, sửa lỗi script. Không dùng để báo cáo kết quả chính.
  - Tập **test**: 10 lần mỗi lỗi = 60 lần. Chỉ chạy sau khi đóng băng rule engine và prompt (tag `engines-frozen`). Đây là tập báo cáo.
- **Ngẫu nhiên hóa:** lịch chạy (thứ tự lỗi và đích) sinh bằng seed cố định, lưu `schedule_test.csv` và commit **trước khi chạy**. Các đích của mỗi lỗi luân phiên cân bằng trong 10 lần.
- **Giữa các lần:** rollback, đợi hội tụ, kiểm tra trạng thái sạch (OSPF FULL hai link, PC5 và PC6 ping được Server). Lần chạy nào không sạch trước khi inject thì không bắt đầu; không sạch sau rollback thì dừng và xử lý tay.
- **Cùng bằng chứng cho hai engine:** bằng chứng của mỗi lần chạy được thu **một lần**, lưu bất biến (JSON kèm hash), cả hai engine và mọi mức ablation đọc từ đó.
- **Mức bằng chứng:** A = chỉ log; B = log + SNMP; C = log + SNMP + `show`. Cả LLM và Rule đều được chạy ở A, B, C (Rule bị giới hạn đầu vào tương ứng).
- **Cửa sổ bằng chứng:** engine nhận bằng chứng trong cửa sổ cố định quanh thời điểm triệu chứng `t_symptom` (định nghĩa: thời điểm probe giám sát đầu tiên thất bại, hoặc log đầu tiên khớp bộ lọc cảnh báo, lấy cái sớm hơn). Cửa sổ: từ `t_symptom - 120 s` đến `t_symptom + 60 s`. Engine không bao giờ nhận `t_inject` hay ground truth.
- **Giờ:** chỉ tin dấu thời gian sau khi NTP đồng bộ; evidence builder loại các dòng log có giờ ngoài cửa sổ và các dòng nhiễu đã biết (ví dụ `GRUB-5-CONFIG_*`).
- **Chạy không hợp lệ (invalid):** pre/post không sạch, injector báo lỗi, mất telemetry (Server hoặc rsyslog hỏng). Chạy không hợp lệ được **báo cáo đầy đủ** (số lượng và lý do) và chạy lại vào cùng ô lịch; không được bỏ chạy chỉ vì engine trả kết quả sai.

## 5. Định nghĩa chỉ số (rubric)

**Root-cause accuracy.** Một lần chạy đúng nếu `root_cause` của engine bằng nhãn ground truth (so khớp chính xác theo mã ở mục 2). `unknown` hoặc JSON không hợp lệ tính là sai.

**Localization accuracy.** Đúng nếu root_cause đúng **và** vị trí đúng. Hai mức, định nghĩa trước:
- *Strict (chỉ tiêu chính của localization):* `device` đúng và `interface` đúng (so khớp tên cổng chuẩn hóa, ví dụ `Gi0/2` = `GigabitEthernet0/2`).
- *Lenient (phụ):* cho `link_failure`, `ospf_flapping`, `mtu_mismatch` chấp nhận cả hai đầu của link bị ảnh hưởng (`link_peer`); cho `dhcp_exhaustion` chấp nhận `device` đúng và pool/VLAN đúng.
Với `vlan_misconfig`: device = SW, interface = cổng bị đổi VLAN (hoặc trunk `Gi0/0` khi bỏ VLAN khỏi trunk). Với `acl_block`: device và subinterface nơi ACL được áp.

**Time to diagnosis.** Chia ba phần, tất cả đo bằng đồng hồ máy chủ đồng bộ NTP:
- `T_detect = t_symptom - t_inject`;
- `T_collect` = từ `t_symptom` đến khi bằng chứng đầy đủ sẵn sàng (gồm thu `show`/SNMP);
- `T_engine` = thời gian engine trả kết quả (rule: thời gian tính; LLM: thời gian gọi API).
`T_total = T_collect + T_engine` (tính từ `t_symptom`) và `T_e2e = T_detect + T_total`. Chỉ tính cho lần chạy chẩn đoán đúng; báo cáo trung vị và khoảng phân vị 25-75, không chỉ trung bình.

**Fix suggestion validity.** Engine trả `fix_steps` dưới dạng cấu trúc, mỗi bước là một hành động trong danh mục cố định: `no_shutdown`, `remove_acl`, `set_access_vlan`, `restore_trunk_vlan`, `remove_dhcp_exclusion`, `restore_mtu`, `restore_ospf_state`, kèm `device` và `interface`. Trên một tập con (4 lần mỗi lỗi từ tập test, chọn bằng seed, tối đa 24 lần), người thí nghiệm áp dụng **bằng script** các bước mà engine đề xuất vào trạng thái lỗi. Hợp lệ nếu sau khi áp dụng:
1. kiểm tra sạch đạt (OSPF FULL hai link, PC5 và PC6 ping được Server, DNS phân giải được `server.lab.local`), **và**
2. không có thay đổi cấu hình ngoài phạm vi (so với cấu hình gốc `baseline/*_golden.cfg`, chỉ khác ở mục liên quan đến lỗi).
Engine không bao giờ tự chạy lệnh trên thiết bị. Bước không thuộc danh mục hoặc có `device` sai bị tính là không hợp lệ.

**Consistency.** Với 18 lần chạy test được chọn (3 mỗi lỗi, chọn bằng seed), chạy LLM lặp 5 lần trên **cùng** bằng chứng (temperature 0). Báo cáo tỷ lệ đồng thuận với đáp án đa số, cho `root_cause` và cho cặp (`root_cause`, `device`, `interface`).

**Cost and latency.** Với mỗi lần gọi LLM ghi: số token vào, số token ra, độ trễ API, tên và phiên bản model. Báo cáo chi phí quy đổi mỗi chẩn đoán và tổng.

**Failure analysis.** Ma trận nhầm lẫn 7x7 (6 lỗi và `unknown`) cho mỗi engine. Mỗi chẩn đoán sai được gán đúng một loại: (a) sai nhóm lỗi, (b) đúng nhóm sai vị trí, (c) bịa bằng chứng (trích dẫn dòng log/lệnh không có trong bằng chứng), (d) `unknown`/bỏ cuộc, (e) JSON không hợp lệ, (f) đề xuất sửa nguy hiểm hoặc ngoài phạm vi. Hai người nhóm gán nhãn độc lập và ghi lại tỷ lệ bất đồng; bất đồng giải quyết bằng thảo luận.

## 6. Phương pháp thống kê (định trước)

- Tỷ lệ (accuracy, localization, fix validity, đồng thuận): khoảng tin cậy **Wilson 95%** bằng `statsmodels.stats.proportion.proportion_confint(count, nobs, method="wilson")`. Báo cáo tổng thể (n=60) và theo loại lỗi (n=10, khoảng tin cậy sẽ rộng, nói rõ điều này).
- So sánh cặp hai engine (hoặc hai mức ablation) trên **cùng** các lần chạy: **McNemar exact** (`statsmodels.stats.contingency_tables.mcnemar(table, exact=True)`), báo cáo cả bảng 2x2 và số cặp bất đồng (discordant).
- Chỉ tiêu phụ (localization, fix validity, ablation A/B/C): hiệu chỉnh nhiều phép thử bằng **Holm**; báo cáo p chưa hiệu chỉnh và đã hiệu chỉnh.
- Thời gian và chi phí: mô tả (trung vị, IQR); kiểm định cặp Wilcoxon chỉ làm tham khảo.
- Không loại ngoại lệ sau khi xem kết quả. Tất cả lần chạy (kể cả không hợp lệ) được báo cáo.
- Không tuyên bố tổng quát hóa ngoài testbed (thiết bị ảo, một topology, 6 loại lỗi, một model LLM).

## 7. Cấu hình engine (đóng băng trước tập test)

- **Rule engine:** luật viết tay, version trong git (`rules_v1`); chỉ chỉnh sửa trên tập dev; đóng băng bằng tag `engines-frozen`. Mục tiêu là baseline hợp lý (có luật cho cả 6 loại lỗi), không phải "đồ chơi".
- **LLM engine:** một model cố định (ghi tên và ngày), `temperature = 0`, đầu ra ép theo JSON Schema, prompt hệ thống cố định (`prompt_v1`). Trường bắt buộc: `root_cause` (enum 6 mã + `unknown`), `device`, `interface`, `confidence` (`low|medium|high`), `evidence_refs` (danh sách id bằng chứng được trích dẫn), `summary`, `fix_steps` (theo danh mục mục 5). Một lần thử lại khi JSON không hợp lệ; nếu vẫn không hợp lệ thì tính là sai và là loại lỗi (e).
- **An toàn phía chẩn đoán:** engine chỉ đọc bằng chứng đã thu, không có công cụ thực thi; văn bản trong log/`show` được đưa vào dạng dữ liệu có ranh giới rõ, không phải chỉ thị.
- Lưu mọi đầu ra thô của engine kèm hash của bằng chứng đầu vào.

## 8. Mối đe dọa đến tính hợp lệ (ghi vào báo cáo)

- Thiết bị ảo (IOSv) có hành vi và nhật ký khác thiết bị thật; duplex mismatch không tái hiện được.
- Cỡ mẫu nhỏ (10 lần mỗi lỗi): khoảng tin cậy rộng, không đủ sức phát hiện chênh lệch nhỏ.
- Rule engine do chính nhóm viết nên chất lượng phụ thuộc người viết; giảm rủi ro bằng tách dev/test và đóng băng trước khi chạy test.
- Rò rỉ dữ liệu: model LLM có thể đã thấy tài liệu Cisco tương tự; không kiểm soát được, nêu rõ.
- Mạng quản lý chung của lớp có thiết bị khác phát log/CDP; đã giảm nhiễu bằng tắt CDP ở cổng MGMT và lọc theo IP nguồn, nhưng vẫn có thể còn nhiễu.
- Thời gian đo bị ảnh hưởng bởi độ trễ console/telnet và tải của server PNETLAB dùng chung.
- Hai người nhóm cùng thiết kế lỗi và chấm lỗi: giảm thiên lệch bằng gán nhãn độc lập và ghi tỷ lệ bất đồng.

## 9. Ngân sách và tiến độ ước lượng

- Số lần chạy lỗi: 18 (dev) + 60 (test) = 78, mỗi lần khoảng 3-4 phút kể cả rollback và kiểm tra sạch, tức khoảng 5-6 giờ chạy, chia nhiều phiên.
- Số lần gọi LLM (tối thiểu): 60 lần x 3 mức ablation = 180; thêm 18 lần x 5 lặp = 90 (nhất quán) = 270 lần, cộng 18 lần dev x 3 mức và thử lại. Cache bằng chứng và dùng model rẻ cho dev; đặt trần chi phí trước khi chạy test và dừng nếu vượt.
- Lịch: soạn xong rubric và `schedule_test.csv` (tuần này) -> telemetry và evidence builder -> khung inject tự động -> rule engine và LLM engine (dev) -> đóng băng -> chạy test -> phân tích.

## 10. Điều kiện đóng băng (checklist trước khi chạy test)

- [ ] Rubric này được nhóm duyệt, tag `rubric-v1`.
- [ ] `schedule_test.csv` sinh bằng seed và commit.
- [ ] Rule engine và prompt LLM đóng băng, tag `engines-frozen`.
- [ ] Model LLM, phiên bản, tham số được ghi lại.
- [ ] Evidence builder và bộ lọc nhiễu đóng băng.
- [ ] Trần chi phí API đặt xong.
- [ ] Sao lưu cấu hình gốc (`baseline/`) và export lab.


## Phụ lục: sai lệch đã ghi nhận trước khi chạy tập test
- **2026-11-16 (D1):** node PC5 gốc bị hỏng đường truyền ảo trong PNETLab nên được thay bằng node VPCS mới (tên PC5, console 30164). Dây mới cắm vào cổng `Gi1/0` của SW (không đổi lại được `Gi0/1`), nên cổng của PC5 là `Gi1/0` (access VLAN 10). Thay đổi này đã được người dùng xác nhận là cố định. Hai biến thể bị ảnh hưởng đổi tên: `lf_sw_gi01` -> `lf_sw_gi10`, `vm_sw_gi01_v30` -> `vm_sw_gi10_v30`; lịch dev/test sinh lại với cùng seed (thứ tự không đổi). Các lần chạy dev cũ (D-001..D-006, topology cũ) được cất ở `data/pilot_old_pc5_port/` làm dữ liệu thử nghiệm, không dùng để báo cáo.

## Phụ lục: kịch bản mở rộng (được người dùng cho phép 2026-11-16)
Mục đích: so sánh hai engine ở nơi luật cứng dễ sai. Chạy như một tập riêng (`schedule_ext.csv`, 24 lần = 8 kịch bản x 3), **không thuộc chỉ tiêu chính** và báo cáo tách biệt. Rule engine không được chỉnh theo các kịch bản này (hold-out); khung chạy và nhãn được đóng băng cùng với tập test.

- **E1 – Sự kiện lành tính (nhãn `no_fault`):** tắt một cổng không dùng trên SW (`Gi1/1`); áp một ACL chỉ cho phép (`permit ip any any log`); làm mới lease DHCP có kế hoạch; đổi OSPF cost. Engine đúng khi trả `no_fault`. Nhãn mới `no_fault` được thêm vào schema đầu ra và vào ma trận nhầm lẫn (8 nhãn).
- **E2 – Hai lỗi cùng lúc:** bốn cặp lỗi độc lập (ví dụ ACL VLAN10 + MTU R2 Gi0/3). Chấm *hit-any*: đúng nếu `root_cause` trùng một trong hai lỗi; localization strict đúng nếu thiết bị và cổng khớp lỗi đã trùng. Đây là chấm lỏng hơn và được nêu rõ; không so sánh trực tiếp với tập chính.
- Thống kê: Wilson 95% và McNemar exact như tập chính; cỡ mẫu nhỏ (n=12 mỗi nhóm) nên chỉ báo cáo mô tả và khoảng tin cậy, không tuyên bố ý nghĩa.
- Chạy sau khi hoàn tất tập test chính để không ảnh hưởng ngân sách và lịch.
- **LLM:** engine nhận thêm lựa chọn `no_fault` ở mọi tập; prompt chính thức vẫn là `prompt_v1` chỉ được đóng băng sau khi sửa xong (hiện chưa đóng băng).

## Phụ lục: sai lệch về nhà cung cấp LLM (2026-11-16)
Proposal liệt kê "OpenAI hoặc Google Gemini" cho engine LLM. Nhóm dùng **Anthropic Claude** (người dùng quyết định). Lý do thực tế: khóa API sẵn có. Điều này không làm đổi thiết kế (đầu ra JSON theo schema, temperature 0). Cần báo GVHD. Model cụ thể (tên và ngày) sẽ được ghi vào cấu hình trước khi đóng băng `engines-frozen`. Rủi ro cần nêu trong báo cáo: engine và phần soạn prompt/rule có chung họ model nên có thể thiên lệch giống nhau; giảm bằng cách rule engine và prompt được viết tách và đóng băng trước tập test.

## Phụ lục: sai lệch về temperature (2026-11-16)
Model `claude-sonnet-5-5` từ chối tham số `temperature` (API trả lỗi `temperature is deprecated for this model`), nên không thể đặt temperature 0 như kế hoạch. Engine dùng mặc định của model; tính ổn định **không được giả định mà được đo** bằng thí nghiệm nhất quán (18 lần chạy x 5 lặp trên cùng bằng chứng). Báo cáo phải nêu rõ sai lệch này và hệ quả (kết quả có thể dao động giữa các lần gọi).

## Phụ lục: bỏ mức bằng chứng SNMP (2026-11-16)
Bộ thăm dò SNMP đã hiện thực và chạy thử thành công trên Server (172 mẫu, hỏi được R1, R2, SW), nhưng **không thể đưa dữ liệu về máy điều khiển**: Mac không route tới mạng lab, tường lửa của trường chỉ cho vào các cổng 30xxx và 8443 (cổng console Telnet phụ của Server bị chặn, đã kiểm tra các cổng 40092 và 39092; ánh xạ sang cổng 30950 không có tiến trình lắng nghe), và đẩy dữ liệu qua GitHub đòi gõ token dài trên console VNC không dán được. Vì vậy **thí nghiệm chính dùng hai mức**: **A = chỉ log** và **C = log + `show` + probe ping** (không có SNMP). Mức B không được chạy. Đây là sai lệch so với đề xuất (log + SNMP + show) và phải nêu rõ trong báo cáo cùng lý do. Mã thăm dò SNMP (`server/snmp_poll.py`, `aiopslab/evidence_snmp.py`) được giữ trong repo như phần đã hiện thực nhưng không dùng trong kết quả.

## Phụ lục: sai lệch E1 (2026-11-17)
Khung chạy ban đầu coi 'không phát hiện triệu chứng' là chạy không hợp lệ. Với sự kiện lành tính (E1, nhãn `no_fault`) điều đó là đúng, nên được sửa: nếu không có triệu chứng thì mốc tham chiếu `t_symptom` là lúc bắt đầu thu bằng chứng. Thay đổi chỉ ảnh hưởng nhóm `no_fault` của tập mở rộng (không đụng tập test chính); các ô E1 đã bị đánh dấu không hợp lệ vì lỗi này được chạy lại.
