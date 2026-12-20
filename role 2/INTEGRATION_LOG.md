# Integration Log, Risks & Change History (Role 2)

Updated: 20 December 2026
Owner: Role 2 — Quirin Maier (Requirements and Integration)
Status: Active working record — names for Roles 1, 3, 4 and 5, target dates, and remaining acceptance items pending.

> Note: Keep private credentials, cookies, tokens, and `.secrets/` contents out of this file.

## Role 1 update, 20 December 2026

The [live Wokwi summary](../VERIFICATION.md#combined-handoff) resolves the gateway blocker for Room 01 on the lead machine. Role 5 still needs to check the release independently. See [developer verification](../VERIFICATION.md#phase-7-combined-release-check-20-december-2026) for security, load and restore results. Both duration trials stopped early. The table below preserves the 18 December assessment.

## 1. Integration Checkpoints

| Checkpoint | Owners | Exit condition | Status | Evidence / Blocker |
|---|---|---|---|---|
| A. Environment | 1 / 4, then all receivers | README setup works with locally generated secrets and healthy services | Partial | Windows baseline verified locally (`VERIFICATION.md`); macOS/Linux untested |
| B. Interface review | Quirin Maier (2), Roles 1 / 3 / 4 / 5 | D1, D6, and negative examples match the source code | In progress | D1 v1.2 is in `Deliverable Submissions/`; Role 5 owns final D6 and recorded 23/23 Postman checks. Role 2 review of source/contract details remains open |
| C. First firmware report | Roles 1 / 3 / 4 (observed by 5) | Same `report_id` appears in Wokwi serial, stored ack, DB, and API/UI | Verified by Role 1; report follow-up open | Gateway/Wokwi path verified; 82 first-boot reports matched API history (`VERIFICATION.md`). `role 3/ROLE_3_TEST_REPORT.md` remains 0 bytes |
| D. Features | Roles 1 / 3 / 4 / 5 | Metrics, alerts, settings, history, and status pass agreed cases | Role 5 results recorded | `R2-REQ-01`–`R2-REQ-14` are marked `Pass` in the matrix from Role 5's 20 Dec run; `R2-REQ-15` and `R2-REQ-16` remain `Not run` |
| E. Recovery & security | Roles 1 / 3 / 5 | Retry, replay, overflow, reboot, ACL, TLS, and fault results recorded | Role 5 checks recorded; duration/WAN items open | Role 5 evidence covers Wokwi recovery/overflow, TLS, ACL, retained-message and permissions checks. 24 h Wokwi trial, seven-day trial and WAN-loss test remain open |
| F. Final acceptance | All (independent testing by 5) | Matrix, 24 h / 7 d trials, external rebuild, and submission checklist reviewed | Pending | Not started |

## 2. Device Allocation & Test Windows

Mosquitto maps the authenticated username to the effective client ID. Do not run two clients (e.g. local publisher + Wokwi) on the same room account at the same time. Run service/fault/timing scripts sequentially in reserved windows.

| Device ID(s) | Reserved activity | Owner | Window / Notes |
|---|---|---|---|
| `room-01` | First Wokwi firmware integration | Role 3 | Keep free from test scripts during Wokwi runs |
| `room-03` | `tests/ui_polish_smoke.py` | Role 5 | Injects readings and a browser-boundary 503 fixture |
| `room-06`, `room-07`, `room-10` | `scripts/verify_persistence.py` | Role 5 | Restarts backend and stops/starts PostgreSQL |
| `room-08` | `scripts/verify_timing.py` | Role 5 | Requires ~3 uninterrupted real minutes |
| `room-09` (and `room-01`–`room-10`) | `scripts/verify_integration.py` & `tests/browser_smoke.py` | Role 5 | `--faults` stops/restarts backend; multi-device test uses all 10 IDs |

## 3. Open Cross-Role Blockers

| Blocker | Blocked task / Checkpoint | Needed input | Supplier | Next review date |
|---|---|---|---|---|
| Wokwi gateway/TLS access | Checkpoint C | Resolved for the Room 01 run on the lead machine; independent/final-package sign-off remains with Role 5 | Role 1 / Role 3 | Resolved 20 Dec; confirm on final package |
| Empty Role 3 test report | Checkpoints C–E | Populate `role 3/ROLE_3_TEST_REPORT.md` with source revision and runtime test evidence; current verification is recorded in `VERIFICATION.md` and Role 5 results | Role 3 | TBD |
| Team names, target dates & test windows missing | Checkpoints A–F | Real names and deadlines per role | All | TBD |
| Old D6 baseline reference (`59565dc` / `c287be8`) | Checkpoint B | Superseded by current submission revision `59f109f`; D6 submission is owned by Role 5 | Role 1 / Role 5 | Resolved 20 Dec |
| Earlier milestone records and Integration Log index link | Final submission | Verify existing outline, quantified benefit/two-scenario analysis and other earlier milestone records; link this log from `Deliverable Submissions/README.md` | Role 2 / Role 5 | TBD |
| Missing Chapter 4, section 4.5.5 security checklist | Security handover review | Locate PDF / confirm checklist with lecturer | Role 2 / Lecturer | TBD |

## 4. Risk Register

| ID | Risk | Impact | Status | Owner | Mitigation / Next action | Review date |
|---|---|---|---|---|---|---|
| R-01 | Wokwi gateway/account access unavailable | High | Closed (developer verification) | Role 1 / Role 3 | Gateway path and Room 01 Wokwi run verified on 20 Dec; `role 3/ROLE_3_TEST_REPORT.md` remains empty, so retain traceability follow-up above | Resolved 20 Dec |
| R-02 | Firmware TLS/UTC validation unavailable | High | Closed for the verified run; report follow-up open | Role 1 / Role 3 | `VERIFICATION.md` records Wokwi TLS/connectivity; add source revision and runtime detail to the still-empty `role 3/ROLE_3_TEST_REPORT.md` | Resolved 20 Dec |
| R-03 | Concurrent clients displace the same device account | Medium | Open | Role 2 | Reserve device IDs and sequential test windows (see Section 2) | TBD |
| R-04 | Recovery retry waits for the next 60 s sample | Medium | Open | Role 3 / Role 5 | Implement independent retry scheduling; measure actual resumption vs. 30 s target | TBD |
| R-05 | macOS / Linux permission or architecture failure | Medium | Open | Role 1 / Role 4 | Test non-Windows setup before claiming cross-platform support | TBD |
| R-06 | 24 h / 7 d duration trials cannot finish before submission | High | Open | Role 2 / Role 5 | Schedule runs early; report actual elapsed duration honestly | TBD |
| R-07 | Security checklist (Chapter 4, section 4.5.5) still missing | Medium | Open | Role 2 | Obtain section 4.5.5 and confirm required security evidence for handover | TBD |
| R-08 | Secret or private key accidentally included in an export | High | Open | All (Role 4 coordinates) | Review staged files, Postman exports, and screenshots before sharing | Ongoing |

## 5. Contract & Scope Change Log

| Date | Version | Old rule | New rule | Reason | Affected files / tests | Agreed by |
|---|---|---|---|---|---|---|
| 2026-12-18 | D1 v1.1 / D6 v0.1 | Older D1/D6 wording differed on edge-case details | Aligned D1 with current D6 rules | Keep single consistent contract across Roles 1–5 | `Deliverable Submissions/D1_REQUIREMENTS By role 2.md`, `Deliverable Submissions/D6_INTERFACE_SPECIFICATION By role 5.md` | Role 2 (team review pending) |
| 2026-12-20 | Submission handoff / acceptance baseline | D1 and D6 were maintained under `role 2/`; D6 ownership and independent results were pending | D1 v1.2 and D6 moved into `Deliverable Submissions/`; Role 5 owns final D6 maintenance; `R2-REQ-01`–`R2-REQ-14` are the Role 5 acceptance baseline | Record the handoff and independent test baseline in merged revision `59f109f` | Submission index, D1, D6, `role 2/REQUIREMENTS_MATRIX.md`, `role 5/Results.md` | Role 2 / Role 5 |

## 6. Week 12 Self-Assessment & Course Items (Pending)

- [ ] Collect **Chapter 5, section 5.4.1** grading criteria and record team evidence & gaps for Exercise 5.3.
- [ ] Obtain **Chapter 4, section 4.5.5** security checklist and confirm handover evidence.
- [ ] Confirm final submission format and simulator-delivery requirements with the lecturer (and verify D1–D8 consistency before assembly).
- [ ] Complete the 24-hour Wokwi run, seven-day trial, external rebuild, and WAN-loss test; keep `R2-REQ-15` and `R2-REQ-16` open until evidenced.
- [ ] Verify and link the earlier milestone records requested in `Deliverable Submissions/README.md`; add a link to this log from that index.
