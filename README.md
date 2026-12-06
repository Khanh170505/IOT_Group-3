# Indoor Air Quality — Group 3

Simulation-only indoor air quality monitoring: temperature, humidity, estimated eCO2 and ENS160 AQI (1–5). The local MQTT publisher simulates device data; Mosquitto, the ASP.NET Core backend, PostgreSQL and the browser dashboard run as real services. Physical hardware is outside scope. Wokwi firmware/gateway integration remains open.

This repository contains source/configuration and exactly two Markdown documents: this guide and [STATUS.md](STATUS.md). It excludes reports, reference documents, screenshots, historical execution evidence and private credentials.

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

Optional Python/browser checks require the initialized running stack and modify test data/thresholds. Use a dedicated demo environment and run these commands sequentially:

```powershell
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python scripts/verify_integration.py
python scripts/verify_persistence.py
python tests/browser_smoke.py
python tests/ui_polish_smoke.py
python scripts/verify_timing.py
```

Persistence checks restart backend/database services; integration with `--faults` also interrupts services. Timing verification waits approximately three real minutes. Each run writes its own ignored `evidence/` output. New runs are necessary for independent acceptance; the repository does not include past execution evidence.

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

The database tables are `devices`, `measurements`, `threshold_settings`, `alert_states`, `alert_episodes`, and `status_requests`. Each report has a unique `(device_id, report_id)`. Ingestion stores measurements and alert changes transactionally, then acknowledges after commit. Hourly cleanup removes measurements older than seven days, closed alerts closed more than seven days ago and old status requests; latest snapshots, thresholds and active states remain separate.

MQTT topics: `iaq/v1/{device_id}/{telemetry,ack,command,status}`; retained messages are forbidden. Wire fields use exact snake_case, numeric values and UTC timestamps. Payload definitions and validation are in `backend/Iaq.Api/Domain/Telemetry.cs` and `backend/Iaq.Api/Services/Ingestion.cs`; routing is in `MqttWorker.cs` and `DeviceEndpoints.cs`. Role 2 still needs to finalize the external contract.

For future Wokwi integration, use `host.wokwi.internal:8883` through an authorized gateway, the selected device account and `.secrets/ca.crt`. Do not embed operator/backend accounts, other device passwords or the CA private key in firmware. Firmware/gateway execution is not implemented or accepted by this publisher.
