# Role 5 guide: independent testing and presentation

Updated on 17 December 2026. Audience: the teammate responsible for Testing and Presentation. Use English in shared test records and submission material.

Use this guide to prepare acceptance cases, run the existing checks, build the Postman collection, test the actual Wokwi firmware and produce evidence, D7/D8 and the demo. This is a procedure. It does not claim that you have run or passed any test.

## What to do first

Reserve the isolated deployment. Read the [verification register](VERIFICATION.md) and independently repeat the source, integration, persistence, browser and timing checks in section 6. Record your revision and results separately. Start the Postman collection using [D6](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) now. Repeat the [live Wokwi checks](role%201/PHASE_4B_LIVE.md#prepare-a-fresh-checkout) yourself. Follow the [submission index](Deliverable%20Submissions/README.md) for final ownership and evidence.

## What you must deliver

- [ ] Test matrix with evidence for each D1 check, including the four adverse scenarios and both duration trials.
- [ ] Runnable Postman collection, placeholder environment and instructions reviewed against D6.
- [ ] D7 screenshots and demo script, D8 fault log and lessons, slides and backup video.
- [ ] Another team's rebuild result for the package assembled with [Role 4](ROLE_4_IMPLEMENTATION_GUIDE.md).

## 1. Read the inputs that exist

Use [IOT_Group-3](https://github.com/Khanh170505/IOT_Group-3) as the only project repository.

| Input | Purpose |
|---|---|
| [README.md](README.md) | Environment setup and commands |
| [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) | MQTT and HTTP requests, responses and errors |
| [STATUS.md](STATUS.md) | Implemented code and open acceptance |
| [Role 2 guide](ROLE_2_IMPLEMENTATION_GUIDE.md) | Requirements/contract review and integration ownership |
| [Role 3 guide](ROLE_3_IMPLEMENTATION_GUIDE.md) | Firmware milestones, fault controls and expected handoff |
| [D3 system architecture](Deliverable%20Submissions/D3_SYSTEM_ARCHITECTURE%20By%20role%201.md) | Components, deployment, security and source boundaries |
| [D5 database design](Deliverable%20Submissions/D5_DATABASE_DESIGN%20By%20role%204.md) | Full field dictionary, constraints/indexes, transactions and retention expectations |
| [Unit test project](tests/Iaq.Tests/Iaq.Tests.csproj) | Existing source-level checks |
| [Integration script](scripts/verify_integration.py) | Real HTTPS/MQTT/database checks using test devices |
| [Persistence script](scripts/verify_persistence.py) | Schema, cleanup fixtures, database loss, ACL and retained-publication checks |
| [Timing script](scripts/verify_timing.py) | Real elapsed offline/stale observation |
| [Functional browser script](tests/browser_smoke.py) | Current data, history, settings, status, display latency and mobile checks |
| [Static UI script](tests/ui_polish_smoke.py) | Artwork/chart/responsive behavior and a browser-boundary failure fixture |

Use the [D1 requirements](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md) and the requirements matrix reviewed by Role 2 to map each test to its acceptance check. For the team self-assessment, use the testing criterion in [Chapter 5, section 5.4.1](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view). Link the test plan, automated results, four adverse scenarios and trial log. Flag missing evidence.

Firmware, Wokwi project files, a Postman collection and independent acceptance reports are future outputs. Do not treat them as existing files to download.

## 2. Define what your acceptance proves

Run acceptance yourself against an identified revision. Record the tester, environment, source, command/input and result. Repeating author-written tests is useful independent execution, but you must still inspect their assertions and coverage.

Separate these claims:

| Result source | What it can prove | What it cannot prove |
|---|---|---|
| Unit/BufferChecks | Tested validation, state rules and queue bookkeeping | Running services, browser or actual firmware behavior |
| Local-publisher integration | Real server path with explicitly simulated MQTT data | ESP32/Wokwi firmware execution or its queue/recovery |
| Browser checks | Tested UI behavior against the running server, with stated fixtures | Real sensor accuracy or all browser/TLS configurations |
| Wokwi end-to-end | Actual simulated firmware-to-server behavior for that run | Real hardware, physical sensor accuracy or an uncompleted duration |
| Timestamp cleanup fixtures | Retention logic for constructed old records | Seven days of continuous operation |
| Another group's setup | Reproduction on that recorded environment | Universal OS/architecture support |

Existing scripts label their output as author verification. Preserve their raw reports. Add your own run record identifying independent execution; do not rewrite scope fields to imply a different data source or a test that did not run.

## 3. Prepare a dedicated test environment

Run these commands from PowerShell 7, with Docker's Linux engine started and README's dependencies installed:

```powershell
git clone https://github.com/Khanh170505/IOT_Group-3.git
Set-Location IOT_Group-3
git rev-parse HEAD
pwsh -NoProfile -File ./scripts/Start-Local.ps1 -TestStack
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
```

Record the commit printed by Git. Open `https://localhost:18443/`, sign in using your locally generated `.secrets/test/ACCESS.md`, and check the services:

```powershell
docker compose -p iaq-test -f compose.yaml -f compose.test.yaml --env-file .secrets/test/compose.env ps
docker compose -p iaq-test -f compose.yaml -f compose.test.yaml --env-file .secrets/test/compose.env logs --tail 50 backend mosquitto postgres
```

Generate your own credentials for your own deployment. Do not copy a teammate's entire secret directory. If using a shared deployment, agree the test window and access with its owner first.

Use the [isolated test project](README.md#integration-and-browser-checks) for all service checks. Its MQTT port is 18883. Use the CA and device credentials under `.secrets/test/`. A second checkout shares the same test project on the same engine. Reserve it before testing. Follow the [recovery steps](README.md#disruptive-checks) after an interruption.

Windows is the verified setup baseline. Mark Mac/Linux reproduction open until that environment actually runs, including container architecture and mounted TLS-file permissions.

## 4. Reserve devices and services

Stop other clients using test identities. The broker maps authenticated usernames to effective client IDs, so concurrent clients with the same account can disconnect each other.

| Tool | Devices/services it affects |
|---|---|
| `verify_integration.py` | Mainly room-09, plus all ten identities in its multi-device test; `--faults` stops/restarts backend |
| `verify_persistence.py` | room-06, cross-device room-07 and retained-message room-10; inserts old fixtures, restarts backend and stops/starts PostgreSQL |
| `verify_timing.py` | room-08; activates an alert and waits about three real minutes |
| `browser_smoke.py` | room-09; writes measurements and changes/restores test thresholds |
| `ui_polish_smoke.py` | room-03; injects readings and one device-list503 at the browser network boundary |
| Wokwi run | The assigned firmware identity; agree it with Role 2 |

Run the tools sequentially. Device separation does not isolate a shared-service outage. After a failure, check container health and saved thresholds; cleanup is attempted by some scripts, not guaranteed after every interruption.

## 5. Record the baseline before the first mutation

Record the following without secret values:

- Commit, test tool revision, tester and UTC start time.
- OS, CPU architecture, Docker/.NET/Python/browser versions.
- Service state, selected devices and current threshold values.
- The latest report IDs/times/source and current active alerts for those devices.
- Whether firmware, local publisher or an explicit fixture produces the data.
- Clock source, gateway version and firmware revision where applicable.

Use read-only queries with Role 4 when database confirmation is needed. Keep database dumps and private configuration outside public evidence. Do not run resolved `docker compose config` or full environment inspection into shared logs.

Create a local directory such as `evidence/iaq-test/<run-id>/`. It is ignored by Git. This is a proposed output location you create during execution, not a shipped evidence folder.

## 6. Run the existing checks in phases

Run each command to completion and record its exit code before starting the next phase. Stop and investigate failures rather than counting earlier passing groups as a complete run.

### Phase A: source-level checks

```powershell
dotnet test tests/Iaq.Tests/Iaq.Tests.csproj
dotnet run --project simulator/BufferChecks/BufferChecks.csproj
dotnet build simulator/SetupTool/SetupTool.csproj
```

The initial source publication observed 24 passing unit tests. Verify the current count and outcome yourself. BufferChecks cover overflow, acknowledged/duplicate churn, out-of-order acks and bounded membership in the C# helper, not firmware memory behavior.

### Phase B: normal server integration

```powershell
python scripts/verify_integration.py
```

Read the printed evidence path and its `integration.json`. Check the exit code, each group, tested inputs and report IDs. Normal integration checks allow `--url`, `--mqtt-host` and `--mqtt-port` overrides with the test credentials and CA. Fault checks require the local `iaq-test` endpoints.

### Phase C: disruptive fault and persistence checks

Reserve the shared-service outage window before running:

```powershell
python scripts/verify_integration.py --faults
python scripts/verify_persistence.py
```

The first command adds a backend-stop/retry check. The second constructs retention fixtures and interrupts PostgreSQL. Inspect new reports and restore/check service health after each command. The scripts do not establish firmware reconnection or long-duration reliability.

### Phase D: real-browser checks

```powershell
python tests/browser_smoke.py
python tests/ui_polish_smoke.py
```

Read each printed output directory. Require successful exits, completed expected groups, no page errors and the intended screenshots. A browser report written in `finally` can exist after an incomplete failing run; file existence is not a pass.

Both browser suites use an exception for the private CA only inside their temporary browser context. Their accompanying `requests` checks validate the CA. This is not proof of normal browser trust installation. Test the configured user browser separately. The static UI suite's device-list503 is a browser-boundary fixture, not an actual backend outage.

### Phase E: real elapsed offline/stale behavior

```powershell
python scripts/verify_timing.py
```

The script uses room-08, stops its client and waits for the backend offline transition around 180 seconds while checking active-alert preservation. It does not test a firmware queue or a seven-day run. Ensure no other device client updates room-08 during the wait.

Inspect all results. If a schema or assertion changed with the revision, record the difference and review it with Roles 1/2 before changing expected outcomes.

## 7. Build the Postman collection as a new output

Create a collection named `IAQ Group 3 Acceptance` and a private local environment. The collection is not included yet; building it is your task. Roles 1/2 review the resulting requests and assertions.

Use the desktop application or a local-capable agent for the `localhost` server. Configure the generated public CA as a custom CA and keep SSL verification enabled. This server does not require a client certificate/private key for operator API access. See [Postman's CA certificate documentation](https://learning.postman.com/docs/use/send-requests/authorization/certificates/).

Use these variables:

| Variable | Value or handling |
|---|---|
| `base_url` | `https://localhost:18443`, consistently using localhost |
| `device_id` | Reserved test identity, such as room-09 |
| `username`, `password` | Set privately from your own ACCESS.md; never save real values in a public export |
| `csrf_token` | Extract from the current session response; clear before export |
| `command_id` | Extract from an actual status request |
| `original_settings` | Save the original settings JSON for restoration |

Keep the cookie jar enabled for this sequence. Postman's cookie manager stores and sends the server cookies for the matching host. Do not copy a browser cookie into a public environment or switch between localhost and an IP midway. See [Postman's cookie documentation](https://learning.postman.com/docs/use/send-requests/response-data/cookies/).

### Establish a session and log in

1. Send `GET {{base_url}}/api/session`.
2. Save `csrf_token` in the response script below.
3. Send `POST {{base_url}}/api/login` with `Content-Type: application/json` and `X-CSRF-TOKEN: {{csrf_token}}`.
4. Use this JSON body with private environment variables:

```json
{
	"username": "{{username}}",
	"password": "{{password}}"
}
```

5. Require HTTP 200 and `authenticated=true`.
6. Call `GET /api/session` again to refresh the token after login.

For the session response script:

```javascript
pm.test("Session returns HTTP 200", function () {
	pm.response.to.have.status(200);
});
const session = pm.response.json();
pm.test("CSRF token is present", function () {
	pm.expect(session.csrf_token).to.be.a("string").and.not.empty;
});
pm.environment.set("csrf_token", session.csrf_token);
```

Use `pm.test`, response assertions and environment variables as described in [Postman's script reference](https://learning.postman.com/docs/tests-and-scripts/write-scripts/postman-sandbox-reference/overview/). These snippets are templates to validate in your collection, not a delivered runnable Postman export.

### Check reads and preserve settings

Send these authenticated requests:

```text
GET {{base_url}}/api/devices
GET {{base_url}}/api/devices/{{device_id}}/latest
GET {{base_url}}/api/devices/{{device_id}}/history?page=1&pageSize=100
GET {{base_url}}/api/devices/{{device_id}}/alerts
GET {{base_url}}/api/devices/{{device_id}}/settings
```

On the first settings response, save the body before any edits:

```javascript
pm.test("Settings read succeeds", function () {
	pm.response.to.have.status(200);
});
pm.environment.set("original_settings", JSON.stringify(pm.response.json()));
```

Use all six fields for a settings PUT. This is a valid example; use test-specific values and restore the snapshot afterward:

```json
{
	"temperature_min": 18,
	"temperature_max": 30,
	"humidity_min": 30,
	"humidity_max": 70,
	"eco2_max": 1100,
	"aqi_max": 3
}
```

Send a current CSRF token with the PUT. Confirm both the returned body and a subsequent GET. Restore by sending `{{original_settings}}` as the raw JSON PUT body with a valid token. Read settings again and compare with the saved snapshot. Do not let the snapshot request overwrite the original variable after editing.

### Check status correlation

Start the matching publisher/firmware status responder before testing a successful reply. Do not start a second client with the same MQTT account.

Send `POST {{base_url}}/api/devices/{{device_id}}/status` with the CSRF header. Save the actual UUID:

```javascript
pm.test("Status request is accepted", function () {
	pm.response.to.have.status(202);
});
pm.environment.set("command_id", pm.response.json().command_id);
```

Poll `GET {{base_url}}/api/devices/{{device_id}}/status/{{command_id}}`. Expect pending followed by replied with the matching source/device/UUID when a responder runs. For timeout, leave the broker healthy but run no responder for that device and poll after at least 15 seconds. Unknown UUIDs return 404 instead of representing a valid timeout.

### Log out and verify restrictions

Refresh the CSRF token, send `POST /api/logout`, then refresh `/api/session` again. Require `authenticated=false` and HTTP 401 for a protected GET.

Build negative requests separately. Missing CSRF on a mutation can produce 403 before another validation/authentication check. To test CSRF specifically, use an authenticated session and a complete valid changed settings body, omit only the token, require 403 and verify unchanged saved settings. A malformed body that returns 400 is not proof of CSRF protection.

For login rate limiting, use a valid anonymous CSRF pair and complete credentials fields. Record each attempt's timestamp/IP and the one-minute window. Expect excess attempts beyond five to be rate limited; do not accidentally use a CSRF failure as the login result.

Before exporting, remove actual username/password values where private, tokens, cookies and captured credential request/response examples. Inspect the collection and environment JSON manually. A display label such as secret does not replace an export review. Provide a placeholder-only environment and setup instructions.

## 8. Create a requirement-linked test matrix

The IDs below are local test IDs. Review the D1 mapping with Role 2. AT numbers refer to [D1 acceptance checks](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md#planned-acceptance-checks). Start each as not run. Use valid preconditions so one failed guard does not hide the behavior under test.

| ID | D1 check | Case | Required observation |
|---|---|---|---|
| R5-01 | AT10.4 | Fresh environment/startup | Local credentials, migrations, seeded identities and healthy services |
| R5-02 | AT9 | Login/logout/protected GET | Correct cookie/session state and denial after logout |
| R5-03 | AT9 | CSRF | Complete valid mutation rejected without token, unchanged state |
| R5-04 | AT9 | Wrong credentials/rate limit | Expected 401/429 under recorded valid-CSRF conditions |
| R5-05 | AT1, AT2, AT3 | New report end-to-end | Same device/report/values/times/source across sender, ack, DB and UI |
| R5-06 | AT2, AT7 | Duplicate retry | One measurement row, duplicate ack, unchanged live streak |
| R5-07 | AT2 | Conflicting retry | Original row unchanged, no ack for altered immutable content |
| R5-08 | AT2 | Strict payload/UTC/types | Missing/extra/case/quoted-number/local-time/future-skew cases rejected |
| R5-09 | AT2, AT4 | valid=false | Row/ack but no latest replacement or live transition |
| R5-10 | AT4, AT7 | Replay/latest | Original times preserved, no latest rollback or live streak advancement |
| R5-11 | AT4 | Per-metric boundaries | Exactly-on limits normal; just-outside breaches |
| R5-12 | AT4 | Alert activation/recovery | Two fresh high then two fresh normal for each metric |
| R5-13 | AT5 | Threshold edit | Persisted result, affected pending reset, active preserved until normal recovery |
| R5-14 | AT8 | History | UTC half-open range, <=7 days, pagination bounds and stable order |
| R5-15 | AT6 | Status | Actual UUID/device match, first reply preserved, timeout/unknown behavior |
| R5-16 | AT6 | Offline/stale | Separate real contact and valid-measurement age around 180 seconds |
| R5-17 | AT2, AT7 | Commit/ack fault | No stored ack during failed commit; retry after recovery stored once |
| R5-18 | AT7 | Firmware queue | At most 60 unique pending, oldest drop, discard count, exact-ID removal |
| R5-19 | AT7 | Firmware reboot | Volatile queue/counter reset and new noncolliding report IDs |
| R5-20 | AT7 | Recovery target | Resumption measured from actual broker availability against 30 seconds |
| R5-21 | AT8 | Ten identities | Data/settings isolation without same-account client collisions |
| R5-22 | AT9 | MQTT ACL/TLS/retain | Wrong account/CA/hostname and cross-topic/retained publications rejected |
| R5-23 | AT8 | Retention | Expired fixtures removed; latest/active/settings preserved |
| R5-24 | AT3 | UI/chart/mobile | Correct labels/units/source, keyboard/touch inspection and no page overflow |
| R5-25 | AT3 | Display latency | Matching report ID, measured ingress-to-visible interval and clock method |
| R5-26 | AT10.2 to AT10.4 | Long runs/reproduction | Separate records for stability, trial and external rebuild |
| R5-27 | AT10.1 | Internet loss | Local publisher and services continue with the local network and power intact |
| R5-28 | AT8 | Simultaneous load | Ten distinct clients publish together. Reconcile unique IDs, acknowledgements, database rows and failures |

Store input, expected outcome, observed outcome, timestamp, revision, owner and evidence for every case. A passed subset does not close the full matrix.

### Four adverse scenarios

Reserve an isolated window away from duration trials. Capture a healthy baseline, fault start and end, recovery time and final state for each case. Repeat applicable checks on the integrated version. Keep the generator and firmware results separate.

| Scenario | Procedure and evidence |
|---|---|
| Device network loss, R5-18 and R5-20 | Interrupt the simulated device link mid-run. Record queue growth, restore connectivity and time the first delivery from broker availability. Check the 30-second target, replay timestamps and unique rows. Separately run R5-27 by disconnecting internet access only. |
| Server restart, R5-17 | Run the section 6 fault checks. With firmware connected, coordinate a backend restart with Role 1. Match a pending report before and after recovery and verify exactly one committed row. |
| Malformed input, R5-08 | Send a new report with one required field missing. Verify no stored acknowledgement or row for that ID. Send a valid control afterwards and verify storage. |
| Load spike, R5-28 | Reserve all ten identities and stop competing clients. Connect one client per identity before a common release time. Publish one unique report per client together. Record actual send times, receipt times, retries, missing IDs and duplicates. The sequential R5-21 check cannot establish simultaneous load. |

## 9. Test metrics and live alert transitions

Read the current saved thresholds before each sequence. Existing active alerts and pending counts can affect a new test. Establish two fresh normal reports first when a clean normal baseline is required.

For each metric, perform this sequence while other metrics remain normal:

1. Send a current valid normal sample.
2. Send one fresh sample outside the chosen limit. Require no new active alert yet.
3. Send a second fresh breach. Require the metric alert and opening time.
4. Send one fresh normal report. Require the active alert to remain.
5. Send a second fresh normal report. Require closure/history and no active metric alert.

Repeat at lower/upper temperature and humidity limits, and at eCO2/AQI maximums. Normal boundaries are inclusive. Keep timestamps strictly increasing. Do not reuse a report ID as a new sample.

Insert duplicates, valid=false and replay as separate cases with explicit expected pending-count effects. Replayed backlog interleaved with live data can reset pending streaks in the current conservative implementation. Do not turn replay off to manufacture a pass.

## 10. Test actual Wokwi firmware with Roles 1/3/4

Wait for Role 3's buildable source, matching diagram/configuration, private-config template and scenario controls. Follow the existing [Role 3 guide](ROLE_3_IMPLEMENTATION_GUIDE.md). Record the actual board, framework/library versions, gateway access and tested firmware commit.

Prove a current `source=wokwi` report reaches the database and stored ack. Match the same ID in firmware serial output, PostgreSQL, API and dashboard. A local-publisher report cannot stand in for this result.

Then test firmware-specific sampling, independent reconnect scheduling, ack loss, bounded replay, overflow, restart and prompt status replies. Stop other clients with that identity. Record the actual fault layer: firmware ignores one application ack, MQTT disconnects, broker stops, backend stops or database stops.

For queue overflow, a labeled accelerated firmware fixture is acceptable for queue logic. Keep a separate real 60-second cadence test. Firmware RAM behavior needs firmware evidence even if C# BufferChecks pass.

Use this SQL template with Role 4 for a report you actually observed:

```sql
SELECT device_id, report_id, measured_at, received_at, stored_at,
       temperature_c, humidity_rh, eco2_ppm, aqi, valid, source, replayed
FROM measurements
WHERE device_id = 'room-01'
  AND report_id = 'REPLACE_WITH_OBSERVED_REPORT_ID';

SELECT count(*)
FROM measurements
WHERE device_id = 'room-01'
  AND report_id = 'REPLACE_WITH_OBSERVED_REPORT_ID';
```

Ask Role 4 to verify transaction/cleanup/index behavior with the migrations and [schema snapshot](database/schema.sql). Read-only observation is different from test fixture insertion.

## 11. Measure timing without overstating the result

For the five-second display target, compare the server ingress `received_at` for a matching report ID with the instant its actual value becomes visible. Preserve UTC/monotonic observations and the host clock relationship. Do not use the device's older `measured_at` as the ingress clock.

The browser smoke script records a same-host ingress-to-visible observation. Inspect its exact ID and timestamps. A single observation is not a percentile, a ten-device performance guarantee or firmware capture-to-display latency. For multiple runs, report sample count, conditions and failures before summarizing statistics.

For recovery, establish when the broker is actually reachable again, then when firmware delivery resumes. A configured retry interval is not the measured recovery time. Distinguish delivery resumption from complete backlog drainage.

For offline, stop every device communication for at least three real minutes. Status replies or malformed identified messages can refresh contact. Test stale separately by allowing contact while withholding new valid measurements. Preserve active-alert expectations during both tests.

## 12. Plan the duration trials

Agree start/finish criteria, devices/source and interruption policy with Role 2 before the run. Keep the planned 24-hour and seven-day targets open until completed. The following is a local-publisher server trial, not a Wokwi trial:

```powershell
New-Item -ItemType Directory -Force evidence | Out-Null
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --scenario normal --port 18883 --secrets .secrets/test/credentials.json --ca .secrets/test/ca.crt --output evidence/duration-publisher.jsonl
```

Create the output directory before starting the publisher; its log writer does not create parent directories. Use the normal 60-second cadence and keep the process running for the actual intended duration. Coordinate the identity and avoid disruptive suites during the trial.

Record actual uptime, restart/pause periods, unique reports created/stored/acked, pending/discard counts, outages and operator interventions. Keep report identity logs outside expiring database history. Seven-day cleanup can remove early measurements while a long trial continues; a final row count alone cannot establish cumulative delivery.

For Wokwi, verify gateway/runtime/account availability first. Record simulator pauses and time-synchronization dependence. Do not count paused simulation as verified continuous operation. WAN loss, local broker loss and simulator execution failure are different tests.

If a trial stops early, publish the actual duration and cause. An accelerated interval or old timestamp fixture does not satisfy the real duration target.

### AT10.2: 24-hour stability

Record the revision, source and UTC start. Keep the device running at normal cadence for 24 continuous hours without manual restart. Log gaps, restarts and final uptime. If interrupted, retain the partial record and start a new qualifying interval.

### AT10.3: seven-day trial

Run for at least seven actual days. Each day record successful and failed sends, outages and their duration, anomalies and interventions. Match unique device/report pairs to committed rows before cleanup. Report delivery rate as committed unique reports divided by unique reports sent, with retries counted separately. Report the longest uninterrupted run and total manual interventions. Attach the daily log even when no incidents occurred.

## 13. Use evidence records that another teammate can audit

Create one run record containing:

```text
Run ID:
Tester and role:
Commit and firmware revision:
Environment and versions:
Data source and device identities:
Start/finish UTC and actual duration:
Requirement/test IDs:
Inputs and initial state:
Expected result:
Observed result and exit code:
Report IDs / command UUIDs:
Injected fault and layer:
Raw evidence paths:
Pass / fail / blocked / not run:
Limitations and follow-up owner:
```

Keep raw reports intact. Add a separate index that maps each test to its raw output and revision. Scan exports/screenshots for passwords, token/cookie values and private keys before sharing.

The ignored `evidence/` directory is a local output location. Arrange an agreed submission/evidence handoff with Role 4. Do not claim teammates can download a report from GitHub unless it was actually published through an agreed process.

## 14. Build D8 from actual defects

Open an issue or agreed defect record when a test fails. Use this template:

```text
Defect ID and concise title:
Requirement/test ID and severity:
Affected commit/source/device:
Preconditions:
Exact reproduction steps:
Expected / observed result:
Report IDs and sanitized evidence:
Owner:
Confirmed cause:
Fix commit:
Retest and relevant regression results:
Status and lesson:
```

Role 1 owns server/UI defects, Role 3 firmware/simulation defects, Role 4 persistence/documentation defects and Role 2 contract ambiguity. Verify the actual cause before assigning a lesson. Do not invent hardware failures to fill D8.

Preserve the failing run and link the successful retest. Do not overwrite failure evidence with the latest success screenshot. Record which affected cases were rerun and why.

## 15. Prepare D7, the live demo and a backup

Capture actual accepted-version screens with the source label visible: login without exposed credentials, current readings, history, alerts, saved thresholds and correlated device status. Explain estimated eCO2 and the ENS160 1–5 scale.

Prepare a full rehearsal with these actions:

1. Identify the revision, deployment, source and running services.
2. Start Wokwi or explicitly identify the local-publisher fallback.
3. Match one report ID across sender, stored ack and DB/API/UI.
4. Show two-report activation and recovery, or an accurately labeled recording if presentation time is limited.
5. Save one threshold and verify the backend value.
6. Request status and show the matching UUID and queue/discard values.
7. Demonstrate a controlled disconnect/retry or present recorded evidence of that exact fault.
8. State actual independent results and remaining open items.

At a real 60-second cadence, alert/recovery and offline cases take minutes. Rehearse the full sequence, then fit the presentation into the actual allotted time. Use labeled recordings for longer cases. Never speed up a sample interval and call it the standard-cadence result.

Record a backup video from the accepted version. Include the source, revision and scenario. A publisher fallback keeps a server demo usable but does not close missing Wokwi acceptance.

Build slides around the problem/scope, architecture, role contributions, live data flow, tested results, actual defects/lessons and limitations. Use only real results and instructor-required material agreed with Role 2.

## 16. Verify reproduction and final handoff

For AT10.4, give another team in the class the complete handover package. Ask them to rebuild and run it using only those materials and their own credentials. Log any help requested. If assistance is needed, correct the package and repeat the unaided test. A teammate walkthrough is a rehearsal. Record the OS/architecture, missing instructions, exact failure and correction. A successful Windows setup does not certify Mac/Linux.

Hand over the following new outputs to Roles 2/4:

- Requirement-to-test coverage with every case classified.
- Sanitized Postman collection, placeholder environment and execution instructions.
- New independent run index/raw reports with revisions and sources.
- Actual Wokwi end-to-end and firmware fault results, or explicit blockers.
- D7 screenshots/demo script, backup video and slides.
- D8 defect log with causes, fix commits and retests.
- Actual duration/reproduction results and remaining limitations.

Course-format D7/D8 and presentation assets are future submission outputs. These guides do not create or approve them. Coordinate their storage with Role 4; extra generated assets remain outside the source publication unless explicitly agreed.

## 17. Completion checklist

- [ ] Role 2 received the testing evidence and outstanding gaps for the team self-assessment.
- [ ] A dedicated deployment, device allocation and test window are agreed.
- [ ] The baseline, tested commit, tester, source and environment are recorded.
- [ ] Current unit/buffer/build checks have actual exit codes and results.
- [ ] Sequential service/fault/browser/timing checks are inspected, not counted by file existence.
- [ ] The Postman cookie/CSRF flow, reads, mutations and negative tests match the source.
- [ ] Original settings and normal service health are restored after tests.
- [ ] The collection/environment/screenshots contain no real credentials, tokens, cookies or private keys.
- [ ] Each metric, boundary, invalid/duplicate/replay case has requirement-linked evidence.
- [ ] Actual firmware/Wokwi results remain separate from publisher and fixture results.
- [ ] Queue/reboot/recovery/status behavior is independently checked on firmware.
- [ ] Display/offline/recovery timing uses stated clocks and actual elapsed measurements.
- [ ] Retention fixtures are not described as duration trials.
- [ ] Each adverse scenario has its own inputs, observations and recovery evidence.
- [ ] The 24-hour run and seven-day trial have separate records. Incomplete runs remain open.
- [ ] Failed cases have owners, reproduction steps and recorded retests.
- [ ] D7/D8, slides and backup video describe the accepted source/revision accurately.
- [ ] Another team completed an unaided rebuild and recorded the environment and outcome.
- [ ] Final coverage preserves all blocked, failed and unrun conditions.

## Tool references

Project instructions above use files in this repository. These official Postman links explain the tool only and were checked on 06 December 2026:

- [CA certificate configuration](https://learning.postman.com/docs/use/send-requests/authorization/certificates/).
- [Cookie manager](https://learning.postman.com/docs/use/send-requests/response-data/cookies/).
- [Script API reference](https://learning.postman.com/docs/tests-and-scripts/write-scripts/postman-sandbox-reference/overview/).
