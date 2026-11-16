# Design and Evaluation of an AI-Assisted Network Fault Diagnosis System Using Controlled Fault Injection

Course project report draft (CSN301). Authors: Chau Van Giau (2331220061), Ngo Xuan Vinh (2031220009). Supervisor: Dr. Phan Van Vinh.
Status: DRAFT. Sections marked **[RESULTS]** are filled in only after the frozen test set has been run.

## 1. Introduction
(Problem statement and scope follow the approved proposal: non-malicious operational faults only; security attacks are out of scope.)
Research questions: RQ1 accuracy of an LLM engine versus a rule-based baseline on identical evidence; RQ2 contribution of each evidence source (log, SNMP, show output); RQ3 time to diagnosis, consistency, and cost.

## 2. Testbed design
### 2.1 Topology and addressing
The testbed runs on a shared PNETLab server (Cisco IOSv 15.9(3)M6 routers R1 and R2, IOSvL2 switch SW, an Ubuntu 22.04 server, and two VPCS clients).

| Network | Subnet | Notes |
|---|---|---|
| VLAN 10 STAFF | 10.10.10.0/24 | gateway R1 Gi0/1.10 (router-on-a-stick), DHCP on R1, client PC5 (SW Gi1/0) |
| VLAN 20 LAB | 10.10.20.0/24 | gateway R1 Gi0/1.20, DHCP on R1, client PC6 |
| VLAN 30 servers | 10.10.30.0/24 | Server 10.10.30.10, gateway R2 Gi0/1 |
| R1-R2 links | 10.0.12.0/30, 10.0.12.4/30 | two parallel links, OSPF area 0 |
| Management | 172.16.3.0/24 (shared lab network) | out-of-band access for R1, R2, SW (SVI VLAN 99) and Server (ens4) |

Routing is OSPF process 1 (area 0) with passive-interface default and the two inter-router links active. Services on the server: nginx (web), dnsmasq (DNS, zone `server.lab.local`), chrony (NTP), rsyslog (central syslog receiver, UDP/514).
### 2.2 Management plane
SSH v2 only on the VTY lines (restricted to the monitoring host by an access class), local `admin` user, SNMPv2c read-only with an ACL permitting only the monitoring host, syslog to the server, NTP from the server (all devices time-synchronised, which is required for correlating evidence by time), and CDP disabled on ports facing the shared management network. Device configurations are saved as golden baselines (`baseline/`) with secrets redacted.
### 2.3 Telemetry
Evidence sources: (1) syslog, (2) SNMP counters and states (poller on the server), (3) a fixed whitelist of read-only `show` commands plus active ping probes. The same collection battery is used for every run regardless of the injected fault, so evidence cannot leak the fault identity. **[Implementation note]** In the current implementation, device logs are read from the device log buffer (content equivalent to the syslog stream; the server keeps an independent copy).

## 3. Fault injection framework
### 3.1 Fault catalog
Six fault types, each with several target variants (device or interface) to vary the injection point: link failure, OSPF flapping, VLAN misconfiguration, ACL blocking, DHCP exhaustion, and MTU mismatch (replacing duplex mismatch).
### 3.2 Feasibility study (Week 1)
Each fault was injected and rolled back on the testbed to check that it reproduces and what evidence it leaves (see Table: feasibility). Duplex mismatch could not be reproduced on the virtual devices (the setting is accepted but produces no errors, collisions, or log messages), so MTU mismatch was adopted as the pre-approved alternative. Findings that shaped the design: ACL blocking, link failure, and OSPF flapping leave strong syslog evidence; VLAN misconfiguration, DHCP exhaustion, and MTU mismatch leave almost none and are visible mainly in `show` output; and device log buffers mix pre-NTP timestamps with current ones, so the evidence builder must filter by time window.
### 3.3 Injection, labelling, and rollback
Every injection is scripted and reversible. The injector verifies a clean state before injecting (OSPF full adjacency on both links, both clients holding addresses and reaching the server, name resolution working), writes the ground-truth record before evidence collection, and rolls back in a `finally` block. A run whose pre- or post-state is not clean is marked invalid and reported, never silently dropped.
### 3.4 Evidence builder
Evidence is grouped by a time window around the symptom time (120 s before to 60 s after), known noise is filtered, and each item gets a stable identifier so that diagnoses can cite their evidence. All engines read the same immutable evidence file.

## 4. Diagnosis engines
### 4.1 Rule-based baseline
Hand-written rules map evidence patterns to root causes using knowledge of the intended design (expected VLAN per access port, baseline ACLs, baseline DHCP exclusions). The rules were developed only on the development set and frozen before the test set.
### 4.2 LLM engine
The LLM receives the evidence rendered as delimited data blocks and must return a JSON object matching a schema (root cause enum, device, interface, confidence, evidence references, fix steps from a fixed action list). Temperature is 0. Text inside evidence is treated as untrusted data and the system prompt forbids following it. The engine only reads evidence; it never executes commands on devices.
### 4.3 Evidence ablation
Level A: logs only. Level C: logs, show output, and active ping probes. A third level with SNMP (logs and SNMP) was implemented and tested on the server, but its data could not be brought back to the control host through the campus firewall, so SNMP evidence is not part of the experiments (see limitations).

## 5. Experimental design and evaluation protocol
Summarised from the pre-registered rubric (`docs/RUBRIC_AND_EXPERIMENT_PLAN.md`): 18 development runs and 60 test runs (10 per fault), randomised schedule fixed by seed; metrics (root-cause accuracy, strict and lenient localization, time to diagnosis, fix validity, consistency, cost and latency, confusion matrix, failure taxonomy); Wilson 95% confidence intervals; exact McNemar test for paired comparison; Holm correction for secondary comparisons; one primary endpoint (LLM versus rule-based root-cause accuracy at evidence level C).

## 6. Results **[RESULTS]**
(To be filled after the frozen test set has been run.)
## 7. Failure analysis **[RESULTS]**
## 8. Threats to validity
Virtual devices differ from real hardware; small sample size; rule baseline written by the authors; possible training-data exposure of the LLM; shared management network noise; timing influenced by console latency and a shared server.
## 9. Conclusion and future work **[RESULTS]**

## References
Gerhards, R. (2009). The Syslog Protocol (RFC 5424). IETF.
Moy, J. (1998). OSPF Version 2 (RFC 2328). IETF.
Notaro, P., Cardoso, J., and Gerndt, M. (2021). A survey of AIOps methods for failure management. ACM Transactions on Intelligent Systems and Technology.
