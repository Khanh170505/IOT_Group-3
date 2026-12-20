# Integration Log, Risks & Change History (Role 2)

Updated: 18 December 2026
Owner: Role 2 (Requirements and Integration)
Status: Active working record — team names and target dates pending. Role 1 verified the Wokwi gateway on 20 December.

> Note: Keep private credentials, cookies, tokens, and `.secrets/` contents out of this file.

## Role 1 update, 20 December 2026

The [live Wokwi summary](../VERIFICATION.md#combined-handoff) resolves the gateway blocker for Room 01 on the lead machine. Role 5 still needs to check the release independently. See [developer verification](../VERIFICATION.md#phase-7-combined-release-check-20-december-2026) for security, load and restore results. Both duration trials stopped early. The table below preserves the 18 December assessment.

## 1. Integration Checkpoints

| Checkpoint | Owners (Names TBD) | Exit condition | Status | Evidence / Blocker |
|---|---|---|---|---|
| A. Environment | 1 / 4, then all receivers | README setup works with locally generated secrets and healthy services | Partial | Windows baseline verified locally (`VERIFICATION.md`); macOS/Linux untested |
| B. Interface review | 2 with 1 / 3 / 4 | D1, D6, and negative examples match the source code | In progress | D1/D6 aligned by Role 2; review confirmation from Roles 1/3/4 and PR #2 commit check pending |
| C. First firmware report | 1 / 3 / 4 (observed by 5) | Same `report_id` appears in Wokwi serial, stored ack, DB, and API/UI | Blocked | `firmware/` (`diagram.json`, `wokwi.toml`) and Wokwi local gateway access still pending |
| D. Features | 1 / 3 / 4 / 5 | Metrics, alerts, settings, history, and status pass agreed cases | Pending | Server side implemented locally; Wokwi and independent checks pending |
| E. Recovery & security | 1 / 3 / 5 | Retry, replay, overflow, reboot, ACL, TLS, and fault results recorded | Pending | Local fault/ACL tests done; firmware recovery (`<= 30 s`), 429, and simultaneous load pending |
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
| Wokwi local gateway access & plan unverified | Checkpoint C, `R2-REQ-09`, `R2-REQ-10` | Verify gateway access and firmware MQTT/TLS route (plus library QoS) | Role 3 | TBD |
| Team names, target dates & test windows missing | Checkpoints A–F | Real names and deadlines per role | All | TBD |
| D6 base commit reference (`59565dc` + local edits vs. PR #2 `c287be8`) | Checkpoint B | Confirm current baseline commit for D6 & Role 5 testing | Role 1 | TBD |
| Missing Chapter 4, section 4.5.5 security checklist | Security handover review | Locate PDF / confirm checklist with lecturer | Role 2 / Lecturer | TBD |

## 4. Risk Register

| ID | Risk | Impact | Status | Owner | Mitigation / Next action | Review date |
|---|---|---|---|---|---|---|
| R-01 | Wokwi gateway / account access unavailable | High | Open | Role 3 | Verify access early; if unavailable, Role 2 coordinates a documented scope decision | TBD |
| R-02 | Firmware cannot validate local TLS or UTC | High | Open | Role 3 with Role 1 | Isolate clock, CA certificate, and hostname failures step by step | TBD |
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

## 6. Week 12 Self-Assessment & Course Items (Pending)

- [ ] Collect **Chapter 5, section 5.4.1** grading criteria and record team evidence & gaps for Exercise 5.3.
- [ ] Obtain **Chapter 4, section 4.5.5** security checklist and confirm handover evidence.
- [ ] Confirm final submission format and simulator-delivery requirements with the lecturer (and verify D1–D8 consistency before assembly).
