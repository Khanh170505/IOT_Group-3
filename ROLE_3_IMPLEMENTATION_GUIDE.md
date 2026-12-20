# Role 3 implementation guide: ESP32-C3 firmware and Wokwi simulation

Updated on 17 December 2026. Language: English. Audience: the teammate responsible for simulation and firmware.

Use this guide to build the simulated device, connect it to the existing server, and hand over a reproducible firmware project. Work through the milestones in order. Each milestone states what you must demonstrate before continuing.

This is an implementation guide, not a record of completed firmware tests. Firmware, Wokwi connectivity, and gateway access remain unverified until you produce the evidence below. The backend behavior described here was checked against the source in IOT_Group-3. Role 2 must review and finalize the [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md).

## What to do first

Agree on a deployment and room ID with Role 1. Verify gateway access before building the full firmware. Send one Wokwi report, match its stored acknowledgement and ask Role 4 to locate the same report in PostgreSQL. Then implement the remaining scenarios.

## What you must deliver

- [ ] Reproducible Wokwi firmware, pinned build configuration and D4 diagram and pin table.
- [ ] Reviewed [D2 reference design](Deliverable%20Submissions/D2_BILL_OF_MATERIALS%20By%20role%203.md) and a clear account of which connections D4 actually simulates.
- [ ] First report trace and firmware retry, overflow, restart and status results for Role 5.

## 1. Start with the correct scope

Implement and demonstrate a simulated ESP32-C3 device. Generate temperature, humidity, estimated eCO2, and ENS160 AQI values through a mock reading provider. Send those values through the real local MQTT broker, backend, database, and dashboard.

Do not purchase or assemble hardware for this project. Physical ENS160/AHT21 drivers, calibration, electrical measurements, and real sensor accuracy tests are outside scope. D2 records an unbuilt reference design. The lecturer accepted simulator-only delivery.

Your main data path must be:

```text
Mock readings inside ESP32-C3 firmware running in Wokwi
    -> MQTT over TLS through the local gateway
    -> Mosquitto
    -> ASP.NET Core ingestion and PostgreSQL transaction
    -> stored acknowledgement returned to firmware
    -> HTTPS dashboard showing the stored measurement
```

The C# publisher is a test helper. A successful publisher run does not establish that your firmware or Wokwi connection works.

## 2. Collect the inputs

Read these files before writing the transport or payload code:

