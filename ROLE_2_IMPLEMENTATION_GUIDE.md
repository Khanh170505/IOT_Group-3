# Role 2 guide: requirements, contracts and integration

Updated on 17 December 2026. Audience: the teammate responsible for Requirements and Integration. Use English for shared project documents.

Use this guide to agree what the team must deliver, check the implemented interfaces, organize integration and prepare the requirements/contract outputs. This guide assigns work. It does not mark requirements as approved or tests as passed.

## What to do first

Compare [D1](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md) with [D6](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md). Review the [local results](VERIFICATION.md) with Role 5 and assign each missing check. The first Wokwi trace is available in the verification register. Role 5 now owns final D6, D7 and D8. D1 review is optional unless a requirement changes.

## What you must deliver

- [ ] Reviewed D1 and D6 with agreed changes and version history.
- [ ] A matrix linking each requirement to a test, owner, outcome and evidence.
- [ ] Integration decisions, open issues and the team self-assessment for the submission revision.

## 1. Use the current repository as your project input

The team's only project repository is [IOT_Group-3](https://github.com/Khanh170505/IOT_Group-3). Start with these existing files:

| File | Use |
|---|---|
| [README.md](README.md) | Setup and server operation |
| [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) | MQTT and HTTP contract |
| [STATUS.md](STATUS.md) | Existing implementation, owners and open acceptance |
| [Role 3 guide](ROLE_3_IMPLEMENTATION_GUIDE.md) | Firmware/Wokwi responsibilities, message examples and handoff |
| [Role 5 guide](ROLE_5_IMPLEMENTATION_GUIDE.md) | Independent tests, Postman, evidence and demo preparation |
| [D3 system architecture](Deliverable%20Submissions/D3_SYSTEM_ARCHITECTURE%20By%20role%201.md) | Implemented architecture, deployment and pending firmware integration |
| [D5 database design](Deliverable%20Submissions/D5_DATABASE_DESIGN%20By%20role%204.md) | Actual schema, transactions, constraints and retention |
| [Program.cs](backend/Iaq.Api/Program.cs) | Authentication, sessions, CSRF, rate limiting and health |
| [DeviceEndpoints.cs](backend/Iaq.Api/Services/DeviceEndpoints.cs) | Implemented API routes and response behavior |
| [Telemetry.cs](backend/Iaq.Api/Domain/Telemetry.cs) | Payload validation, defaults, freshness and comparisons |
| [Ingestion.cs](backend/Iaq.Api/Services/Ingestion.cs) | Transactions, duplicates, latest, alerts and status matching |
| [IaqDb.cs](backend/Iaq.Api/Persistence/IaqDb.cs) | Actual database mapping and device registration |

Use the [D1 requirements](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md) for project requirements and [Chapter 5, section 5.4.1](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view) for grading criteria. Coordinate the week 12 team self-assessment. Record evidence and gaps for each criterion in the existing team records. Review the results with the team for Exercise 5.3.

## 2. Define your responsibility boundaries

Own the requirements baseline, MQTT/HTTP agreement and integration checkpoints. Keep the decisions consistent across roles:

| Role | Responsibility in the integration |
|---|---|
| 1 | Implements server/API/dashboard behavior and integrates the accepted firmware |
| 2 | Defines/reviews requirements and contracts, resolves ambiguities and coordinates acceptance |
| 3 | Implements firmware, Wokwi configuration, device scenarios and transport recovery |
| 4 | Maintains database schema/migrations, persistence checks and shared documentation |
| 5 | Builds/runs independent acceptance and Postman, records evidence and prepares presentation |

Ask the relevant owner for a reproducible result. A teammate's statement that code is finished does not close an acceptance condition. Do not assign all firmware, storage and acceptance work to Role 1.

## 3. Milestone A: establish the scope

The Software Lead confirmed lecturer approval of simulator-only delivery. Apply these boundaries:

- The delivered device is simulated. Physical purchase, assembly and real-hardware demonstrations are outside scope.
- Temperature, humidity, estimated eCO2 and ENS160 AQI 1–5 come from a mock reading provider.
- MQTT broker, backend, PostgreSQL, authentication and dashboard run as real services.
- The primary firmware path is ESP32-C3 in Wokwi. The C# publisher is a server test helper and fallback labeled `local-publisher`.
- Source labels distinguish Wokwi firmware from the local helper. Neither establishes real sensor accuracy, calibration or electrical correctness.
- Fan control, email alerts, predictive AI and a separate mobile app are not implemented scope.

