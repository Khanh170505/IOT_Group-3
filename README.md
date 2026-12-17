# Indoor Air Quality — Group 3

Simulation-only indoor air quality monitoring: temperature, humidity, estimated eCO2 and ENS160 AQI (1–5). The local MQTT publisher simulates device data; Mosquitto, the ASP.NET Core backend, PostgreSQL and the browser dashboard run as real services. Physical hardware is outside scope. Wokwi firmware/gateway integration remains open.

This repository contains source/configuration, five root Markdown guides, and the reviewed D3/D5 design reports. The root guides are this README, [STATUS.md](STATUS.md), and the guides for [Role 2](ROLE_2_IMPLEMENTATION_GUIDE.md), [Role 3](ROLE_3_IMPLEMENTATION_GUIDE.md), and [Role 5](ROLE_5_IMPLEMENTATION_GUIDE.md). Other course reports, reference documents, screenshots, historical execution evidence and private credentials are not included.

Use **https://github.com/Khanh170505/IOT_Group-3** as the team's only project repository. These instructions use files in this repository or private configuration generated on the receiving machine. No other project repository or unavailable document is required. The [device integration contract](#device-integration-contract) supplies the details needed by role 3; [STATUS.md](STATUS.md) lists ownership and open work. Role 3 should follow the [detailed firmware and Wokwi guide](ROLE_3_IMPLEMENTATION_GUIDE.md) for milestones, examples, tests and handoff.

## Role guides

| Role | Guide | Main output |
|---|---|---|
| 2. Requirements and integration | [ROLE_2_IMPLEMENTATION_GUIDE.md](ROLE_2_IMPLEMENTATION_GUIDE.md) | Reviewed requirements/contract, acceptance matrix, integration checkpoints and required D1/D6 outputs |
| 3. Simulation and firmware | [ROLE_3_IMPLEMENTATION_GUIDE.md](ROLE_3_IMPLEMENTATION_GUIDE.md) | Wokwi firmware, queue/retry/status behavior and reproducible device project |
| 5. Testing and presentation | [ROLE_5_IMPLEMENTATION_GUIDE.md](ROLE_5_IMPLEMENTATION_GUIDE.md) | Independent tests/Postman, actual evidence, D7/D8 and demo/slides/video |