| Input | Location | What to check |
|---|---|---|
| Runnable source | [IOT_Group-3 repository](https://github.com/Khanh170505/IOT_Group-3) | Clone this repository for firmware integration |
| Setup instructions | [README.md](https://github.com/Khanh170505/IOT_Group-3/blob/main/README.md) | Dependencies, startup, credentials, and verification commands |
| Current work status | [STATUS.md](https://github.com/Khanh170505/IOT_Group-3/blob/main/STATUS.md) | Implemented server behavior and outstanding acceptance |
| Implemented device contract | [D6 interface specification](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) | Review telemetry, ack, command/status, replay and API behavior with Role 2 |
| Scope and assignments | [Remaining work by role in STATUS](https://github.com/Khanh170505/IOT_Group-3/blob/main/STATUS.md#remaining-work-by-role) | Current ownership, firmware outputs and open acceptance |
| Telemetry validation | `backend/Iaq.Api/Domain/Telemetry.cs` and `StrictUtcConverter.cs` | Exact field names, types, ranges, and timestamp rules |
| Stored ack and status handling | `backend/Iaq.Api/Services/Ingestion.cs` | Duplicate comparison, freshness, and reply matching |
| MQTT behavior | `backend/Iaq.Api/Services/MqttWorker.cs` and `infra/mosquitto/mosquitto.conf` | Routing, TLS, retained-message policy, and broker limits |

Use IOT_Group-3 as the only project repository. Every required project input is in its README, STATUS, D6 or source. This guide is included at the repository root and also contains the payloads and implementation steps below. No separate contract or design file must be obtained from another repository.

The repository contains README.md, STATUS.md and guides for roles 2, 3 and 5. Read README for setup and D6 for the current contract; use STATUS to track implementation and acceptance. Coordinate interface decisions with the [Role 2 guide](ROLE_2_IMPLEMENTATION_GUIDE.md) and independent verification with the [Role 5 guide](ROLE_5_IMPLEMENTATION_GUIDE.md). Private credentials and CA files are generated locally. The firmware and D4 are in the package. Use the [live verification procedure](role%201/PHASE_4B_LIVE.md#prepare-a-fresh-checkout) for a fresh run.

Confirm these inputs with Role 1 before the first connection:

- Your assigned `device_id`, normally `room-01` for the first device.
- Whether you run your own server or use another teammate's server.
- The broker hostname and reachable route.
- The selected device's MQTT username and password.
- The public CA certificate for that exact server.
- Your Wokwi gateway entitlement and selected firmware toolchain.

## 3. Milestone A: start the server before writing firmware

Use the previously verified Windows setup first if available. Install Git, PowerShell 7, Docker Desktop with Linux containers, the .NET SDK specified by `global.json`, and OpenSSL.

The commands in this section use the everyday deployment. For joint testing, use the isolated alternative below instead. Start Docker Desktop and open PowerShell 7.

```powershell
git clone https://github.com/Khanh170505/IOT_Group-3.git
Set-Location IOT_Group-3
pwsh -NoProfile -File ./scripts/Start-Local.ps1
```

Open `https://localhost:8443/`. Read `.secrets/ACCESS.md` on your own machine for the operator login. Configure trust for the generated public CA certificate as described in README.

Check the services without printing resolved environment variables:

```powershell
docker compose --env-file .secrets/compose.env ps
docker compose --env-file .secrets/compose.env logs --tail 50 backend mosquitto
```

Expected result: the server services start, the dashboard opens, and rooms `room-01` through `room-10` are registered. The health endpoint is `https://localhost:8443/healthz`.

Before working on Wokwi, prove the server path with the existing publisher:

```powershell
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --scenario normal --count 1
```

Expected result: the publisher receives a stored acknowledgement and Room 01 displays a measurement with `source=local-publisher`. Record this as a server check, then stop the publisher before using `room-01` in Wokwi.

The Compose project is named `iaq-local`. Another checkout on the same Docker engine shares those named volumes and ports. Use one deployment with its matching private configuration. If an existing database survives but its credentials are missing, restore the matched private backup with the deployment owner. Do not create replacement passwords for that volume.

macOS and Linux setup has not been accepted for this project. If you use either, verify dependencies, container architecture, and TLS file permissions with Role 1. The initializer applies restrictive Unix file permissions, and containers run with their own users. Do not assume the Windows-tested instructions require no adjustments.

### Isolated deployment for joint testing

Reserve `iaq-test` with Roles 1 and 5. From the repository root, use these commands instead of the everyday commands above. Use the assigned room in place of `room-01`. Skip the startup command if Role 1 already started this project.

```powershell
pwsh -NoProfile -File ./scripts/Start-Local.ps1 -TestStack
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --scenario normal --count 1 --port 18883 --secrets .secrets/test/credentials.json --ca .secrets/test/ca.crt
```

Check `https://localhost:18443/healthz` and sign in with `.secrets/test/ACCESS.md`. Wait for the publisher to exit before connecting firmware. Follow the [test setup](README.md#integration-and-browser-checks) for health and recovery commands.

## 4. Milestone B: verify Wokwi access and the network route

Use Wokwi for VS Code with its bundled gateway if your account has the required access. Install the extension and complete its license activation flow. Check current access conditions in the [official getting-started guide](https://docs.wokwi.com/vscode/getting-started). Account entitlement has not been verified for the team.

Wokwi for VS Code provides a gateway for access to the host network. The Wokwi web Public Gateway cannot reach your local server. A browser-based local route requires the Private Gateway and the corresponding account access. See the [official networking guide](https://docs.wokwi.com/guides/esp32-wifi).

Use these addresses for a server on the same machine as the gateway:

| Client or file | Everyday | Isolated test |
|---|---|---|
| Dashboard | `https://localhost:8443` | `https://localhost:18443` |
| Host publisher | `localhost:8883` | `localhost:18883` |
| Wokwi via gateway | `host.wokwi.internal:8883` | `host.wokwi.internal:18883` |
| Backend inside Compose | `mosquitto:8883` | `mosquitto:8883` |
| Private directory | `.secrets/` | `.secrets/test/` |

Do not use `localhost` inside simulated firmware to mean your laptop. Do not use the Compose hostname `mosquitto` from Wokwi.

The current host ports bind to `127.0.0.1`. A server on another teammate's machine is not automatically reachable. `host.wokwi.internal` refers to the gateway host, not an arbitrary remote teammate. Ask Role 1 to prepare and test an authorized route and matching TLS hostname before using a remote server. Do not expose ports or switch to a cloud broker as a silent workaround.

Before extending the firmware, demonstrate these separate steps:

1. The simulated board starts and prints a boot identifier.
2. Wi-Fi connects to the simulated network.
3. UTC time becomes valid.
4. The gateway resolves and reaches the broker hostname.
5. TLS verifies the server certificate and hostname.
6. MQTT authenticates and both required subscriptions succeed.

If the route or account access fails, record the exact failed step and return it to Role 1/2. You can continue module development and local unit checks. Do not report publisher success as Wokwi success.

## 5. Configure only the assigned device credentials

If you run your own server, initialization creates `credentials.json` and `ca.crt` in the selected private directory. Use the device entry assigned to your firmware.

If you use a teammate's server, request these items through a private channel:

| Item | Example or requirement |
|---|---|
| Device ID | `room-01` |
| MQTT username | The matching device username, normally `room-01` |
| MQTT password | The private password for that one device |
| Broker hostname and port | A verified route, with TLS on the selected host port |
| CA certificate | Public `ca.crt` from the selected deployment |

Do not request the database password, operator password, backend MQTT password, `ca.key`, `server.key`, or the whole credentials file.

Keep firmware secrets in an ignored private file such as `firmware/include/secrets.h`. Commit a template with placeholders if needed. Public simulation projects, logs, and screenshots must not contain real credentials. A compiled firmware image can contain embedded passwords, so do not publish an image built with real credentials.

Configure the MQTT client ID as the assigned device identity. The broker uses the authenticated username as the effective client ID. Two connections using the same account can displace each other even if their requested client IDs differ. Give separate devices separate accounts.

Verify TLS with the public CA and the actual broker hostname. Do not call `setInsecure()` or install a callback that accepts every certificate. Connect the clock before certificate validation so validity dates can be checked.

## 6. Create a reproducible firmware project

Choose an ESP32-C3 toolchain with Role 1. PlatformIO with Arduino or ESP-IDF is acceptable if it builds and passes the required transport checks. Record exact framework, platform, and library versions. Select supported libraries and confirm their actual TLS, MQTT, and QoS behavior before committing to them.

One documented board pairing is PlatformIO `esp32-c3-devkitm-1` with Wokwi `board-esp32-c3-devkitm-1`. Verify the pairing against your installed toolchain. See [Wokwi's PlatformIO guide](https://docs.wokwi.com/vscode/platformio).

Use this proposed layout. Role 3 creates these files; they are not present in the existing delivery:

```text
firmware/
    platformio.ini                 # Or the selected toolchain's configuration
    diagram.json
    wokwi.toml
    include/
        secrets.h.example          # Placeholders only
        secrets.h                  # Private and ignored
    src/
        main.cpp
        ScenarioProvider.*
        ReportFactory.*
        PendingQueue.*
        MqttTransport.*
        StatusHandler.*
```

Name the files to match your selected language and framework. Keep the responsibilities separate even if the first version uses fewer files.

For PlatformIO, build from the firmware directory:

```powershell
Set-Location firmware
pio run
```

Then start the simulator in VS Code. Wokwi runs the compiled output; it does not replace the firmware build step. A configuration template is:

```toml
[wokwi]
version = 1
firmware = '.pio/build/YOUR_ENV/firmware.bin'
elf = '.pio/build/YOUR_ENV/firmware.elf'
```

Replace `YOUR_ENV` with the actual `platformio.ini` environment. Use forward slashes. Create `diagram.json` with the matching ESP32-C3 board. If you mock readings directly in firmware, document that the sensor I2C bus is not exercised. See the [Wokwi project configuration reference](https://docs.wokwi.com/vscode/project-config).

Expected result: another teammate can build the source and start the same simulated board without receiving your secrets or build cache.

## 7. Implement the MQTT topics and subscriptions

For `room-01`, use exactly these topics:

| Direction from firmware | Topic | Purpose |
|---|---|---|
| Publish | `iaq/v1/room-01/telemetry` | A measurement report |
| Subscribe | `iaq/v1/room-01/ack` | Confirmation that the database stored the report |
| Subscribe | `iaq/v1/room-01/command` | A request for device status |
| Publish | `iaq/v1/room-01/status` | The reply to that request |

Subscribe again after a reconnect unless your tested session configuration proves the subscriptions remain active. Verify subscription results before sending reports.

Use `retain=false` for all publications. The broker rejects retained publications globally. Do not use retained telemetry, status, or last-will messages in the initial design.

The backend sends ack and command messages at QoS 1. Request QoS 1 subscriptions when your library supports them. Document firmware publication QoS explicitly. A successful MQTT publish or broker PUBACK does not replace the application's stored acknowledgement.

If you consider PubSubClient, check its limitations before selecting it. Its documented publication support is QoS 0, and its default packet buffer is 256 bytes. Configure a buffer large enough for the complete packet, including topic and MQTT overhead, and verify the publish return value. Its current README also states that the library is no longer maintained. Do not select it only because an old tutorial uses it. See the [maintainer's README](https://github.com/knolleary/pubsubclient/blob/master/README.md).

The current ingestion payload limit is 16 KiB. The broker also enforces a 16 KiB message limit and a 20 KiB packet limit. Keep normal reports small. These server limits do not increase a firmware library's local buffer automatically.

## 8. Send the exact telemetry payload

All ten fields below are required. Use exact snake_case names. Extra fields, quoted numbers, wrong case, and wrong types are rejected.

```json
{
	"device_id": "room-01",
	"report_id": "room-01-demo-boot1-000001",
	"measured_at": "2026-12-06T10:00:00Z",
	"temperature_c": 25.0,
	"humidity_rh": 50.0,
	"eco2_ppm": 600,
	"aqi": 2,
	"valid": true,
	"source": "wokwi",
	"replayed": false
}
```

This is a shape example. Replace the timestamp with the synchronized UTC time of each new measurement. Replace the example report ID with a new unique ID. Do not repeatedly publish the dated example and expect fresh alerts.

| Field | Required behavior |
|---|---|
| `device_id` | Match the topic identity and a registered device |
| `report_id` | Nonblank string, at most 96 characters, unique per device for each new report |
| `measured_at` | Original measurement time, ISO 8601 UTC with `Z` or `+00:00` |
| `temperature_c` | Finite number from -40 through 85 |
| `humidity_rh` | Finite number from 0 through 100 |
| `eco2_ppm` | Integer from 400 through 65000 |
| `aqi` | Integer from 1 through 5 |
| `valid` | JSON boolean |
| `source` | Exactly `wokwi` for firmware running in Wokwi |
| `replayed` | `false` on first delivery, `true` on a retry or queued redelivery |

An integer field must use an integer JSON token. Do not serialize `aqi` as `2.0` or `"2"`. Do not send NaN or Infinity. Keep diagnostic text outside the JSON payload.

Generate a random boot identifier plus a monotonic report sequence, or use an equivalent collision-resistant method. A reboot must not create the same report IDs for different measurements. A retry must preserve the existing ID.

## 9. Synchronize UTC and separate the timers

Synchronize UTC before creating timestamped reports. Use a documented time source, then maintain time while the device runs. Record Internet dependence if the initial clock synchronization uses an external NTP server.

Use a monotonic clock for sample deadlines, retries, and connection scheduling. Use synchronized UTC for `measured_at`. Do not reset the measurement clock when MQTT reconnects.

Implement these independent activities:

| Activity | Required behavior |
|---|---|
| Measurement | One new report every 60 seconds at the normal cadence |
| MQTT receive processing | Service callbacks frequently enough to receive acknowledgements and commands |
| Reconnection | Retry independently of the next 60-second measurement deadline |
| Pending delivery | Retry with bounded work so sampling and status processing continue |
| Status reply | Respond within the server's 15-second command window |

Do not use a blocking 60-second delay as the main loop. Long connection/TLS calls also need bounded timeouts or an independent task. Measure recovery rather than assuming a short configured retry interval proves it.

The backend accepts at most five seconds of future clock skew. A report counts as fresh alert evidence only when it is valid, not replayed, newer than the latest valid measurement, and no more than 90 seconds old at ingress.

An old or replayed report can be stored. A valid report can update latest if its original measurement time is newer. Replayed reports never count toward live alert streaks. Historical data must not move latest backward.

Expected result: samples retain their original timestamps through outages, and reconnect attempts do not wait for the next measurement cycle. The requirement to resume delivery within 30 seconds of broker availability needs an actual timed test.

## 10. Keep reports until a stored acknowledgement arrives

The backend acknowledgement has this shape:

```json
{
	"device_id": "room-01",
	"report_id": "room-01-demo-boot1-000001",
	"status": "stored",
	"duplicate": false,
	"stored_at": "2026-12-06T10:00:00.123456Z"
}
```

The backend issues this message after the database transaction commits. On an identical retry, it can return `duplicate=true` with the original storage time.

Implement acknowledgement handling in this order:

1. Parse the payload without assuming the callback buffer is null-terminated.
2. Check the topic, device identity, and `status=stored`.
3. Find the pending report by its exact `report_id`.
4. Remove only that report.
5. Ignore unknown, repeated, or already-removed report IDs.

Do not clear the whole queue after one ack. Do not remove the first queue entry unless its ID actually matches. Handle out-of-order acknowledgements. If callbacks and sampling run concurrently, protect the shared pending structure.

For every retry, preserve `device_id`, `report_id`, `measured_at`, all four values, `valid`, and `source`. Only `replayed` can change. Reformatting numeric values must not change the parsed measurement. Reuse the original timestamp text to avoid rounding changes.

If the same ID arrives with changed immutable data, the backend rejects the conflict and sends no stored ack. Treat this as a firmware defect. Do not invent a new timestamp for the old ID to force acceptance.

For malformed or out-of-range negative tests, expect no ack. Keep those intentional test messages separate from the ordinary pending-report queue so a deliberate invalid payload does not create an unexplained permanent retry.

## 11. Implement the bounded RAM queue

Store up to 60 unacknowledged reports in RAM. Count unique pending IDs, not transmission attempts.

- Add each newly measured report once.
- Keep one pending entry per report ID through repeated retries.
- If a new report arrives when 60 reports remain pending, discard the oldest pending report and increment `discard_count`.
- A matching stored ack removes the exact pending entry.
- Sending a packet does not free a slot.
- Restarting the device clears the RAM queue and resets the discard counter. Create a new boot ID.

After reconnection, send a current new report when its measurement deadline arrives. Drain the backlog with bounded batches. Keep the original times and mark every redelivery as replayed. Avoid a burst that fills broker or backend acknowledgement buffers.

The current backend conservatively resets pending alert streaks when it stores nonfresh reports. Preserve that behavior in integration tests. Interleaving replayed backlog between two live high reports can delay alert activation. Coordinate the scheduling expectation with Roles 1/2 rather than removing `replayed=true` to make alerts appear.

Test queue logic separately from the network. Include cases where an old unacknowledged report survives hundreds of newer acknowledged reports. Verify duplicate retry bookkeeping cannot evict that report early.

## 12. Respond to Request status

The backend publishes this command:

```json
{
	"command_id": "b23ed180-28df-4a0b-87e1-5f26705bef63",
	"action": "status"
}
```

Reply on the device's `status` topic with exactly these fields:

```json
{
	"device_id": "room-01",
	"command_id": "b23ed180-28df-4a0b-87e1-5f26705bef63",
	"state": "online",
	"buffer_size": 0,
	"discard_count": 0,
	"source": "wokwi"
}
```

Copy the actual command UUID unchanged. Set `buffer_size` to the current pending count from 0 through 60. Set `discard_count` to the nonnegative number of overflow discards since boot. Use a nonblank state string of at most 96 characters.

Reply promptly without waiting for the next sample. The backend accepts a reply only for the same device and a known unanswered command received less than 15 seconds after request creation. It does not overwrite the first accepted reply.

A status reply updates contact time and the status snapshot. It does not replace a valid measurement. Do not publish unsolicited status messages as proof that a correlated request succeeded.

## 13. Keep thresholds on the server

Use the dashboard to change alert thresholds. Firmware does not receive threshold-setting commands in this implementation. The only current command action is `status`.

For the default settings, normal ranges are inclusive:

| Metric | Normal range |
|---|---|
| Temperature | 18 through 30 degrees C |
| Humidity | 30 through 70 percent RH |
| Estimated eCO2 | At most 1000 ppm |
| ENS160 AQI | At most 3 |

Two consecutive fresh breaches activate a metric's alert. Two fresh normal reports clear an active alert. Invalid and nonfresh newly stored reports reset pending counts while preserving active alerts. Exact duplicates do not advance or reset the streak.

After a threshold edit, the backend resets pending counts for changed metrics. An active alert still needs two fresh normal reports to clear. Do not change firmware cadence to implement threshold changes.

## 14. Add deterministic scenarios and test controls

Provide serial commands or another documented local debug interface to select scenarios. Keep the runtime dashboard as an operational interface. Do not add a server endpoint that writes fabricated measurements directly to the database.

| Scenario | Data or action | Expected observation |
|---|---|---|
| Normal | 25 C, 50 percent RH, 600 ppm, AQI 2 | Stored ack, latest update, no new alert |
| High | 35 C, 85 percent RH, 1800 ppm, AQI 5 | Each metric activates after two fresh high reports |
| Recovery | Two fresh normal reports after an active alert | The affected alerts close after the second normal report |
| Invalid | In-range values with `valid=false` | Stored ack and history record, no latest update, pending counts reset, active alerts preserved |
| Malformed | Invalid JSON or missing required field | No stored ack and no measurement row |
| Out of range | For example AQI 6 | No stored ack and no measurement row |
| Duplicate | Same ID and immutable payload, delivery metadata can mark replay | One row, duplicate stored ack, no additional alert transition |
| Conflict | Same ID with a changed value | Original row unchanged, no ack for the conflicting message |
| Replay | Old original time and `replayed=true` | History stores it, latest never regresses, no live streak advancement |
| Transport disconnect | Disconnect MQTT while sampling continues | Pending queue grows; after sufficient contact silence, device becomes offline |
| Queue overflow | Generate more than 60 unique unacked reports | At most 60 remain, oldest pending discarded, counter increases |
| Device restart | Restart the simulated firmware | Pending queue/counter clear, boot identity changes, new IDs do not collide |

Add cases that cross one metric's limit at a time. Test exact limits separately from just-outside values. Use the actual saved dashboard settings for expected results.

Label accelerated sampling as a test override. It can exercise overflow without an hour-long wait. It cannot prove a 60-second cadence or long-duration reliability.

Stopping only outbound telemetry is not the same as disconnecting MQTT. Ack/status handling can still work on a connected client. State the injected fault precisely in the logs and test result.

## 15. Milestone C: prove the first complete firmware report

Run this sequence with Roles 1 and 4:

1. Stop the local publisher for your device ID.
2. Start the server and select the matching room in the dashboard.
3. Start Wokwi and confirm valid UTC, TLS, authentication, and subscriptions.
4. Create one current valid report with `source=wokwi`.
5. Record its `report_id`, values, measurement time, and first publish time in serial output.
6. Record the matching stored acknowledgement in firmware output.
7. Ask Role 4 to query that exact device/report pair in PostgreSQL.
8. Confirm the dashboard/API shows that report's values, time, and Wokwi source.
9. Retry the identical report. Confirm `duplicate=true` and a database count of one.

Use this SQL template with Role 4. Replace the example ID with the observed report ID:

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

The timestamp columns have PostgreSQL precision. The backend also preserves the original report JSON for retry comparison. Do not assume a rounded display timestamp is the immutable original.

Expected result: the same report identity is visible in firmware output, stored acknowledgement, database, and dashboard/API. An unrelated screenshot or a publisher report does not complete this milestone.

## 16. Milestone D: verify behavior with Role 5

Role 3 supplies repeatable controls and self-checks. Role 5 runs independent acceptance and records pass, fail, or open results. Use separate device IDs when tests run at the same time. Existing verification scripts share services and must run sequentially.

| ID | Test | What must be recorded |
|---|---|---|
| R3-01 | Clean build and simulator start | Commit, board, dependency versions, exact build command |
| R3-02 | Gateway, UTC, TLS, and authenticated MQTT | Separate step results, hostname, gateway version, no secrets |
| R3-03 | First report and duplicate | Same report ID across serial/DB/ack/API; one stored row |
| R3-04 | Per-metric activation/recovery | Two fresh high, then two fresh normal reports, using saved settings |
| R3-05 | Invalid/malformed/boundary/conflict cases | Expected ack or rejection and actual database/alert effect |
| R3-06 | Request status | Actual command UUID, timely reply, correct pending/discard counts |
| R3-07 | Offline versus stale | Real elapsed contact and valid-measurement ages around 180 seconds |
| R3-08 | Reconnect and backlog | Availability/restoration time, first resumed delivery, original report times, no duplicate rows |
| R3-09 | Lost application acknowledgement | Deliberately ignored/dropped stored ack, retry, one row, final queue removal |
| R3-10 | Overflow and restart | Pending IDs before/after, true oldest drop, discard count, volatile reset |
| R3-11 | Multiple devices | Separate identities, source/threshold isolation, no same-account collisions |
| R3-12 | Security negative checks | Wrong credentials/CA/hostname, cross-device topics, retained publication rejected |
| R3-13 | Cadence and recovery targets | Real 60-second samples, actual recovery time against the 30-second target |
| R3-14 | Long runs and external reproduction | Actual duration/source/interventions and an independent setup attempt |

For an offline test, stop all device communication for at least three real minutes. Do not let a still-connected device answer status requests during the contact-silence interval. For a stale-only test, demonstrate that contact can remain recent while valid measurements become old.

For a lost-ack test, distinguish the broker-level PUBACK from the application's `ack` payload. A debug option that ignores one matching stored ack is a firmware-side application fault. Record that fault layer.

For reconnect timing, Roles 1/5 must record when the broker is actually reachable again and when delivery resumes. Do not measure only the interval between retry log entries.

Test broker loss, backend loss, database loss, and WAN loss as separate cases. The Wokwi runtime or initial time sync can depend on Internet access. A local-publisher WAN test does not prove Wokwi runs offline.

Keep the simulator visible when required by its current execution behavior. Wokwi documents possible pauses when the VS Code simulator tab is hidden. Record pauses and interruptions in long-run results rather than counting planned wall time as verified uptime. Required 24-hour and seven-day trials remain open until completed with an explicit source.

## 17. Record useful logs without secrets

Print these fields for each relevant event:

- UTC event time and monotonic elapsed time when available.
- Boot ID, device ID, firmware version, and scenario.
- Report ID, original measurement time, values, and replay flag.
- Event type such as sampled, publish_attempt, stored_ack, retry, overflow_drop, reconnect, or status_reply.
- Pending count and discard count.
- A command UUID for status events.
- Error category and the failed step.

Never print passwords, private keys, the complete credentials file, or resolved Compose configuration. Mark a missing clock as unsynchronized instead of inventing UTC timestamps.

For each test, record the revision, setup, input/scenario, expected result, observed result, report/command IDs, fault layer, evidence path, and pass/fail/open status. Keep each report's data source explicit.

## 18. Troubleshoot by the failed step

| Symptom | Check and action |
|---|---|
| Dashboard works, firmware cannot reach MQTT | Check the gateway route and `host.wokwi.internal`; the Public Gateway cannot access the local server |
| DNS/TCP fails | Confirm the server and gateway run on the expected host; verify the selected host port and the host binding with Role 1 |
| TLS fails | Check synchronized UTC, matching server CA, hostname, certificate validity, and file access; keep certificate verification enabled |
| MQTT rejects login | Confirm the assigned device account belongs to that server; inspect broker logs without exposing credentials |
| Repeated connection replacement | Stop other clients using the same device account, including the local publisher |
| Publish fails before backend logs anything | Check local packet buffer, payload length, actual publish return value, and connection state |
| MQTT connects but no stored ack | Check subscriptions, exact topic/body identity, required fields, numeric types, ranges, UTC, retain flag, and backend/database logs |
| Reused report ID receives no ack | Compare the full original immutable data; fix ID generation or retry mutation |
| valid=false does not change metric cards | Expected behavior; inspect the stored history row and the preserved latest valid measurement |
| Status remains pending then times out | Confirm command subscription/callbacks, exact UUID echo, device ID, and reply before 15 seconds |
| Replayed high data does not trigger alerts | Expected behavior; send two current fresh high reports for live alert activation |
| Data exists but history chart is empty | Check room, selected time range, original measurement timestamp, and the chart's page limit |
| Firmware pauses during a duration test | Check simulator visibility/runtime behavior and record the interruption |
| Mac/Linux service cannot read TLS files | Review mounted file ownership/permissions with Role 1; this platform setup has not been accepted |
| Setup refuses to regenerate secrets | Restore the matching private backup for surviving database/certificate data; do not rotate credentials silently |

## 19. Prepare D2/D4 and the handoff

Review the existing [D2 bill of materials](Deliverable%20Submissions/D2_BILL_OF_MATERIALS%20By%20role%203.md) with Role 2. Its purchase notes describe the reference design only. Record differences between the reference board and the Wokwi model in D4.

For D4, provide the actual Wokwi diagram, toolchain configuration, and connection table. State which values are generated in firmware. If no I2C path is executed, mark that path as not simulated and explain the mock boundary. A decorative sensor image is not a tested driver.

Hand over these items to Roles 1, 4, and 5:

- Firmware source and pinned build configuration.
- Matching `diagram.json` and `wokwi.toml`.
- A private-config template containing placeholders only.
- Exact build/start instructions and installed dependency versions.
- Scenario/debug command descriptions and expected output.
- MQTT library/QoS/buffer settings and TLS/time-sync approach.
- Queue, reconnect, restart, and status behavior with known limits.
- First end-to-end report/ack/database evidence with matching IDs.
- Self-test results, unresolved faults, and gateway/access limitations.
- D2/D4 inputs and figures for the submission package.

Add code under `firmware/` through a branch coordinated with Role 1. Check `git status` and the staged file list before sharing. Generated `.pio/` output and the private secrets file must stay ignored.

Maintain firmware setup and integration instructions in the existing README, STATUS and this guide. Coordinate report and evidence handoff with Role 4; do not publish credentials, private keys or generated build output.

Keep `simulator/Iaq.Publisher/` available as a server test helper after firmware integration. Stop it for an overlapping device identity during the Wokwi demo. Do not remove `simulator/SetupTool/`; server initialization still uses it.

## 20. Final completion checklist

- [ ] The firmware builds from source on a receiving machine.
- [ ] The diagram and toolchain select the same ESP32-C3 board.
- [ ] Local gateway access and account entitlement are verified.
- [ ] UTC is synchronized before timestamped measurements begin.
- [ ] TLS verifies the actual hostname and CA.
- [ ] The correct device account authenticates and subscribes to ack/command.
- [ ] All telemetry fields, types, ranges, and `source=wokwi` match the backend.
- [ ] Sampling uses the 60-second cadence independently of retry/receive processing.
- [ ] One report ID matches across firmware, stored ack, database, and dashboard/API.
- [ ] Duplicate/conflict handling preserves immutable report data.
- [ ] The RAM queue holds at most 60 unique unacked reports and handles exact-ID acknowledgements.
- [ ] Overflow discards the oldest pending report and increments the counter.
- [ ] Restart clears volatile state and creates a new boot identity.
- [ ] Status replies echo the actual command UUID within 15 seconds.
- [ ] Replay preserves original measurement time and does not drive live alerts.
- [ ] Recovery timing, invalid data, per-metric alerts, and security checks have recorded results.
- [ ] Role 5 independently verifies the integrated version.
- [ ] Long-duration tests and external reproduction have honest pass/fail/open results.
- [ ] D2/D4 distinguish simulated, reference-only, and unverified work.
- [ ] Shared source/logs contain no real credentials or private keys.
- [ ] Unfinished items are listed with an owner and reproduction steps.

## Sources and version check

The implementation and README/STATUS were checked in the IOT_Group-3 checkout on 06 December 2026. Recheck payload validation, broker configuration, and endpoints after later commits. The project's only repository is https://github.com/Khanh170505/IOT_Group-3. If an example conflicts with its implementation, report the difference to Roles 1/2 before changing either side. External links below document tools only; they are not dependencies on another project repository.

External references were checked on 06 December 2026:

- [Wokwi networking](https://docs.wokwi.com/guides/esp32-wifi): gateway routes and the host hostname.
- [Wokwi for VS Code getting started](https://docs.wokwi.com/vscode/getting-started): extension activation and toolchains.
- [Wokwi project configuration](https://docs.wokwi.com/vscode/project-config): configuration files, paths, bundled gateway, and simulator visibility.
- [Wokwi PlatformIO projects](https://docs.wokwi.com/vscode/platformio): build outputs and board matching.
- [PubSubClient maintainer README](https://github.com/knolleary/pubsubclient/blob/master/README.md): maintenance status, QoS, and packet-buffer limits. This is an optional library reference, not an approved dependency selection.
