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
