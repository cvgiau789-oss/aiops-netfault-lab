# Danh sach bang chung cho bao cao va slide

Quy uoc: bang chung dang text (log, output) do Claude tu luu vao thu muc nay hoac results/.
Anh chup man hinh do Rich chup, dat ten theo ma E01, E02... vao evidence/screenshots/.

## Da co (text, tu dong)
- baseline/R1_golden.cfg, R2_golden.cfg, SW_golden.cfg : cau hinh goc da che bi mat
- results/feasibility/*.txt : ket qua kiem tra kha thi tung loi (pre, inject, bang chung, rollback, post)

## Anh Rich can chup (chua co)
| Ma | Noi dung | Dung cho |
|----|----------|----------|
| E01 | Topology PNETLAB, tat ca node xanh | Mo ta testbed |
| E02 | Console Server: `ip -br a` va `ip route` | Testbed, dia chi |
| E03 | Console Server: `systemctl is-active nginx dnsmasq chrony rsyslog` | Dich vu |
| E04 | Console Server: `chronyc tracking` (Stratum, Leap Normal) | NTP |
| E05 | Console Server: `tail -n 8 /var/log/netlab.log` | Pipeline syslog |

## Se chup/ luu them khi lam (text)
- Truoc/sau moi lan inject: trang thai sach (clean state) theo JSON
- Moi loi: log, show, ping bang chung + moc thoi gian inject/rollback
- Ket qua thi nghiem: bang so lieu, confusion matrix, Wilson CI, McNemar (bang va bieu do)
- Chi phi/do tre LLM moi lan chan doan
