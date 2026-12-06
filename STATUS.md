# Implementation status and remaining work

Updated: 06 December 2026. Scope: simulation-only Indoor Air Quality project. This code publication covers Software lead (role 1) and Database & documentation (role 4). Physical hardware implementation/demo is outside scope. This file describes implemented code and outstanding acceptance separately.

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

### Role 4 — Database and documentation

- EF Core model/mapping/migrations for six business tables: devices, measurements, threshold_settings, alert_states, alert_episodes and status_requests.
- Foreign keys, unique report identity, history/cleanup indexes, UTC timestamps and JSONB report/latest/status snapshots.
- Per-device transaction locking, consistent latest/alerts read snapshots and seven-day cleanup that preserves thresholds/latest/active state.
- SQL schema snapshot in `database/schema.sql`; English default-room-name migration.
- Standalone setup/run/test/recovery instructions in README and this implementation/remaining-work summary.

Full D3/D5 documents, original role briefs, the MQTT/HTTP proposal, handoff reports, references and historical evidence were produced in the earlier full project delivery. They are intentionally absent from this code-only repository; this publication is not a complete D1–D8 submission package.

## Verification status

Earlier author runs on 04 December 2026 recorded 24 passing unit tests, eight integration groups, five persistence/broker groups, seven functional browser groups and five static UI groups. Separate checks covered real elapsed reporting/offline behavior and chart marker spacing. Historical reports/screenshots are not included here; these numbers are prior observations, not a fresh independent acceptance result for this publication.

Fresh source-publication checks on 06 December 2026 passed in the separate code-only checkout: all 24 unit tests; publisher BufferChecks covering overflow, acknowledged/duplicate churn, out-of-order acknowledgements and bounded membership; and SetupTool build with zero warnings/errors. These checks also compiled the backend and publisher. The selected files matched the original source (apart from line-ending normalization), passed a private-credential/token scan, and contained exactly README.md and STATUS.md as Markdown files. No running-service, browser or long-duration tests were repeated for this publication.

The code can be rechecked using README's commands. Wokwi firmware/gateway end-to-end operation, independent role 5 acceptance, a 24-hour run, a seven-day trial and reproduction by another group remain unverified.

## Remaining work by role

| Role | Work still needed |
|---|---|
| 1 — Software lead | Integrate role 3 firmware against the real broker/API; resolve defects from independent tests; verify delivery/recovery behavior with the actual firmware; support external reproduction and accepted-version release |
| 2 — Requirements and integration | Finalize D1/D6 and the MQTT/HTTP contract, align all deliverables with simulation-only scope, confirm instructor submission requirements, and coordinate integration/acceptance |
| 3 — Simulation and firmware | Deliver ESP32-C3/Wokwi firmware, mock sensor scenarios, diagram.json/wokwi.toml, TLS/gateway configuration, UTC synchronization, queue/retry/replay/status behavior and simulated disconnect/overflow/reboot tests; complete D2/D4 as required |
| 4 — Database and documentation | Cross-check actual firmware report IDs/timestamps/values against stored records; update the full D3/D5 and handoff material after integration; verify backup/restore and setup on a receiving machine; assemble the final documentation outside this code-only repository |
| 5 — Testing and presentation | Independently rerun acceptance/security/fault tests, prepare/run Postman, verify Wokwi end-to-end, record D7/D8 and demo/screenshots/video/slides, run 24-hour/seven-day trials with explicit source and duration, and document external reproduction |

## Integration and acceptance checklist

- [ ] Role 2 reviews and finalizes the implemented MQTT/HTTP behavior and requirements matrix.
- [ ] Role 3 verifies gateway access/licensing and MQTT/TLS connectivity; no gateway entitlement is assumed.
- [ ] The same report_id appears in Wokwi output, database/API and stored acknowledgement; a retry creates no duplicate row.
- [ ] Normal/high/recovery/invalid/boundary cases work for each metric with the actual firmware.
- [ ] Firmware disconnect/reconnect, lost acknowledgements, replay, overflow, reboot and status matching are tested independently.
- [ ] Recovery within the required window is measured. The local publisher's reconnect attempts follow its measurement loop; a 60-second cadence does not establish a 30-second resume target.
- [ ] Role 5 performs independent acceptance and records actual faults/results without treating author self-checks as independent evidence.
- [ ] A 24-hour run and seven-day trial are completed, distinguishing local-publisher results from Wokwi results.
- [ ] Another group follows README and reproduces the accepted system with its own credentials/certificates.
- [ ] Final D1–D8, slides, video and instructor-required simulation/reference BOM/wiring material are assembled in the separate submission package.

Do not mark physical sensor accuracy, calibration, electrical wiring tests or real-hardware operation as completed: this project uses simulated device data.