Confirm the instructor's submission rules with the team. Use [D2](Deliverable%20Submissions/D2_BILL_OF_MATERIALS%20By%20role%203.md) for reference costs and D4 for actual simulated connections. Do not turn a required reference diagram into a requirement to buy hardware.

List unresolved questions with an owner and next action. Example: whether the available Wokwi account can use the required local gateway. Do not mark that question resolved until connectivity is demonstrated.

## 4. Build a requirements and acceptance matrix

Create a working matrix in an agreed issue, spreadsheet or submission workspace. These are new working outputs, not files already shipped here. Use this structure:

| Field | What to write |
|---|---|
| Working ID | A stable team ID, such as R2-REQ-01 |
| Course reference | Chapter 5 section and criterion name, where applicable. Keep D1 requirement IDs in the project mapping. |
| Requirement | One measurable statement |
| Implementation | Existing source path or future owner/output |
| Source/scope | Wokwi, local-publisher, server or documentation |
| Acceptance | Preconditions, input, expected result and timing boundary |
| Test IDs | Role 5 cases covering the requirement |
| Owner | Person who supplies/fixes the implementation |
| Result | Not run, pass, fail or blocked |
| Evidence/revision | Actual result location and tested commit |

Use D1 IDs for requirements. Keep the R2 IDs as local cross-references. Pair each row with the [Role 5 cases](ROLE_5_IMPLEMENTATION_GUIDE.md#8-create-a-requirement-linked-test-matrix). Check AT10.1 separately for local operation during internet loss.

| Working ID | D1 mapping | Requirement to review | Owner/test source |
|---|---|---|---|
| R2-REQ-01 | FR1, FR2, OR1, OR10 | Report all four metrics with explicit units, UTC time and simulation source | 1/3; MQTT, API and UI |
| R2-REQ-02 | FR3, OR7 | Store each device/report identity once and acknowledge after commit | 1/4; duplicate/fault tests |
| R2-REQ-03 | FR4, OR8 | Show latest valid data without rollback by older history | 1/4; replay/latest tests |
| R2-REQ-04 | FR5, OR2, OR3 | Activate/clear alerts using two fresh breach/normal reports | 1; per-metric tests |
| R2-REQ-05 | FR6, OR4 | Save editable server thresholds and confirm saved values | 1/4; API/UI tests |
| R2-REQ-06 | FR4, NFR5 | Retrieve bounded/paginated history with stable ordering | 1/4; history tests |
| R2-REQ-07 | OR9 | Request status with matching UUID and a 15-second reply window | 1/3; status tests |
| R2-REQ-08 | FR4, OR5 | Separate device contact age from valid-measurement age; use a 180-second cutoff | 1; timed offline/stale tests |
| R2-REQ-09 | FR1, NFR2, OR6 | Maintain a fixed 60-second sample schedule and at most 60 pending RAM reports | 3; firmware cadence/overflow tests |
| R2-REQ-10 | FR2, NFR2, OR8 | Retry original reports and resume delivery within the agreed 30-second target | 3; actual firmware recovery test |
| R2-REQ-11 | NFR5 | Retain seven-day measurement history while preserving current state/settings | 1/4; retention fixtures and duration evidence |
| R2-REQ-12 | NFR3, OR11 | Restrict operator API access and device topic access with verified TLS | 1/3; auth/CSRF/ACL/TLS tests |
| R2-REQ-13 | NFR4 | Distinguish ten device identities without data/threshold mixing | 1/3; multi-identity tests |
| R2-REQ-14 | NFR1 | Meet the five-second ingress-to-visible-display target under stated conditions | 1; measured browser tests |
| R2-REQ-15 | AT10.2 to AT10.4 | Complete planned 24-hour/seven-day trials and external reproduction | 1/3/4/5; actual duration/setup runs |

Check this list against D1, Chapter 5 and any later lecturer instructions. Record conflicts and agree on a resolution with the team before changing requirements or tests.

## 5. Review the numeric rules before approving examples

Check [Telemetry.cs](backend/Iaq.Api/Domain/Telemetry.cs), [StrictUtcConverter.cs](backend/Iaq.Api/Domain/StrictUtcConverter.cs), [Streak.cs](backend/Iaq.Api/Domain/Streak.cs) and [Entities.cs](backend/Iaq.Api/Persistence/Entities.cs).

| Item | Current implementation |
|---|---|
| Sensor-value validation | Temperature -40..85; humidity 0..100; eCO2 integer 400..65000; AQI integer 1..5 |
| Default normal limits | Temperature 18..30 C; humidity 30..70 percent RH; eCO2 <=1000 ppm; AQI <=3 |
| Threshold validation | Finite values; lower < upper within the metric range; eCO2 threshold 400..65000; AQI threshold 1..5 |
| UTC syntax | ISO 8601 with `T` and explicit `Z` or `+00:00`; no timezone-free/local-offset timestamps |
| Future skew | At most five seconds at server ingress |
| Fresh report | Valid, not replayed, newer than latest valid, age <=90 seconds |
| Alert transition | Two consecutive fresh breaches activate; two fresh normal reports clear |
| Invalid/nonfresh newly stored data | Reset pending counts; preserve an active alert |
| Exact duplicate | No alert streak change |
| Changed threshold | Reset pending counts for changed metrics; preserve active alert until normal evidence clears it |
| Offline/stale | Contact/valid-measurement age respectively >=180 seconds, or no corresponding timestamp |
| Status acceptance | Matching known unanswered command/device, received less than 15 seconds after request creation |
| History API | Up to seven-day range; page >=1; pageSize 1..500; default pageSize 100 |

Normal boundaries are inclusive. Use values just inside, exactly on and just outside each limit in acceptance examples. A replayed report with a newer original measurement time can update latest; it still cannot drive live alert streaks.

## 6. Milestone B: review the MQTT agreement

Use [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) and the actual source as the starting point. Confirm these decisions with Roles 1/3/4:

1. Devices are registered as `room-01` through `room-10`.
2. Each device uses its own MQTT account and exact telemetry/ack/command/status topics.
3. Topic identity, body identity and authenticated topic permissions agree.
4. All ten telemetry fields are required, exact snake_case, with no extra fields or quoted numbers.
5. Firmware uses `source=wokwi`; the C# helper uses `source=local-publisher`.
6. All publications use `retain=false`. The broker rejects retained publishing.
7. Backend publications use QoS 1. Record the selected firmware library's actual QoS and packet capacity.
8. Payloads fit the 16 KiB ingestion limit, 20 KiB broker packet limit and the smaller firmware buffer if applicable.
9. Stored ack is an application message sent after commit, not a broker PUBACK.
10. Retries preserve the ID, original timestamp, values, validity and source; only replay metadata can change.
11. Identical duplicates receive another stored ack; conflicting immutable content receives no stored ack.
12. The firmware removes only the acknowledged pending ID, including out-of-order acks.
13. The queue holds 60 unique unacked reports in RAM, drops the oldest on overflow and resets on reboot.
14. Reconnection/retry processing does not block the 60-second sampling schedule or status callbacks.

The broker uses the authenticated username as the effective client ID. Coordinate device allocation so no helper and firmware compete for the same account.

Send agreed corrections to Role 5 for D6. Have Role 3 identify a firmware change and Role 1/4 identify a server/database change when the contract changes. Do not create a second incompatible payload format in a report.

## 7. Document MQTT success and rejection examples

Use the four payload examples in D6. Do not hardcode a dated example as a fresh report. Add acceptance cases for these outcomes:

| Input | Required result |
|---|---|
| New valid current report | One row; stored ack after commit; latest and eligible alerts update |
| Valid structure with `valid=false` | Row and stored ack; latest unchanged; active alerts preserved |
| Identical retry, including changed `replayed` | One existing row; `duplicate=true`; original storage time |
| Same ID with different immutable data | Original row unchanged; no ack for conflict |
| Missing/extra field, wrong type/case, out-of-range or invalid UTC | No stored measurement or stored ack |
| Old/replayed valid report | Historical storage; latest never regresses; no live streak advancement |
| Accepted status reply | First matching pending UUID/device reply stored before expiry |
| Unknown/expired/wrong-device status reply | No replacement of the pending request's accepted reply |

Contact and measurement freshness are separate. An identified malformed telemetry/status message can update contact without updating latest. Write offline tests around actual contact silence.

## 8. Review every HTTP route

Check [Program.cs](backend/Iaq.Api/Program.cs) and [DeviceEndpoints.cs](backend/Iaq.Api/Services/DeviceEndpoints.cs). Write method, path, authentication, body/query, success, validation failure and dependency failure for each route.

| Route | Current success behavior |
|---|---|
| `GET /healthz` | Public dependency probe; normal probe success returns status/database/mqtt |
| `GET /api/session` | Public authenticated flag, username and CSRF token |
| `POST /api/login` | Username/password body; valid CSRF; HTTP 200 with authenticated=true and cookie |
| `POST /api/logout` | Authenticated plus CSRF; HTTP 200 with authenticated=false |
| `GET /api/devices` | Authenticated device array with contact/source/offline/stale |
| `GET /api/devices/{id}/latest` | Latest snapshot, current alerts and last status |
| `GET /api/devices/{id}/history` | Items, page, page_size and total |
| `GET /api/devices/{id}/alerts` | Active alerts and bounded history |
| `GET /api/devices/{id}/settings` | The six threshold fields |
| `PUT /api/devices/{id}/settings` | Save and return the validated six-field object |
| `POST /api/devices/{id}/status` | HTTP 202 with command_id, pending state and requested_at when published |
| `GET /api/devices/{id}/status/{commandId}` | Pending/replied/timeout, request/reply times and reply payload |

Document these details, not only the route names:

- Cookie authentication uses `iaq.session`; a bearer token is not implemented.
- `GET /api/session` establishes the CSRF cookie/token pair. State-changing requests, including login/logout, use `X-CSRF-TOKEN`.
- Refresh the token after login/logout. Keep hostnames consistent so the cookie jar matches.
- Protected GET requests without a session return JSON 401. A mutation missing CSRF can return 403 before other checks.
- Login permits five requests per one-minute rate-limit window per remote IP. The excess response is 429. Record request times across window boundaries.
- Invalid request structure/settings/history can return 400; unknown device/command returns 404 under the appropriate authenticated conditions.
- Backend/dependency failures can return 503 with an error object. Do not promise the same health payload if an exception reaches the global error handler.
- History uses an inclusive start and exclusive end, ordered by measurement time then stable ID. Default range is the last 24 hours relative to `to`.
- Current JSON names are snake_case, but history query parameter `pageSize` is camelCase. Do not substitute `page_size` in the query.
- Alert history returns at most 500 recent episodes. Limits and pagination do not establish tested throughput.

Document error precedence from actual tests. Do not claim every unauthenticated mutation must return 401 if it also fails the CSRF guard.

## 9. Review persistence meanings with Role 4

Use [IaqDb.cs](backend/Iaq.Api/Persistence/IaqDb.cs), [Ingestion.cs](backend/Iaq.Api/Services/Ingestion.cs), [Retention.cs](backend/Iaq.Api/Services/Retention.cs) and [schema.sql](database/schema.sql).

Agree the following before accepting the database behavior:

- Report identity is unique within a device, not globally by report ID alone.
- The database stores measurement/receipt/storage times separately in UTC.
- The original immutable JSON supports exact retry comparison despite timestamp precision differences.
- A transaction locks the device and stores the measurement and alert changes together.
- A failed commit must not produce a stored acknowledgement.
- Latest/alerts multi-query responses use a consistent snapshot.
- Hourly cleanup removes measurements older than seven days by measured_at, closed alerts by closed_at and requests by requested_at.
- Latest snapshots, thresholds and current active state remain separate from expiring history.

A cleanup fixture with an eight-day-old timestamp is not an eight-day runtime trial. A single retry test does not prove firmware recovery performance.

## 10. Establish an integration board

Agree names and dates with the team. Do not infer them from role numbers. Record each task's owner, output, dependency, acceptance condition and current blocker.

Use a device allocation table. The existing scripts use these identities:

| Activity | Identities affected |
|---|---|
| Main integration script | room-09 and all ten identities in its multi-device group |
| Persistence script | room-06, cross-device room-07 checks and retained-message room-10 checks |
| Real timing script | room-08 |
| Functional browser script | room-09 |
| Static UI browser script | room-03 |
| First Wokwi integration | Agree a separate available identity, normally room-01 outside script runs |

Run service/fault/browser/timing scripts sequentially. A unique device alone does not isolate a test that stops a shared service. Reserve a dedicated test window and restore normal service state afterward.

## 11. Run checkpoints with visible exit criteria

| Checkpoint | Owners | Exit condition |
|---|---|---|
| A. Environment | 1/4, then each receiver | README setup works with locally generated secrets and healthy services |
| B. Interface review | 2 with 1/3/4 | Message/API rules and negative examples agree with the source |
| C. First firmware report | 1/3/4, observed by 5 | Same report ID in firmware, stored ack, database and API/UI |
| D. Features | 1/3/4/5 | Metrics, alerts, settings, history and status pass agreed cases |
| E. Recovery/security | 1/3/5 | Recorded retry/replay/overflow/reboot/ACL/TLS/fault results |
| F. Final acceptance | All, independent testing by 5 | Requirement matrix, actual duration results, reproduction and submission checklist reviewed |

For checkpoint E, assign separate evidence for network loss, server restart, malformed input and simultaneous load. For F, review the 24-hour stability record, seven-day trial log and another team's unaided rebuild separately. A local author result cannot close independent acceptance.

If gateway access is blocked, mark checkpoint C blocked. Continue server tests with the local publisher and keep their scope explicit. Do not replace a required Wokwi proof without an agreed scope decision.

## 12. Track risks with owners and actions

Start with these project-specific risks and revise them based on evidence:

| Risk | Owner/action to agree |
|---|---|
| Wokwi gateway/account access unavailable | 3 verifies access early; 2 coordinates a documented scope decision if needed |
| Firmware cannot validate local TLS or UTC | 3 isolates clock/CA/hostname failures with 1 |
| Concurrent clients displace the same device account | 2 reserves identities and test windows |
| Recovery retry waits for the next 60-second sample | 3 implements independent scheduling; 5 measures actual recovery |
| Mac/Linux permission or architecture failure | 1/4 test that environment before claiming support |
| Duration trial cannot finish before submission | 2/5 schedule early and report the actual completed duration |
| Security checklist still needed | Role 2 obtains section 4.5.5 and confirms the security evidence required for handover. |
| Secret or private key included in an export | Each owner reviews staged/exported data; 4 coordinates safe handoff |

Give each risk a status, impact, next action and review date. Do not describe an untested workaround as a mitigation already completed.

## 13. Manage contract and scope changes

For every change, record the old rule, new rule, reason, affected code/docs/tests and who agreed. Assign a requirement/contract version and date.

Use this sequence:

1. Identify the conflict using a concrete input and observed output.
2. Check the relevant D1 requirement and any applicable course criterion.
3. Agree the intended behavior with the owners.
4. Update D6 and the acceptance matrix.
5. Have owners change code only if needed.
6. Have Role 5 rerun the affected cases and regressions.
7. Update STATUS only when the matching result exists.

Keep unresolved decisions visible. A document edit does not make a timing/security requirement pass.

## 14. Maintain D1 and D6

Maintain the [D1 requirements](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md) and review the [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md). Confirm the submission format with the lecturer.

For D1, include scope, actors, source boundaries, measurable functional/nonfunctional requirements, assumptions, exclusions and the requirement-to-test matrix. Distinguish desired behavior from accepted implementation.

When reviewing D6, check MQTT topics/permissions, all message fields/types/examples, source/UTC/replay rules, duplicate/ack semantics, actual QoS, HTTP paths/bodies/responses/errors, cookie/CSRF flow and version history. Role 5 owns the final contract, runnable Postman collection and results. Offer a requirements review if needed.

Keep these repository guides current. Store submission-format reports in the agreed submission workspace unless the team explicitly adds them to Git. Do not link an unavailable project report as required reading.

## 15. Hand over concrete inputs to the other roles

| Recipient | What you provide |
|---|---|
| 1 | Agreed API/business behavior, unresolved ambiguities and acceptance cases |
| 3 | Assigned device, reviewed MQTT contract, gateway decision, timing and queue expectations |
| 4 | Identity/time/transaction/retention requirements and document versions |
| 5 | Requirements matrix, expected outputs/error precedence, scenarios and acceptance thresholds |
| Entire team | Named owners, target dates, integration checkpoints, risks and change log |

Do not send the whole `.secrets/` directory. A receiving machine normally generates its own configuration. A shared-server firmware user needs only its device account, public CA and a verified network route.

## 16. Completion checklist

- [ ] The team reviewed each grading criterion, recorded evidence and gaps, and updated the [acceptance checklist](STATUS.md#integration-and-acceptance-checklist).
- [x] The lecturer approved simulator-only delivery. Physical hardware is reference material.
- [ ] Each requirement maps to an owner, actual implementation or pending output, and an acceptance case.
- [ ] The D6 contract is reviewed against the source with Roles 1/3/4.
- [ ] Defaults, ranges, UTC, freshness, alert boundaries and error precedence are unambiguous.
- [ ] Wokwi/gateway access has an observed result rather than an assumption.
- [ ] Device identities and shared-service test windows are assigned.
- [ ] The first firmware report matches across serial, database, ack and API/UI.
- [ ] Risks, changes and failed/blocked tests have owners and next actions.
- [ ] Role 5's Postman collection matches D6 and contains no real credentials.
- [ ] Duration/recovery/reproduction claims match actual recorded results.
- [ ] D1/D6 and the final coverage review preserve every open requirement.
- [ ] All project links use this repository and reference existing files or clearly labeled future outputs.

No requirement or acceptance result becomes complete merely because this guide has been delivered.
