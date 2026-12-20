# Implementation status and remaining work

Updated 20 December 2026 by Role 1. The [combined release candidate](RELEASE.md) passed the [Phase 7 developer checks](VERIFICATION.md#phase-7-combined-release-check-20-december-2026). Independent acceptance is pending.

The lecturer accepted simulator-only delivery, as confirmed by the Software Lead. Physical hardware and sensor validation are out of scope. See [D1 v1.2](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md) for requirements and [README](README.md) for setup.

See the [submission index](Deliverable%20Submissions/README.md) for current owners and remaining evidence.

## Verification status

[Local verification](VERIFICATION.md) records the 17 December developer runs and the Phase 6 rehearsal. The 19 December status entry claimed Wokwi connectivity and six passing scenarios. The cited report at `cf5a9f6` was empty. Those claims cannot establish acceptance. Phase 6 built the revised firmware, exercised its logic in a host fixture and passed eight integration and nine browser checks. Phase 5 verified application reads and an isolated write on a restored copy on the same Docker engine. See the [release runbook](RELEASE.md).

Role 1 later [verified Wokwi through the private gateway](VERIFICATION.md#combined-handoff). All 82 first-boot reports matched authenticated history. Both [publisher trials](VERIFICATION.md#combined-handoff) stopped after about 34 minutes. Neither duration was verified.

**Pending.** Independent Role 5 verification, adverse scenarios on the final integrated system, separate-engine recovery, the 24-hour run, the seven-day trial and another team's rebuild remain open. See the [acceptance checklist](#integration-and-acceptance-checklist).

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
- Reviewed [D3 system architecture](Deliverable%20Submissions/D3_SYSTEM_ARCHITECTURE%20By%20role%201.md) in `Deliverable Submissions/`, describing the implemented server and the simulated device path.

### Role 3 — Simulation and firmware

- ESP32-C3 Wokwi firmware implemented under `firmware/` (`platformio.ini`, `wokwi.toml`, `diagram.json`, `include/secrets.h.example`, `src/main.cpp`, `README.md`).
- Wi-Fi (`Wokwi-GUEST`), NTP UTC sync, MQTT over TLS (`host.wokwi.internal:8883`) configured with `ca.crt`, unique `report_id` generation and bounded in-memory queue (`MAX_QUEUE_SIZE = 60`).
- See the verification register for device coverage and the live gateway trace.

### Role 4 — Database and documentation

- EF Core model/mapping/migrations for six business tables: devices, measurements, threshold_settings, alert_states, alert_episodes and status_requests.
- Foreign keys, unique report identity, history/cleanup indexes, UTC timestamps and JSONB report/latest/status snapshots.
- Per-device transaction locking, consistent latest/alerts read snapshots and seven-day cleanup that preserves thresholds/latest/active state.
- SQL schema snapshot in `database/schema.sql`; English default-room-name migration.
- Standalone setup/run/test/recovery instructions in README and this implementation/remaining-work summary.
- The [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) covers MQTT and HTTP. Role 5 owns the final contract and Postman collection.
- Detailed role 2 and role 5 guides covering requirements/contracts/integration and independent acceptance/Postman/evidence/presentation. Their publication does not complete those roles' work.
- Reviewed [D5 database design](Deliverable%20Submissions/D5_DATABASE_DESIGN%20By%20role%204.md) in `Deliverable Submissions/`, covering the complete schema, migrations, constraints/indexes and persistence behavior.

## Remaining work by role

| Role | Work still needed |
|---|---|
| 1 — Software lead | Retest the combined release, resolve independent test findings and support external reproduction |
| 2 — Requirements and integration | D1 v1.2 is the baseline. Review is optional. Help resolve requirement changes and locate the course security checklist. |
| 3 — Simulation and firmware | D2 and D4 are present. Support independent Wokwi verification if needed. |
| 4 — Database and documentation | Follow the [Role 4 guide](ROLE_4_IMPLEMENTATION_GUIDE.md). Cross-check actual firmware report IDs/timestamps/values against stored records; maintain the available D5, README, STATUS and database/schema.sql after agreed changes; verify backup/restore and setup on a receiving machine; finalize submission-format D3/D5 and handoff material against the accepted version |
| 5 — Testing and presentation | Follow ROLE_5_IMPLEMENTATION_GUIDE.md; finalize D6, independently rerun acceptance/security/fault tests, prepare/run Postman, verify Wokwi end-to-end, record D7/D8 and demo/screenshots/video/slides, run 24-hour/seven-day trials with explicit source and duration, and document external reproduction |

## Files present and future outputs

| Available now | Not implemented or not included |
|---|---|
| Backend/API/dashboard in `backend/Iaq.Api/` | Verified gateway entitlement and final accepted firmware MQTT/TLS sign-off |
| Database mapping/migrations in `backend/Iaq.Api/Persistence/` and `database/schema.sql` | A delivered Postman collection, official screenshots/video/slides and independent test reports |
| MQTT/Compose configuration, initialization/start/stop scripts and SetupTool | Team self-assessment, duration trials and independent rebuild evidence |
| ESP32-C3/Wokwi firmware (`firmware/`), `diagram.json`, `wokwi.toml` and the firmware setup guide | D6 collection and results, D7, D8 and final course-format approval |
| Local publisher and BufferChecks | |
| Unit, browser and integration test source | |
| Role guides and [verification register](VERIFICATION.md) | |
| Reviewed D3 and D5 in Deliverable Submissions/ | |

## Integration and acceptance checklist

- [ ] In week 12, Role 2 coordinates the team self-assessment against [Chapter 5, section 5.4.1](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view). Record evidence and gaps for each criterion, then review the assessment for Exercise 5.3.
- [ ] Role 5 confirms D6 against the implemented API and MQTT behaviour and records independent matrix results.
- [ ] Role 3 verifies gateway access/licensing and MQTT/TLS connectivity; no gateway entitlement is assumed.
- [x] The same report_id appears in Wokwi output, database/API and stored acknowledgement; a retry creates no duplicate row.
- [ ] Normal/high/recovery/invalid/boundary cases work for each metric with the actual firmware.
- [ ] Firmware disconnect/reconnect, lost acknowledgements, replay, overflow, reboot and status matching are tested independently.
- [x] Wokwi delivery resumed in 3.546 seconds on the combined build against the 30-second limit. The local publisher's reconnect attempts follow its measurement loop; a 60-second cadence does not establish a 30-second resume target.
- [ ] Role 5 performs independent acceptance and records actual faults/results without treating author self-checks as independent evidence.
- [ ] Role 5 records network loss, server restart, malformed input and a simultaneous load spike on the integrated version.
- [x] A local PostgreSQL restore matched the six business tables and migration history.
- [ ] Roles 1 and 4 verify service health and API results against a restored copy on a separate engine.
- [ ] Verify local delivery, storage and dashboard updates with internet disconnected and local connectivity intact.
- [ ] Role 5 records a continuous 24-hour run without manual restart and identifies the simulated source.
- [ ] Role 5 completes a seven-day trial with delivery rate, longest uninterrupted run and intervention count.
- [ ] Another group follows README and reproduces the accepted system with its own credentials/certificates.
- [ ] Final D1–D8, slides, video and instructor-required simulation/reference BOM/wiring material are assembled in the separate submission package.