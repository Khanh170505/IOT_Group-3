# Implementation status and remaining work

Updated 20 December 2026 by Role 1. Review after each integration milestone or acceptance run.

The lecturer accepted simulator-only delivery, as confirmed by the Software Lead. Physical hardware and sensor validation are out of scope. See [D1 v1.1](role%202/D1_REQUIREMENTS.md) for requirements and [README](README.md) for setup.

## Verification status

**Phase 4A passed locally on 20 December.** The committed ESP32-C3 firmware compiled with placeholders. All .NET builds, 24 unit tests, publisher buffer checks, 7 standard integration checks, 8 checks with restart, 12 browser checks and 5 persistence checks passed. Offline and stale flags changed after 179.74 seconds with the active alert preserved. The [Phase 4A record](VERIFICATION.md#phase-4a-on-20-december-2026) separates the firmware build from the simulated MQTT traffic used in the running stack.

**Locally verified on 17 December (Role 1) and 19 December (Role 3).** All 24 unit tests and the publisher buffer checks passed. The isolated deployment passed 8 integration, 5 persistence and 12 browser checks. The device went offline after 180.30 seconds and retained its active alert. The ESP32-C3 Wokwi firmware (`room-01`) connected over MQTT/TLS to the local stack and passed `high`, `invalid`, `malformed`, `disconnect`, `overflow` and `reboot` tests (see `role 3/ROLE_3_TEST_REPORT.md`). See the [verification register](VERIFICATION.md) for revisions, limitations and rerun commands.

**Pending.** Independent Role 5 verification, all four adverse scenarios on the integrated system, application verification on a restored database, the 24-hour run, the seven-day trial and another team's rebuild remain open. See the [acceptance checklist](#integration-and-acceptance-checklist).

## Implemented

### Role 1 — Software lead

- ASP.NET Core REST API, operator cookie authentication, hashed password verification, CSRF protection and login rate limiting.
- MQTT/TLS ingestion with per-device identities/ACLs, strict telemetry validation, duplicate recognition/conflict handling, replay metadata and stored acknowledgements after database commit.
- Current readings, history pagination/time filtering, alert queries, threshold editing and correlated status requests/replies.
- Alert state transitions after two fresh breaches/two fresh normal reports; replayed/invalid data does not activate or clear live alerts. Offline/stale handling distinguishes contact from valid measurements.
- Static English dashboard with room selection, four metric cards, chart pointer/touch/keyboard inspection, thresholds, alerts and device status. Decorative Motion control/animation removed; overlapping chart dots simplified without deleting measurements.
- Docker Compose for PostgreSQL 17, Mosquitto and backend; local TLS, generated accounts, persistent volumes and Windows PowerShell 7 initialization/start/stop scripts.
- Local simulation publisher with scenarios, ten identities, bounded RAM queue and acknowledgement matching. This is a server integration helper, not ESP32/Wokwi firmware.
- Unit, browser and integration verification tools, plus focused publisher buffer checks.
- Reviewed [D3 system architecture](role%201/D3_SYSTEM_ARCHITECTURE.md) in `role 1/`, describing the implemented server and pending firmware integration.

### Role 3 — Simulation and firmware

- ESP32-C3 Wokwi firmware implemented under `firmware/` (`platformio.ini`, `wokwi.toml`, `diagram.json`, `include/secrets.h.example`, `src/main.cpp`, `README.md`).
- Wi-Fi (`Wokwi-GUEST`), NTP UTC sync, MQTT over TLS (`host.wokwi.internal:8883`) verified with `ca.crt`, unique `report_id` generation and bounded in-memory queue (`MAX_QUEUE_SIZE = 60`).
- Resilience tests (`high`, `invalid`, `malformed`, `disconnect`, `overflow`, `reboot`) completed and documented in `role 3/ROLE_3_TEST_REPORT.md`.

### Role 4 — Database and documentation

- EF Core model/mapping/migrations for six business tables: devices, measurements, threshold_settings, alert_states, alert_episodes and status_requests.
- Foreign keys, unique report identity, history/cleanup indexes, UTC timestamps and JSONB report/latest/status snapshots.
- Per-device transaction locking, consistent latest/alerts read snapshots and seven-day cleanup that preserves thresholds/latest/active state.
- SQL schema snapshot in `database/schema.sql`; English default-room-name migration.
- Standalone setup/run/test/recovery instructions in README and this implementation/remaining-work summary.
- The [D6 interface specification](role%202/D6_INTERFACE_SPECIFICATION.md) covers MQTT and HTTP. Role 2 review and the Role 5 Postman collection remain pending.
- Detailed role 2 and role 5 guides covering requirements/contracts/integration and independent acceptance/Postman/evidence/presentation. Their publication does not complete those roles' work.
- Reviewed [D5 database design](role%204/D5_DATABASE_DESIGN.md) in `role 4/`, covering the complete schema, migrations, constraints/indexes and persistence behavior.

## Remaining work by role

| Role | Work still needed |
|---|---|
| 1 — Software lead | Integrate role 3 firmware against the real broker/API; resolve defects from independent tests; verify delivery/recovery with actual firmware; update the available D3 after integration; support external reproduction and accepted-version release |
| 2 — Requirements and integration | Follow ROLE_2_IMPLEMENTATION_GUIDE.md; review D6 against the source, maintain the requirements/acceptance matrix, confirm instructor submission requirements and coordinate integration; maintain D1 and finalize D6 |
| 3 — Simulation and firmware | Completed (`firmware/` and `role 3/ROLE_3_TEST_REPORT.md`). Pending: review [D2](role%203/D2_BILL_OF_MATERIALS.md) and deliver D4 if required by the team; support Role 5 independent verification |
| 4 — Database and documentation | Follow the [Role 4 guide](ROLE_4_IMPLEMENTATION_GUIDE.md). Cross-check actual firmware report IDs/timestamps/values against stored records; maintain the available D5, README, STATUS and database/schema.sql after agreed changes; verify backup/restore and setup on a receiving machine; finalize submission-format D3/D5 and handoff material against the accepted version |
| 5 — Testing and presentation | Follow ROLE_5_IMPLEMENTATION_GUIDE.md; independently rerun acceptance/security/fault tests, prepare/run Postman, verify Wokwi end-to-end, record D7/D8 and demo/screenshots/video/slides, run 24-hour/seven-day trials with explicit source and duration, and document external reproduction |

## Files present and future outputs

| Available now | Not implemented or not included |
|---|---|
| Backend/API/dashboard in `backend/Iaq.Api/` | Verified gateway entitlement and final accepted firmware MQTT/TLS sign-off |
| Database mapping/migrations in `backend/Iaq.Api/Persistence/` and `database/schema.sql` | A delivered Postman collection, official screenshots/video/slides and independent test reports |
| MQTT/Compose configuration, initialization/start/stop scripts and SetupTool | Team self-assessment, duration trials and independent rebuild evidence |
| ESP32-C3/Wokwi firmware (`firmware/`), `diagram.json`, `wokwi.toml` and `role 3/ROLE_3_TEST_REPORT.md` | Final D1/D2/D4/D6/D7/D8 submissions and final integrated-version/course-format approval |
| Local publisher and BufferChecks | |
| Unit, browser and integration test source | |
| Role guides and [verification register](VERIFICATION.md) | |
| Reviewed D3 in role 1/ and D5 in role 4/ | |

## Integration and acceptance checklist

- [ ] In week 12, Role 2 coordinates the team self-assessment against [Chapter 5, section 5.4.1](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view). Record evidence and gaps for each criterion, then review the assessment for Exercise 5.3.
- [ ] Role 2 reviews and finalizes the implemented MQTT/HTTP behavior and requirements matrix.
- [x] Role 3 verifies gateway access/licensing and MQTT/TLS connectivity; no gateway entitlement is assumed.
- [ ] The same report_id appears in Wokwi output, database/API and stored acknowledgement; a retry creates no duplicate row.
- [ ] Normal/high/recovery/invalid/boundary cases work for each metric with the actual firmware.
- [ ] Firmware disconnect/reconnect, lost acknowledgements, replay, overflow, reboot and status matching are tested independently.
- [ ] Recovery within the required window is measured. The local publisher's reconnect attempts follow its measurement loop; a 60-second cadence does not establish a 30-second resume target.
- [ ] Role 5 performs independent acceptance and records actual faults/results without treating author self-checks as independent evidence.
- [ ] Role 5 records network loss, server restart, malformed input and a simultaneous load spike on the integrated version.
- [x] A local PostgreSQL restore matched the six business tables and migration history.
- [ ] Roles 1 and 4 verify service health and API results against a restored copy on a separate engine.
- [ ] Role 5 records a continuous 24-hour run without manual restart and identifies the simulated source.
- [ ] Role 5 completes a seven-day trial with delivery rate, longest uninterrupted run and intervention count.
- [ ] Another group follows README and reproduces the accepted system with its own credentials/certificates.
- [ ] Final D1–D8, slides, video and instructor-required simulation/reference BOM/wiring material are assembled in the separate submission package.