Read your role guide after setup. Use the grading criteria in [Chapter 5, section 5.4.1](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view) for the week 12 team self-assessment. Exercise 5.3 includes self-assessment in the final milestone. Track progress in the [acceptance checklist](STATUS.md#integration-and-acceptance-checklist).

## Role 1 and Role 4 design reports

| Owner | Folder | Reviewed document |
|---|---|---|
| Role 1, Software lead | `role 1/` | [D3: system architecture](role%201/D3_SYSTEM_ARCHITECTURE.md) |
| Role 4, Database and documentation | `role 4/` | [D5: database design](role%204/D5_DATABASE_DESIGN.md) |

D3 describes components, deployment, interfaces, security and data flows. D5 documents the complete table dictionary, relationships, constraints/indexes, migrations, transactions and retention. Both were reviewed against the current source and SQL snapshot. They distinguish implemented design from pending firmware/acceptance. Docker was unavailable during the document review, so their publication does not claim new live-service/database or backup/restore results.

## Requirements

- Windows with PowerShell 7 (`pwsh`); Windows PowerShell 5.1 is unsupported.
- Docker Desktop running Linux containers, with Docker Compose available.
- .NET SDK 10.0.404 or a compatible later 10.0.4xx patch allowed by `global.json`, on PATH. Alternatively place a matching portable SDK in `.tools/dotnet`; use that executable wherever this guide says `dotnet`.
- OpenSSL available on PATH. Initialization also checks `C:/msys64/ucrt64/bin/openssl.exe` on Windows.
- Git and a browser. Python is needed only for the optional verification scripts.

The first setup needs network access to restore packages and download container images. The downloaded SDK, NuGet cache and database contents are not included in Git.

## 1. Clone and start

Start Docker Desktop first. Run from PowerShell 7:

```powershell
git clone https://github.com/Khanh170505/IOT_Group-3.git
Set-Location IOT_Group-3
pwsh -NoProfile -File ./scripts/Start-Local.ps1
```

`Start-Local.ps1` runs initialization, builds the backend and waits for the three services. Initialization generates random credentials and a private local CA/server certificate under `.secrets/`. The backend applies EF Core migrations and seeds `room-01` through `room-10` with thresholds and alert states.

Open **https://localhost:8443/**. Read `.secrets/ACCESS.md` locally for your operator login. Configure browser trust for `.secrets/ca.crt` as needed; never install/share a private key or disable TLS validation in the application. The health endpoint is **https://localhost:8443/healthz**.

MQTT/TLS listens on **localhost:8883**. PostgreSQL is accessible inside Docker only. The dashboard starts without measurements until a publisher or firmware sends them.

The Compose project is named `iaq-local`. An existing deployment from another checkout on the same machine uses the same ports and named volumes. Use one checkout at a time with its matching private configuration. If a database volume already exists but its credentials are missing, restore the original private configuration or use an isolated Docker environment; initialization refuses to silently replace its passwords.

## 2. Send simulated measurements

Keep the services running. In another PowerShell terminal, change to the repository root:

```powershell
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --scenario normal
```

The default interval is **60 seconds**; the first report is sent when the publisher starts. Select Room 01 in the dashboard. Use Ctrl+C to stop the publisher.

More scenarios:

```powershell
# Options and defaults.
dotnet run --project simulator/Iaq.Publisher -- --help

# Three high readings at the normal cadence.
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --scenario high --count 3

# Explicit accelerated test; this does not verify the 60-second requirement.
dotnet run --project simulator/Iaq.Publisher -- --device room-02 --scenario recovery --count 4 --interval 2

# Ten independently authenticated device identities.
dotnet run --project simulator/Iaq.Publisher -- --device all --scenario normal --count 2

# Reply to Request status without sending new telemetry.
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --listen-only --listen-seconds 120
```

Scenarios: `normal`, `high`, `recovery`, `invalid`, `malformed`, `replay`, `duplicate`. Output is explicitly labeled `source=local-publisher`. Do not run two publishers, or a publisher and Wokwi, with the same device identity simultaneously. The publisher holds up to 60 pending reports in RAM and removes a report after its matching stored acknowledgement; its reconnect attempts currently follow the measurement loop.

## 3. Use the dashboard

Sign in, select a room, review current values/source/timestamp, choose history filters, inspect the chart by pointer/touch/arrow keys, edit and save alert thresholds, or request device status. The interface is English with static metric artwork and no Motion control. Visually overlapping chart readings share one dot while each stored observation remains available for inspection.

Two fresh valid reports outside the configured limits activate an alert; two fresh normal reports clear it. Initial limits: temperature 18–30°C, humidity 30–70% RH, eCO2 <=1000 ppm, AQI <=3. Contact age and valid-measurement age are separate; the offline/stale threshold is 180 seconds. A status request times out after 15 seconds without a matching reply. Stored timestamps use UTC and the dashboard displays Asia/Ho_Chi_Minh time.

## 4. Verify the source and running services

Source-level checks do not require the running services:

```powershell
dotnet test tests/Iaq.Tests/Iaq.Tests.csproj
dotnet run --project simulator/BufferChecks/BufferChecks.csproj
```

### Integration and browser checks

The Python checks use a separate Docker Compose project. Run them sequentially from the repository root. They write measurements and change settings. Use Docker Compose 2.24.4 or later for the test override.

| Deployment | Project | HTTPS | MQTT over TLS | Credentials and certificates |
|---|---|---|---|---|
| Everyday use | `iaq-local` | 8443 | 8883 | `.secrets/` |
| Verification | `iaq-test` | 18443 | 18883 | `.secrets/test/` |

Each project has its own database, broker storage, encryption keys and network. A second checkout on the same Docker engine still shares these project names. Check the engine and existing projects first. If another checkout owns `iaq-test`, use its original workspace or a separate engine.

```powershell
docker context show
docker compose ls -a
pwsh -NoProfile -File ./tests/Verify-StackIsolation.ps1
pwsh -NoProfile -File ./scripts/Start-Local.ps1 -TestStack
python -c "import ssl, urllib.request as u; print(u.urlopen('https://localhost:18443/healthz', context=ssl.create_default_context(cafile='.secrets/test/ca.crt'), timeout=10).read().decode())"
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python scripts/verify_integration.py
python tests/browser_smoke.py
python tests/ui_polish_smoke.py
python scripts/verify_timing.py
```

The timing check needs about three uninterrupted minutes. Results go under `evidence/iaq-test/`. See the [Role 5 guide](ROLE_5_IMPLEMENTATION_GUIDE.md#4-reserve-devices-and-services) for device assignments.

### Disruptive checks

Reserve the test project first. These commands interrupt the backend and PostgreSQL and insert aged records to exercise cleanup. Never run them during a demonstration or duration trial on that project. Preserve any data you need before testing.

```powershell
python scripts/verify_integration.py --faults
python scripts/verify_persistence.py
```

If a check stops unexpectedly, restart the test services and confirm health before continuing. Stop the test project when finished. Stopping preserves its volumes.

```powershell
pwsh -NoProfile -File ./scripts/Start-Local.ps1 -TestStack -SkipBuild
python -c "import ssl, urllib.request as u; print(u.urlopen('https://localhost:18443/healthz', context=ssl.create_default_context(cafile='.secrets/test/ca.crt'), timeout=10).read().decode())"
pwsh -NoProfile -File ./scripts/Stop-Local.ps1 -TestStack
```

Omitting `-TestStack` targets the everyday project. Keep each database backup with its matching private directory in protected storage. If credentials are lost, restore the matching files before startup. Never copy everyday credentials into the test directory or use `down -v` to troubleshoot.

## 5. Stop, restart and troubleshoot

```powershell
pwsh -NoProfile -File ./scripts/Stop-Local.ps1
pwsh -NoProfile -File ./scripts/Start-Local.ps1 -SkipBuild

# Diagnose without printing resolved secrets.
docker compose --env-file .secrets/compose.env ps
docker compose --env-file .secrets/compose.env logs --tail 100 backend mosquitto postgres
```

Stopping preserves database/broker volumes and private configuration. Do not run `docker compose down -v` on data you need. Never commit or send `.secrets/`, resolved Compose environment output, database dumps or private keys. Back up private configuration separately together with the matching database.

If Docker is unreachable, start its Linux engine. If the chart is empty, start the publisher and check the selected room/time range. Certificate failures require the correct hostname and local CA. If setup finds surviving database data without the matching credentials, restore the private backup rather than inventing a new password.

## Source map and integration pointers

| Path | Purpose |
|---|---|
| `backend/Iaq.Api/` | Authentication, REST endpoints, MQTT ingestion, alerts, retention and dashboard |
| `backend/Iaq.Api/Persistence/` | Six-table model, mapping and authoritative EF Core migrations |
| `database/schema.sql` | SQL schema snapshot; startup uses EF migrations instead of manually importing this file |
| `simulator/SetupTool/` | Local credential generation |
| `simulator/Iaq.Publisher/` | MQTT simulation helper |
| `simulator/BufferChecks/` | Focused queue checks |
| `infra/`, `compose.yaml`, `scripts/` | Broker configuration, deployment and verification utilities |
| `tests/` | Unit tests and real-browser scripts |
| `role 1/D3_SYSTEM_ARCHITECTURE.md` | Role 1 architecture report |
| `role 4/D5_DATABASE_DESIGN.md` | Role 4 database report |

The database tables are `devices`, `measurements`, `threshold_settings`, `alert_states`, `alert_episodes`, and `status_requests`. Each report has a unique `(device_id, report_id)`. Ingestion stores measurements and alert changes transactionally, then acknowledges after commit. Hourly cleanup removes measurements older than seven days, closed alerts closed more than seven days ago and old status requests; latest snapshots, thresholds and active states remain separate.

MQTT topics: `iaq/v1/{device_id}/{telemetry,ack,command,status}`; retained messages are forbidden. Use the device integration contract below. Role 2 must review it against the source and maintain agreed changes here.

For future Wokwi integration, use `host.wokwi.internal:8883` through an authorized gateway, the selected device account and `.secrets/ca.crt`. Do not embed operator/backend accounts, other device passwords or the CA private key in firmware. Firmware/gateway execution is not implemented or accepted by this publisher.

## Device integration contract

This describes the current server implementation and awaits role 2's contract review. Report any difference between this section and the source before changing either side. All source links below point to files in this repository:

| Source | Behavior |
|---|---|
| [Telemetry.cs](backend/Iaq.Api/Domain/Telemetry.cs) | Required fields, ranges, freshness, duplicate comparison, JSON options and thresholds |
| [StrictUtcConverter.cs](backend/Iaq.Api/Domain/StrictUtcConverter.cs) | Accepted UTC timestamps |
| [Ingestion.cs](backend/Iaq.Api/Services/Ingestion.cs) | Stored ack, immutable report identity, latest/alerts and status matching |
| [MqttWorker.cs](backend/Iaq.Api/Services/MqttWorker.cs) | Routing, QoS and TLS handling |
| [DeviceEndpoints.cs](backend/Iaq.Api/Services/DeviceEndpoints.cs) | HTTP routes, history bounds and status timeout |
| [mosquitto.conf](infra/mosquitto/mosquitto.conf) | Broker limits, retained policy and effective client identity |

### Identity and topics

The server registers `room-01` through `room-10`. Start with one assigned identity and its device MQTT account. Generate private credentials locally or request only that account and the public CA from the server owner.

| Firmware direction | Topic for room-01 | Purpose |
|---|---|---|
| Publish | `iaq/v1/room-01/telemetry` | Measurement |
| Subscribe | `iaq/v1/room-01/ack` | Database storage acknowledgement |
| Subscribe | `iaq/v1/room-01/command` | Status request |
| Publish | `iaq/v1/room-01/status` | Correlated status reply |

Use verified TLS on port `8883` and `retain=false`. The broker rejects retained publications. Backend ack/command publications use QoS 1; document the firmware library's actual QoS. A broker PUBACK does not confirm database storage.

The broker uses the authenticated username as the effective client ID. Do not run two clients with the same account, including publisher plus firmware. Restore ack/command subscriptions after reconnect as required by the session configuration.

### Telemetry

All eleven fields are required. Names are case-sensitive snake_case. Extra fields, quoted numbers and wrong types are rejected. This is a shape example: replace its ID and timestamp with a unique ID and synchronized UTC for each new measurement.

```json
{
	"device_id": "room-01",
	"report_id": "room-01-example-boot1-000001",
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

| Field | Accepted value |
|---|---|
| `device_id` | Registered identity matching the topic |
| `report_id` | Nonblank string, at most 96 characters; unique per device for each new report |
| `measured_at` | Original ISO 8601 UTC time with `T` and suffix `Z` or `+00:00`; at most five seconds in the future |
| `temperature_c` | Finite number in [-40, 85] |
| `humidity_rh` | Finite number in [0, 100] |
| `eco2_ppm` | Integer in [400, 65000] |
| `aqi` | Integer in [1, 5] |
| `valid` | JSON boolean |
| `source` | `wokwi` for Wokwi firmware; `local-publisher` for the C# helper |
| `replayed` | `false` on first delivery; `true` on retry or queued redelivery |

Keep integer fields as integer JSON tokens. The payload limit is 16 KiB and broker packet limit is 20 KiB. A firmware library's buffer can be smaller; test its complete-packet capacity.

`valid=false` with valid structure/ranges is stored and acknowledged but cannot become latest or drive alerts. Malformed, out-of-range, retained or mismatched reports receive no stored ack.

Fresh alert evidence requires valid, nonreplayed data newer than the latest valid measurement, with age at ingress at most 90 seconds. Valid older/replayed data can be stored and can advance latest if its original time is newer, but cannot drive live alert streaks. Latest never moves backward.

### Stored acknowledgement, retries and the queue

The server publishes this only after database commit:

```json
{
	"device_id": "room-01",
	"report_id": "room-01-example-boot1-000001",
	"status": "stored",
	"duplicate": false,
	"stored_at": "2026-12-06T10:00:00.123456Z"
}
```

Remove only the exact pending report ID after a matching device ack with `status=stored`. Handle duplicate/out-of-order acks. Local publish success must not remove a report.

Retries preserve device ID, report ID, measurement time, values, validity and source. Only `replayed` can change. Identical stored reports receive `duplicate=true` with the original storage time. Conflicting data under the same ID receives no ack. New boot identities prevent new samples from reusing old report IDs.

Keep at most 60 unique unacked reports in RAM. On overflow, drop the oldest pending report and increment the discard counter. Reboot clears the RAM queue/counter. Sample every 60 seconds independently of retries, receive processing and bounded backlog delivery. The 30-second resume target requires actual firmware verification; the helper does not establish it.

### Status command and reply

The backend persists a pending request, then sends:

```json
{
	"command_id": "b23ed180-28df-4a0b-87e1-5f26705bef63",
	"action": "status"
}
```

Reply on the device's status topic with the actual command UUID unchanged:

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

Use a nonblank state of at most 96 characters, current pending `buffer_size` in [0, 60] and nonnegative `discard_count` since boot. The reply must match a known unanswered command/device and arrive less than 15 seconds after request creation. The first accepted reply cannot be overwritten. Status updates contact and its snapshot, not the latest measurement time.

### Alerts and API inspection

Thresholds stay on the server. There is no threshold-setting firmware command; `status` is the implemented action. Normal limits are inclusive. Two fresh breaches activate an alert and two fresh normal reports clear it. Invalid/nonfresh newly stored reports reset pending counts but preserve active alerts. Exact duplicates do not change streaks. A threshold edit resets pending counts only for changed metrics.

Replayed backlog can reset pending alert streaks when interleaved with live reports. Preserve replay metadata and coordinate test expectations with roles 1/2.

| HTTP endpoint | Use after login |
|---|---|
| `GET /api/devices` | Device list, contact time, source and offline/stale state |
| `GET /api/devices/{id}/latest` | Latest valid reading, active alerts and last status |
| `GET /api/devices/{id}/history` | UTC `from`/`to`, maximum seven-day range, `page>=1`, `pageSize` 1..500 |
| `GET /api/devices/{id}/alerts` | Current alerts and bounded recent history |
| `GET/PUT /api/devices/{id}/settings` | Read/save server-side thresholds |
| `POST /api/devices/{id}/status` | Create request; HTTP 202 with command ID when published |
| `GET /api/devices/{id}/status/{commandId}` | Poll pending/replied/timeout and the matched reply |

APIs use operator cookie authentication. `GET /api/session` supplies a CSRF token for state-changing requests, including login/logout. Send `X-CSRF-TOKEN` and refresh it after login/logout. Use the dashboard for the first integration check. Firmware submits telemetry through MQTT, not an HTTP measurement-write endpoint.

### Role 3 implementation sequence

1. Start the server and verify one C# publisher report, then stop that device's publisher.
2. Verify Wokwi gateway/account access and the broker route. A public web gateway cannot reach this local deployment.
3. Create an ESP32-C3 project under a proposed `firmware/` directory. That directory is not implemented yet.
4. Synchronize UTC, verify TLS, authenticate and subscribe to ack/command.
5. Send one current `source=wokwi` report. Match its ID across serial, stored ack, database/API and dashboard.
6. Retry the same payload. Confirm one stored row and a duplicate ack.
7. Implement independent sampling/reconnect timers, a bounded queue and exact-ID ack handling.
8. Add status replies and deterministic normal/high/recovery/invalid scenarios.
9. Test disconnect/reconnect, replay, lost ack, overflow, reboot, metric boundaries and device isolation with role 5.
10. Deliver source, pinned build configuration, `diagram.json` and `wokwi.toml` with matching board/build paths. These files remain future outputs.
11. Record actual tests and update README/STATUS with setup changes and limitations. Keep README, STATUS and all role guides consistent with the accepted implementation.

Role 2 maintains this contract with roles 1/3. No separate unavailable project document is needed to start. D3/D5 are available in the role folders; the remaining reports/presentation material marked pending in STATUS are future submission outputs.
