# D1: Indoor air-quality monitor requirements

Version 1.2, 18 December 2026

Owner: Role 2 - Quirin Maier, Requirements and integration

Scope: The lecturer has accepted simulator-only delivery, as confirmed by the Software Lead.

## Problem, users and benefit

Teachers, office staff and facilities operators use current readings, history and alerts to assess classroom and office ventilation scenarios. The dashboard lets them compare simulated conditions over time.

The system displays simulated temperature, relative humidity, equivalent carbon dioxide (eCO2) and Air Quality Index (AQI) readings. The [ENS160](https://www.sciosense.com/wp-content/uploads/2023/12/ENS160-Datasheet.pdf#page=31) calculates eCO2 from detected volatile organic compounds and hydrogen. It does not measure CO2 directly. The simulator generates example readings using the same units and AQI scale.

## Scope and implementation boundary

The project delivers a software-only monitoring system. An ESP32-C3 simulated in Wokwi generates readings. A separate local C# publisher supports backend testing, fault injection and workloads of up to ten device identities.

The reference design uses an ESP32-C3, ENS160 and AHT21. The [design review](https://drive.google.com/file/d/1UgPjWju-W2LNa1aIY7dXN1ChjQds2u0i/view) estimates 498,000 VND per node for cost analysis only.

The simulated device sends reports over authenticated MQTT with TLS to a local Eclipse Mosquitto broker. The ASP.NET Core backend stores readings in PostgreSQL and serves the browser dashboard over HTTPS. Docker Compose runs the broker, backend and database locally. The backend serves all dashboard assets locally.

The same dashboard supports mobile browsers. Email alerts, automatic ventilation, audio or video collection, mobile tracking and a separate mobile application are outside scope.

## Functional requirements

| ID | Requirement | Acceptance coverage |
|---|---|---|
| FR1 | Generate simulated temperature, relative humidity, eCO2 and AQI readings every 60 seconds. | AT1 |
| FR2 | Deliver readings with a device ID, report ID and measurement timestamp. Preserve report identity and original measurement time when retrying. | AT1, AT2, AT7 |
| FR3 | Validate incoming reports, persist each report once and acknowledge stored reports only after database commit. | AT2, AT3, AT7 |
| FR4 | Display latest readings, device status and measurement history. Distinguish simulated readings and stale/offline status. | AT3, AT6, AT8 |
| FR5 | Evaluate thresholds on the backend and display active alerts on the dashboard, using the operational rules below. | AT4, AT5, AT6, AT7 |
| FR6 | Allow an authenticated operator to change alert thresholds. Validate and persist changes and display the saved values. | AT5, AT9 |

## Non-functional requirements

| ID | Requirement | Acceptance coverage |
|---|---|---|
| NFR1 | Target dashboard display within five seconds of server receipt of a valid report. Measure from backend ingress receipt through persistence and browser display, not only from database commit or backend acceptance. | AT3 |
| NFR2 | Buffer up to 60 unacknowledged reports per simulated device and retry with the same report ID. Apply the overflow, restart and replay rules below. | AT2, AT7 |
| NFR3 | Authenticate MQTT clients, use verified MQTT over TLS, restrict device topics and serve the dashboard over HTTPS. | AT9 |
| NFR4 | Support one simulated device initially and verify backend capacity with ten distinct device identities. | AT8 |
| NFR5 | Keep measurement and alert history for seven days. Preserve current active-alert state separately from expiring history. | AT8 |

## Operational rules

| ID | Rule |
|---|---|
| OR1 | Sample and report on a fixed 60-second cycle. Preserve units: temperature in deg C, relative humidity in % RH, eCO2 in ppm and ENS160 AQI on its 1-5 scale. |
| OR2 | Initial editable limits: temperature 18-30 deg C, humidity 30-70% RH, eCO2 upper limit 1,000 ppm and AQI upper limit 3. Display AQI 1-2 as Good, 3 as Medium and 4-5 as Poor. Values equal to a limit are normal. |
| OR3 | Two consecutive fresh valid reports in breach activate an alert; two consecutive fresh valid normal reports clear it. Fresh reports must be valid, unreplayed, newer than the previous latest valid reading and between 90 seconds old and five seconds ahead at receipt, inclusive. Newly stored reports that fail these conditions, and rejected telemetry reaching ingestion for a known device, reset pending counts while preserving active alerts. Exact duplicates and conflicting retries leave pending counts unchanged. |
| OR4 | Backend owns thresholds and alert evaluation. A valid limit change is saved and resets affected pending streaks. Existing active alerts persist until two fresh valid reports are normal under the new limits. Confirm settings via backend/dashboard; do not send threshold-setting commands to firmware. |
| OR5 | Mark a device offline when last contact is missing or at least 180 seconds old. Mark readings stale when the latest valid measurement is missing or at least 180 seconds old. Status traffic or rejected telemetry from an identified device can refresh contact without clearing stale status. The device-list source comes from the latest valid measurement. Preserve active alerts. |
| OR6 | Keep at most 60 unacknowledged reports in RAM. Drop the oldest on overflow and increment a session discard count. Restart clears the RAM queue and count, but not persisted history or saved thresholds. |
| OR7 | A stored acknowledgement follows database commit. Firmware removes only the exact matching pending report ID after receiving `status=stored` and handles duplicate or out-of-order acknowledgements. On retry, only `replayed` may change; all other fields remain immutable. An identical stored duplicate is acknowledged with its original storage time and no additional row or alert transition. Conflicting data under the same report ID leaves the original row unchanged and receives no stored acknowledgement. Use new boot identities to avoid reusing old report IDs. |
| OR8 | On recovery, drain buffered data at a modest rate while keeping the 60-second reporting schedule. Preserve original measurement timestamps and mark retries with `replayed=true`. Latest readings never move backwards; a newer valid replayed report may advance latest but cannot drive live alert streaks. Interleaved replayed backlog may reset pending alert streaks. Delivery must resume within 30 seconds of restored broker connectivity. |
| OR9 | Explicit device status requests use MQTT command/reply UUIDs and the `status` action only. Replies include a nonblank state (max. 96 characters), `buffer_size` in [0, 60], nonnegative `discard_count` since boot and source. Only the first matching reply for an unanswered command and device arriving strictly less than 15 seconds after request creation is accepted; later, unknown or mismatched replies are ignored. Status updates contact, not latest measurement time. |
| OR10 | Store UTC timestamps (`T` separator with `Z` or `+00:00`) and display local time in Asia/Ho_Chi_Minh. Retain origin (`wokwi` or `local-publisher`) so synthetic readings are never presented as physical measurements. Current dashboard polling is about every two seconds; bounded history is requested separately. |
| OR11 | Use one authenticated operator role with cookie sessions (no bearer token, eight-hour non-sliding expiry), hashed credentials and no broker credentials in browsers. Protect all state-changing API requests, including login and logout, with CSRF validation. Restrict MQTT clients to their own registered device topics with default-deny ACLs, `retain=false` and externally configured secrets. There is no HTTP telemetry write endpoint. |
| OR12 | After setup, the local publisher and monitoring services must continue operating during internet loss while the local network, server and power remain available. Test broker and server outages separately under OR6 to OR8. |

## Validation and interface constraints

These quantitative bounds are aligned with [D6](D6_INTERFACE_SPECIFICATION%20By%20role%205.md). Exact topics, payloads, HTTP paths and error precedence are governed by D6.

| Area | Constraint |
|---|---|
| Device identities | Registered as `room-01` to `room-10`. The broker uses the authenticated username as the effective client ID; do not run two clients on the same device account simultaneously. |
| Telemetry structure | Exactly ten required case-sensitive `snake_case` fields, no extra fields, no quoted numbers and integer JSON tokens for integer fields. Payload max. 16 KiB; broker packet max. 20 KiB (firmware libraries may enforce a smaller buffer). |
| MQTT delivery | All publications use `retain=false`; retained publications are rejected by the broker. The backend uses QoS 1; firmware QoS must be documented during integration. Broker PUBACK does not confirm database commit. |
| Report identity & time | `report_id`: nonblank string, max. 96 characters, unique per device. `measured_at`: ISO 8601 UTC with `T` and `Z` or `+00:00`, at most five seconds ahead at receipt. |
| Telemetry ranges | `temperature_c`: finite [-40, 85] deg C; `humidity_rh`: finite [0, 100] % RH; `eco2_ppm`: integer [400, 65000] ppm; `aqi`: integer [1, 5]; `valid`: boolean. Validly structured `valid=false` reports are stored and acknowledged without updating latest or alerts; malformed, out-of-range, retained or mismatched reports receive no stored ack. |
| Threshold settings | All six fields required; minimums strictly below maximums; temperature and humidity finite within telemetry ranges; `eco2_max` and `aqi_max` integers within telemetry ranges. |
| Login & rate limit | Username: non-whitespace character, max. 128 characters. Password: 1 to 1024 characters. Login allows five requests per remote IP per fixed one-minute window (successful logins count). |
| History queries | Half-open UTC range (`from` inclusive, `to` exclusive), default last 24 hours, positive range max. seven days. `page` >= 1 (default 1); `pageSize` 1 to 500 (default 100); offset fits a signed 32-bit integer. Ordered by measurement time then database ID; may include invalid or replayed records. |
| Alert queries | Returns all active alerts plus up to 500 recent episodes opened or closed in the last seven days, newest opening first. |

## Simulation and evidence rules

Use Wokwi to verify firmware behaviour and the complete path to the dashboard. Document the gateway route and any internet dependency. Verify that the simulated device can reach the local broker before running integration tests.

Use the local C# publisher for controlled inputs, fault injection and capacity tests. Publisher results cover the local software path only. Record Wokwi results separately.

## Planned acceptance checks

Role 5 runs the checks and records results in a separate evidence register. Role 2 verifies coverage. For each run, record the source, software revision, configuration, inputs, expected and observed results, timestamps and evidence links.

| Group | Coverage | Procedure and expected evidence |
|---|---|---|
| AT1 Acquisition and delivery | FR1, FR2, OR1, OR10 | Run scripted normal inputs through the simulated ESP32-C3 in Wokwi. Inspect consecutive 60-second acquisition/report cycles, units, source, unique report identities and original measurement times. Save firmware/source logs and backend receipt logs. |
| AT2 Validation and storage acknowledgements | FR2, FR3, NFR2, OR7 | Send valid, malformed and duplicate reports using agreed D6 examples. Valid data commits once; stored ack follows commit; a lost ack/retry stores no additional row; rejected input does not become a valid measurement. Save receive/commit/ack logs and database queries. |
| AT3 Display and latency | FR3, FR4, NFR1, OR10 | Match an actual report ID/value set to committed storage and browser display. Timestamp backend ingress receipt and visible display using a common clock or documented clock correction. Verify the five-second target including ingestion/persistence; retain history/source labels and screenshots. |
| AT4 Alert activation and recovery | FR5, OR2, OR3 | Inject normal, breach and recovery sequences for all quantities; verify two fresh valid reports for activation/clearing and correct AQI labels. Test equality at each limit, invalid readings, replay and the OR3 time boundaries. Save inputs and alert-state transitions. |
| AT5 Settings changes | FR6, FR5, OR4 | Authenticated operator saves valid limits; invalid limits fail validation. Saved limits persist, affected pending streaks reset and active alerts clear only after two fresh normal reports under new limits. Dashboard confirms saved settings without a firmware threshold command. |
| AT6 Status and stale data | FR4, FR5, OR5, OR9 | Issue a status request and match its reply identity. Verify timeout after 15 seconds without a matching reply. Pause measurements for 180 seconds while status replies continue and verify online but stale. Then stop all contact for 180 seconds and verify offline with active alerts preserved. Distinguish contact time from last valid measurement. Save timer/status evidence. |
| AT7 Buffering and recovery | FR2, FR3, FR5, NFR2, OR6-OR8 | Interrupt ingestion or connectivity; fill/overflow the queue and inspect counts. Restore service, verify delivery resumes within 30 seconds, original timestamps survive replay, duplicates store once and latest/alert state does not regress. Restart the simulated firmware in Wokwi separately to check RAM/count clearing. |
| AT8 History, retention and capacity | FR4, NFR4, NFR5, OR10 | Query bounded history and verify time display. Use the local C# publisher to run ten distinct device identities and record actual receipt/storage results. Exercise seven-day cleanup with dated fixtures while retaining active state/settings. A generator test is labelled separately from firmware coverage. |
| AT9 Security | FR6, NFR3, OR11 | Check authenticated HTTPS/MQTT access, certificate verification, denied anonymous/unrelated-topic access, operator/API authorization and applicable CSRF protections. Review safe configuration for exposed real secrets. Record actual allowed/denied results. |
| AT10.1 Local availability | OR12 | Disconnect internet access while keeping the local network and server running. Verify continued publication, storage and dashboard updates using the local publisher. |
| AT10.2 Stability | Overall operation | Run continuously for at least 24 hours without manual restart. Identify the simulated source and record start and end times, interruptions and restarts. |
| AT10.3 Seven-day trial | Overall operation | Run for at least seven days. Log daily successful and failed sends, stored reports, retries, outages, anomalies and interventions. Report delivery rate, longest uninterrupted run and intervention count. Document how retries affect the calculation. |
| AT10.4 Handover | Reproducibility | Ask another team to rebuild and run the system using the handover materials alone. Record the outcome, blockers and any assistance required. |

Dated fixtures and accelerated clocks can verify cleanup logic. Both duration checks require actual elapsed time.

## Scope exclusions

Physical procurement, assembly, electrical testing, sensor calibration and accuracy, installation, room coverage and physical-device endurance testing are outside acceptance scope. D2 and D4 describe the reference hardware design and simulation setup. Acceptance covers simulated firmware, communication, data processing, the dashboard and reproducible software tests.

## Interface agreements and acceptance dependencies

D5 documents database structure, storage constraints and retention. D6 specifies MQTT and HTTP interfaces, message formats, validation, errors, acknowledgements, retry behaviour and timing.

Role 5 maintains the D6 submission and its Postman examples with the implementation owners. Role 3 verifies Wokwi compatibility, including the gateway route and recovery timing. Role 5 uses the agreed examples to record acceptance results. Role 2 checks proposed requirement changes against D1 and updates the affected design documents and tests.

## Version history

| Version | Date | Author | Summary |
|---|---|---|---|
| 1.0 | 17 December 2026 | Role 2 | Baseline recreated from design review (FR1-FR6, NFR1-NFR5, OR1-OR12, AT1-AT10). |
| 1.1 | 17 December 2026 | Role 2 | Aligned scope to approved simulator-only delivery and split AT10 into AT10.1-AT10.4. |
| 1.2 | 18 December 2026 | Role 2 | Transferred quantitative validation, conflict, replay, status, auth and query bounds from D6 v0.1; flagged `OR3`/`OR8` edge cases for Role 1 confirmation. |
