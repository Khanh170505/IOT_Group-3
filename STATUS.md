# Implementation status and remaining work

Updated: 06 December 2026. Scope: simulation-only Indoor Air Quality project. This code publication covers Software lead (role 1) and Database & documentation (role 4). Physical hardware implementation/demo is outside scope. This file describes implemented code and outstanding acceptance separately.

The team's only project repository is **https://github.com/Khanh170505/IOT_Group-3**. Use this file, [README.md](README.md), the guides for [Role 2](ROLE_2_IMPLEMENTATION_GUIDE.md), [Role 3](ROLE_3_IMPLEMENTATION_GUIDE.md) and [Role 5](ROLE_5_IMPLEMENTATION_GUIDE.md), and the source present here. No instruction requires a previous repository or an unavailable project document. Files described as pending below are future outputs, not files that already exist.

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
- The current device MQTT contract and role 3 implementation sequence in [README.md](README.md#device-integration-contract), derived from this repository's source and awaiting role 2's review.
- Detailed role 2 and role 5 guides covering requirements/contracts/integration and independent acceptance/Postman/evidence/presentation. Their publication does not complete those roles' work.

This repository contains code/configuration and five Markdown documents: README.md, STATUS.md and ROLE_2_IMPLEMENTATION_GUIDE.md, ROLE_3_IMPLEMENTATION_GUIDE.md, ROLE_5_IMPLEMENTATION_GUIDE.md. Standalone D1–D8 reports, screenshots, historical execution evidence and the final presentation package are not included. Prepare required submission items as future work. Start integration with README's contract and the existing source; no separate project report is a prerequisite. Role 2 must obtain the official assignment/rubric before final course compliance can be assessed.

## Verification status

Author source-publication checks on 06 December 2026 passed in this repository's checkout: all 24 unit tests; publisher BufferChecks covering overflow, acknowledged/duplicate churn, out-of-order acknowledgements and bounded membership; and SetupTool build with zero warnings/errors. These checks also compiled the backend and publisher. The initial code publication passed a private-credential/token scan. These are observed author results, not independent acceptance or attached execution evidence.

Rerun the corresponding checks using these files present here:

```powershell
dotnet test tests/Iaq.Tests/Iaq.Tests.csproj
dotnet run --project simulator/BufferChecks/BufferChecks.csproj
dotnet build simulator/SetupTool/SetupTool.csproj
```

Service/browser verification source is available in `scripts/verify_integration.py`, `scripts/verify_persistence.py`, `scripts/verify_timing.py`, `tests/browser_smoke.py` and `tests/ui_polish_smoke.py`. Follow README to generate new local results under the ignored `evidence/` directory. This repository does not ship those result files, so this status does not cite unavailable reports as proof. Service, browser and long-duration acceptance need fresh recorded runs on the integrated version.

The code can be rechecked using README's commands. Wokwi firmware/gateway end-to-end operation, independent role 5 acceptance, a 24-hour run, a seven-day trial and reproduction by another group remain unverified.

## Remaining work by role

| Role | Work still needed |
|---|---|
| 1 — Software lead | Integrate role 3 firmware against the real broker/API; resolve defects from independent tests; verify delivery/recovery behavior with the actual firmware; support external reproduction and accepted-version release |
| 2 — Requirements and integration | Follow ROLE_2_IMPLEMENTATION_GUIDE.md; review/finalize README's device contract and HTTP behavior against the source, maintain the requirements/acceptance matrix, confirm instructor submission requirements and coordinate integration; prepare required D1/D6 reports as future outputs |
| 3 — Simulation and firmware | Follow ROLE_3_IMPLEMENTATION_GUIDE.md and README's contract to build the missing ESP32-C3/Wokwi firmware under a proposed firmware/ directory; deliver mock scenarios, diagram.json/wokwi.toml, TLS/gateway setup, UTC synchronization, queue/retry/replay/status behavior and disconnect/overflow/reboot tests; prepare required D2/D4 outputs |
| 4 — Database and documentation | Cross-check actual firmware report IDs/timestamps/values against stored records; maintain README, STATUS and database/schema.sql after agreed changes; verify backup/restore and setup on a receiving machine; prepare required architecture/database reports and handoff material as future outputs |
| 5 — Testing and presentation | Follow ROLE_5_IMPLEMENTATION_GUIDE.md; independently rerun acceptance/security/fault tests, prepare/run Postman, verify Wokwi end-to-end, record D7/D8 and demo/screenshots/video/slides, run 24-hour/seven-day trials with explicit source and duration, and document external reproduction |

## Files present and future outputs

| Available now | Not implemented or not included |
|---|---|
| Backend/API/dashboard in `backend/Iaq.Api/` | ESP32-C3/Wokwi firmware and its build/project configuration |
| Database mapping/migrations in `backend/Iaq.Api/Persistence/` and `database/schema.sql` | Wokwi `diagram.json` and `wokwi.toml` |
| MQTT/Compose configuration, initialization/start/stop scripts and SetupTool | Verified gateway entitlement and accepted firmware MQTT/TLS integration |
| Local publisher and BufferChecks | Firmware recovery/queue/status acceptance |
| Unit, browser and integration test source | A delivered Postman collection, official screenshots/video/slides and independent test reports |
| README setup/operations instructions and device contract; this status; detailed guides for roles 2/3/5 | Standalone course D1–D8 reports, official rubric and completed duration/reproduction evidence |

D1–D8 name future course outputs: D1 requirements, D2 BOM/component choices, D3 architecture, D4 simulation/wiring, D5 database design, D6 interfaces/Postman, D7 screenshots/demo and D8 actual faults/lessons. Existing source, README and role guides supply implementation inputs; they do not mean the reports or acceptance are finished. Role 2 confirms the instructor's exact required format. Keep all five Markdown documents consistent; course reports and generated evidence remain separate from this source publication.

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
