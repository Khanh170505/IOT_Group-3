# Indoor Air Quality — Group 3

Simulation-only indoor air quality monitoring: temperature, humidity, estimated eCO2 and ENS160 AQI (1–5). The local MQTT publisher simulates device data; Mosquitto, the ASP.NET Core backend, PostgreSQL and the browser dashboard run as real services. Physical hardware is outside scope. Wokwi firmware/gateway integration remains open.

Start with [project status and ownership](STATUS.md), [verification results](VERIFICATION.md) and [D1 requirements](role%202/D1_REQUIREMENTS.md). The role guides below describe each teammate's work. Keep private credentials and raw test logs out of Git.

Use **https://github.com/Khanh170505/IOT_Group-3** as the team's only project repository. These instructions use files in this repository or private configuration generated on the receiving machine. No other project repository or unavailable document is required. The [D6 interface specification](role%202/D6_INTERFACE_SPECIFICATION.md) supplies the details needed by role 3; [STATUS.md](STATUS.md) lists ownership and open work. Role 3 should follow the [detailed firmware and Wokwi guide](ROLE_3_IMPLEMENTATION_GUIDE.md) for milestones, examples, tests and handoff.

## Role guides

| Role | Guide | Main output |
|---|---|---|
| 2. Requirements and integration | [ROLE_2_IMPLEMENTATION_GUIDE.md](ROLE_2_IMPLEMENTATION_GUIDE.md) | Reviewed requirements/contract, acceptance matrix, integration checkpoints and required D1/D6 outputs |
| 3. Simulation and firmware | [ROLE_3_IMPLEMENTATION_GUIDE.md](ROLE_3_IMPLEMENTATION_GUIDE.md) | Wokwi firmware, queue/retry/status behavior and reproducible device project |
| 4. Database and documentation | [ROLE_4_IMPLEMENTATION_GUIDE.md](ROLE_4_IMPLEMENTATION_GUIDE.md) | D5, recovery drill, report and handover package |
| 5. Testing and presentation | [ROLE_5_IMPLEMENTATION_GUIDE.md](ROLE_5_IMPLEMENTATION_GUIDE.md) | Independent tests/Postman, actual evidence, D7/D8 and demo/slides/video |

Read your role guide after setup. Use the grading criteria in [Chapter 5, section 5.4.1](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view) for the week 12 team self-assessment. Exercise 5.3 includes self-assessment in the final milestone. Track progress in the [acceptance checklist](STATUS.md#integration-and-acceptance-checklist).

## Role 1 and Role 4 design reports

| Owner | Folder | Reviewed document |
|---|---|---|
| Role 1, Software lead | `role 1/` | [D3: system architecture](role%201/D3_SYSTEM_ARCHITECTURE.md) |
| Role 4, Database and documentation | `role 4/` | [D5: database design](role%204/D5_DATABASE_DESIGN.md) |

D3 describes components, deployment, interfaces, security and data flows. D5 documents the complete table dictionary, relationships, constraints/indexes, migrations, transactions and retention. Both were reviewed against the current source and SQL snapshot. They distinguish implemented design from pending firmware/acceptance. See the [verification register](VERIFICATION.md) for later live database and recovery checks.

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

## Device integration contract

Use the [D6 interface specification](role%202/D6_INTERFACE_SPECIFICATION.md) for MQTT topics, payloads, retry rules, HTTP requests and error responses. Role 2 maintains the contract with the implementation owners.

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
