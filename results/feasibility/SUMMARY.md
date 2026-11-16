# Kiem tra kha thi 6 loai loi (2026-11-15, testbed AIOps_Fault_Lab)

Moi loi duoc kiem tra bang `feas.py`: kiem tra sach -> inject -> cho -> thu bang chung -> rollback -> kiem tra sach.
Clean state = OSPF FULL x2 tren R1 va PC5/PC6 deu ping duoc Server 10.10.30.10. Tat ca 7 kich ban deu rollback ve trang thai sach.

| Loi | Tai hien | Nguon bang chung chinh | Ghi chu |
|---|---|---|---|
| Link failure (R2 Gi0/1 shutdown) | Co | Syslog (LINK-5-CHANGED, LINEPROTO), route 10.10.30.0 mat, ping timeout | Day la loi can shut cong toi Server; shut mot trong hai link R1-R2 khong gay mat ket noi vi con duong du phong |
| OSPF flapping (R1 Gi0/2 shut/no shut x3) | Co | Syslog OSPF-5-ADJCHG FULL->DOWN->LOADING->FULL lap lai | Con 2 link nen Gi0/3 van FULL |
| VLAN misconfig (SW Gi0/1 vao VLAN 30) | Co | `show vlan brief`, ping gateway/Server that bai; syslog chi co CONFIG_I | Dung du doan cua de bai: gan nhu khong co syslog |
| ACL block (deny icmp VLAN10 -> Server tren R1 Gi0/1.10) | Co | Ping nhan "administratively prohibited", bo dem ACL (3 matches), syslog SEC-6-IPACCESSLOGDP; PC6 khong bi anh huong | Bang chung phong phu nhat, chi chan mot dich vu |
| DHCP exhaustion (excluded-address toan bo pool VLAN10) | Co | PC5 IP 0.0.0.0, `show ip dhcp server statistics` (DISCOVER 67, OFFER 3), pool utilization | IOS khong sinh syslog "pool exhausted" mac dinh, bang chung chu yeu o `show` |
| Duplex mismatch (R1 Gi0/2 duplex half) | Khong do duoc | Chi thay `duplex half` trong running-config; 0 loi/collision, khong co log | Thiet bi ao khong tai hien -> thay bang MTU mismatch (da duoc de bai du phong) |
| MTU mismatch (R1 Gi0/2 ip mtu 1400 + bounce) | Co | `show ip ospf neighbor` ket o EXSTART tren Gi0/2; ghi nhan khong co syslog khi ket | Phai bounce interface vi OSPF chi kiem tra MTU luc dung adjacency |

Quyet dinh (Week 1): bo duplex mismatch, dung MTU mismatch lam loi thu 6.

## Phat hien cho thiet ke evidence builder
- `show logging` tren thiet bi tron dong cu co gio `Nov 12 08:5x` (truoc khi NTP chinh) voi dong moi `Nov 15 14:5x`: bo gom bang chung phai loc theo cua so thoi gian va khong tin gio truoc luc dong bo NTP.
- SW sinh nhieu log nhieu/khong lien quan (GRUB-5-CONFIG_*, CDP-4-NATIVE_VLAN_MISMATCH tu thiet bi cua lop khac qua mang MGMT chung): can tat CDP o cong MGMT (da lam) va loc khi dua vao LLM.
- Nguon bang chung khac nhau theo loi: link/OSPF flap/ACL co syslog manh; VLAN misconfig, DHCP exhaustion, MTU mismatch chu yeu o `show` -> day la co so de thi nghiem ablation (log / log+SNMP / log+SNMP+show) co y nghia.
- Khong co syslog khi loi "ket" o trang thai on dinh (MTU, VLAN): engine chi dung log se khong thay.
