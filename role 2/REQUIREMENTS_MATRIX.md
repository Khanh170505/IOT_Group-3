# Requirements and Acceptance Matrix (Role 2)

Status: Draft baseline (initial Role 5 independent results pending).
Base rules: `Deliverable Submissions/D1_REQUIREMENTS By role 2.md` and `Deliverable Submissions/D6_INTERFACE_SPECIFICATION By role 5.md`.
Test case reference: `ROLE_5_IMPLEMENTATION_GUIDE.md` (Section 8).
Allowed Result values: `Not run` | `Pass` | `Fail` | `Blocked`.

> The Result column is for independent Role 5 runs. See the [Role 1 register](../VERIFICATION.md) for developer evidence updated 20 December.

> Note: Author checks recorded on 17 December 2026 in `VERIFICATION.md` (Phase 2 at `cc25eec`; isolated deployment at `59565dc` with local edits) do NOT replace independent Role 5 acceptance.

| Working ID | D1 / Course Ref | Requirement | Implementation | Source / Scope | Acceptance | Test IDs (Role 5) | Owner | Result | Evidence / Commit |
|---|---|---|---|---|---|---|---|---|---|
| R2-REQ-01 | FR1, FR2, OR1, OR10 | Report all four metrics with explicit units, UTC time, and simulation source | `Telemetry.cs`; `firmware/src/main.cpp` | Wokwi, local-publisher, UI | Valid 10-field JSON, snake_case, explicit UTC, visible source label | R5-05, R5-08, R5-24 | 1 / 3 | Not run | Role 1 traced room-01-AE81F25B-000002 through Wokwi, SQL, API and Edge. |
| R2-REQ-02 | FR3, OR7 | Store each device/report identity once and acknowledge after DB commit | `Ingestion.cs`, `IaqDb.cs` | Server / DB | Unique `(device_id, report_id)`; stored ack only after commit; conflict gets no ack | R5-05, R5-06, R5-07, R5-09, R5-17 | 1 / 4 | Not run | Local integration (8) & persistence (5) passed; Role 5 pending |
| R2-REQ-03 | FR4, OR8 | Show latest valid data without rollback by older history | `Ingestion.cs`, `IaqDb.cs` | Server / DB | Older/replayed data never rolls `latest` backward or drives live streaks | R5-09, R5-10 | 1 / 4 | Not run | Role 5 independent check pending |
| R2-REQ-04 | FR5, OR2, OR3 | Activate/clear alerts using two fresh breach/normal reports | `Streak.cs`, `Telemetry.cs`, `Ingestion.cs` | Server | Inclusive limits; 2 fresh breaches open alert; 2 fresh normal close it | R5-11, R5-12 | 1 | Not run | 24 unit tests passed locally; Role 5 per-metric run pending |
| R2-REQ-05 | FR6, OR4 | Save editable server thresholds and confirm saved values | `DeviceEndpoints.cs`, `IaqDb.cs` | Server / UI | Valid PUT persists and resets pending counts; active alerts stay until 2 normal reports | R5-13 | 1 / 4 | Not run | Local 12-route HTTP check (17 Dec); Postman & streak test pending |
| R2-REQ-06 | FR4, NFR5 | Retrieve bounded/paginated history with stable ordering | `DeviceEndpoints.cs`, `HistoryWindow.cs` | Server / DB | Range <= 7 days, `page >= 1`, `pageSize` 1..500, ordered by time then ID | R5-14 | 1 / 4 | Not run | Local 400 check for oversized page; Role 5 run pending |
| R2-REQ-07 | OR9 | Request status with matching UUID and 15-second reply window | `DeviceEndpoints.cs`, `Ingestion.cs`; `firmware/src/main.cpp` | Wokwi, server | HTTP 202 pending; first matching reply `< 15 s`; timeout at 15 s | R5-15 | 1 / 3 | Not run | Role 1 matched Wokwi status UUIDs. See the verification register for timeout checks. |
| R2-REQ-08 | FR4, OR5 | Separate device contact age from valid-measurement age (180 s cutoff) | `DeviceEndpoints.cs`, `Telemetry.cs` | Server | Stale vs offline tracked separately; active alerts preserved | R5-16 | 1 | Not run | Role 1 observed stale while online at 181 s, then offline after 180.189 s of silence. |
| R2-REQ-09 | FR1, NFR2, OR6 | Fixed 60-second sample schedule and max 60 pending RAM reports | `firmware/src/main.cpp` | Wokwi | Oldest dropped on overflow, discard count increments, reboot clears RAM | R5-18, R5-19 | 3 | Not run | Wokwi cadence, overflow and reboot evidence in the Role 1 live report. |
| R2-REQ-10 | FR2, NFR2, OR8 | Retry original reports and resume delivery within 30 s target | `firmware/src/main.cpp` | Wokwi | Delivery resumes `<= 30 s` after broker recovery with original ID/time | R5-20 | 3 | Not run | Wokwi delivery resumed in 3.546 seconds with the original timestamp. |
| R2-REQ-11 | NFR5 | Retain 7-day measurement history while keeping active state/settings | `Retention.cs`, `IaqDb.cs` | Server / DB | Hourly cleanup removes expired rows; latest, thresholds & active alerts kept | R5-23 | 1 / 4 | Not run | Local cleanup tested with 8-day fixtures; Role 5 & live duration pending |
| R2-REQ-12 | NFR3, OR11 | Restrict operator API and device MQTT topics with verified TLS | `Program.cs`, `mosquitto.conf`; `firmware/src/main.cpp` | Wokwi, server | Auth cookie + CSRF + login limit (5/min); ACLs & `retain=false`; verified CA | R5-02, R5-03, R5-04, R5-22 | 1 / 3 | Not run | Role 1 verified 401, CSRF, 429, ACL and firmware TLS. Role 5 Postman checks remain open. |
| R2-REQ-13 | NFR4 | Distinguish ten device identities without data/threshold mixing | `IaqDb.cs`, `mosquitto.conf`, publisher/firmware | Local-publisher, Wokwi | 10 isolated identities; simultaneous publish without duplicates or loss | R5-21, R5-28 | 1 / 3 | Not run | Role 1 repeated the ten-client burst in Phase 7. Independent load test pending. |
| R2-REQ-14 | NFR1 | Dashboard display within 5 s of backend ingress receipt | `MqttWorker.cs`, `app.js` | Server / UI | Measured from `received_at` to visible browser value with matching ID | R5-25, R5-24 | 1 | Not run | One Phase 7 Chromium sample took 1.995 seconds. |
| R2-REQ-15 | AT10.2–AT10.4 | Complete 24-hour stability, 7-day trial, and unaided external rebuild | Full stack + handover docs | Docs / full system | Real elapsed durations recorded; another team rebuilds from README | R5-01, R5-26 | 1 / 3 / 4 / 5 | Not run | Both trials stopped after about 34 minutes. Restored reads and an isolated write passed on the same Docker engine. External rebuild pending. |
| R2-REQ-16 (extra) | OR12, AT10.1 | Continue local operation during internet loss (LAN/server/power intact) | Local Docker stack + `local-publisher` | Local-publisher / server | Publish, store & dashboard keep working with WAN disconnected | R5-27 | 1 / 5 | Not run | Separated from R2-REQ-15 per Role 2 guide |

## Next Open Course Items (not yet in matrix)
- Week 12 team self-assessment against **Chapter 5, section 5.4.1** (Exercise 5.3).
- Missing **Chapter 4, section 4.5.5** security checklist for handover.
