# D3: system architecture

Project: Indoor Air Quality Monitoring, Group 3. Owner: Role 1, Software lead. Edition: simulation-only. Reviewed on 20 December 2026.

This document describes the implemented server architecture and the simulated firmware path. It is a standalone D3 report for [IOT_Group-3](https://github.com/Khanh170505/IOT_Group-3). All project references below are in this repository.

## 1. Scope and review status

The system handles temperature, humidity, estimated eCO2 and ENS160 AQI on a 1–5 scale. The device generates simulated readings. Mosquitto, ASP.NET Core, PostgreSQL and the browser dashboard are real software services.

Physical hardware purchase, assembly, real sensor drivers, calibration and electrical validation are outside scope. Fan control, email notifications, predictive AI and a separate mobile application are not implemented.

[ESP32-C3 firmware](../firmware/src/main.cpp) generates mock readings. It connects to Wokwi-GUEST, synchronizes UTC via NTP and uses the configured CA and device account to reach Mosquitto through a local gateway. The gateway and simulation run outside Docker. A build alone cannot confirm the route, trust chain or delivery timing.

The [verification register](../VERIFICATION.md) distinguishes device results from server tests. The C# publisher and Python test clients use the same broker contract with source `local-publisher`. Firmware reports use `wokwi`. Broker access control relies on the authenticated device identity.

## 2. Architecture objectives and decisions

| Decision | Purpose and boundary |
|---|---|
| Local server deployment | Keep broker, database and application on the demo machine; initial tool/image downloads can need Internet |
| MQTT over TLS | Two-way telemetry, stored acknowledgements and status commands with per-device topic permissions |
| ASP.NET Core backend | Central validation, authentication, API, alerts and transactional ingestion |
| PostgreSQL with EF Core | Durable reports/settings/state, migrations, identity uniqueness and indexed history |
| Application stored ack | Confirm database commit; broker delivery confirmation alone does not establish storage |
| Plain HTML/CSS/JavaScript dashboard | Serve UI assets with the API, use the browser directly and avoid a CDN dependency |
| Mock device values | Exercise software scenarios reproducibly without physical sensor claims |
| Separate local publisher | Exercise the server without a gateway and keep source labels explicit |

The backend and local helper target .NET 10. The backend project references Npgsql/EF Core 10.0.4 and MQTTnet 4.3.7.1207. Compose specifies PostgreSQL 17 and Mosquitto 2 images. [global.json](../global.json) specifies the host SDK. These are configuration facts, not a cross-platform acceptance result.

### Alternatives and operating limits

One device publishes a small report each minute and receives status requests between samples. MQTT subscriptions let the backend send a command immediately. HTTP polling would add periodic requests or make the operator wait for the next poll. QoS 1 permits duplicates. The report key and a separate stored acknowledgement cover retry and database commit. A Wi-Fi simulation fits the local network and the small traffic volume. A battery radio and a separate gateway would add equipment without testing another requirement.

PostgreSQL keeps report uniqueness, latest state and alert changes in one transaction. A flat file would require separate concurrency and recovery logic. Local Compose avoids a paid cloud account, service quotas and a mandatory WAN route for the backend. The deployment still depends on PostgreSQL-specific SQL, EF migrations and a licensed simulator for firmware runs. A database change requires migration work. The C# publisher can rehearse the server without Wokwi but cannot establish firmware behaviour.

## 3. Four layers and simulation boundary

```mermaid
flowchart TD
    subgraph Devices["1. Device layer"]
        W["ESP32-C3 in Wokwi"]
        P["Local C# publisher: existing server test helper"]
    end
    subgraph Connectivity["2. Connectivity layer"]
        G["Wokwi gateway on host"]
        L["Host loopback and Docker bridge network"]
    end
    subgraph Services["3. Server layer"]
        M["Mosquitto: MQTT over TLS"]
        A["ASP.NET Core: ingestion, API and alerts"]
        D[("PostgreSQL: reports and persistent state")]
    end
    subgraph Application["4. Application layer"]
        B["Browser: static English dashboard"]
    end
    W <-->|"Simulated Wi-Fi, MQTT/TLS"| G
    G <-->|"TCP forwarding, MQTT/TLS"| L
    P <-->|"MQTT/TLS over TCP"| L
    L <-->|"MQTT/TLS over TCP"| M
    M <-->|"MQTT/TLS over TCP"| A
    A <-->|"PostgreSQL over private Docker network"| D
    B <-->|"HTTPS: REST, cookie and CSRF"| A
```

The diagram shows alternate producers. Stop one before connecting another with the same identity. Mock readings bypass physical sensors and I2C.

The firmware targets one sample per 60 seconds and checks reconnect and retry timers at five-second intervals. It holds up to 60 unacknowledged reports in RAM. On overflow it drops the oldest and counts the discard. Restart clears RAM. A retry retains the original report ID and measurement time and marks replay. MQTT delivery alone cannot remove a report. The application must acknowledge storage for that device and report. Serial test commands can inject additional samples outside the regular cadence.

## 4. Components and source ownership

| Component | Main source | Responsibility |
|---|---|---|
| Application startup/security | [Program.cs](../backend/Iaq.Api/Program.cs) | Dependency registration, migrations/seeding, cookies, CSRF, login limit, health and endpoints |
| MQTT worker | [MqttWorker.cs](../backend/Iaq.Api/Services/MqttWorker.cs) | Verified TLS, subscriptions, telemetry/status dispatch and post-commit ack publication |
| Ingestion | [Ingestion.cs](../backend/Iaq.Api/Services/Ingestion.cs) | Device locking, validation, duplicate handling, storage, latest/alerts and status matching |
| Domain rules | [Telemetry.cs](../backend/Iaq.Api/Domain/Telemetry.cs), [Streak.cs](../backend/Iaq.Api/Domain/Streak.cs) | Wire rules, threshold checks, freshness and two-report transitions |
| API routes | [DeviceEndpoints.cs](../backend/Iaq.Api/Services/DeviceEndpoints.cs) | Device list, latest/history/alerts, settings and status request/result |
| Persistence | [IaqDb.cs](../backend/Iaq.Api/Persistence/IaqDb.cs), [Entities.cs](../backend/Iaq.Api/Persistence/Entities.cs) | Tables, keys/indexes, seeding and row locking; detailed in D5 |
| Cleanup | [Retention.cs](../backend/Iaq.Api/Services/Retention.cs) | Hourly deletion of expired measurements, closed alerts and old requests |
| Dashboard | [index.html](../backend/Iaq.Api/wwwroot/index.html), [app.js](../backend/Iaq.Api/wwwroot/app.js), [styles.css](../backend/Iaq.Api/wwwroot/styles.css), [visuals.js](../backend/Iaq.Api/wwwroot/visuals.js) | Login, room selection, metrics, charts, thresholds, alerts and status |
| Broker | [mosquitto.conf](../infra/mosquitto/mosquitto.conf) | TLS listener, authentication, topic policy, retained-message prohibition and message limits |
| Deployment | [compose.yaml](../compose.yaml), [Dockerfile](../backend/Iaq.Api/Dockerfile) | Images, private network, volumes, loopback ports and backend build/runtime |
| Setup/publisher | [SetupTool](../simulator/SetupTool/Program.cs), [publisher](../simulator/Iaq.Publisher/Program.cs) | Local private account generation and labeled test measurements |

Role 1 owns server/dashboard/integration and D3. Role 4 owns persistence and [D5](D5_DATABASE_DESIGN%20By%20role%204.md). Role 2 reviews requirements/contracts. Role 3 supplies firmware/Wokwi. Role 5 performs independent acceptance.

## 5. Deployment topology

| Service or client | Endpoint/network | Persistent/configuration data |
|---|---|---|
| Browser on demo host | `https://localhost:8443/` | Secure session cookie, backend-served assets |
| Local device helper | `localhost:8883` | One device account and the server CA |
| Wokwi through a local gateway | `host.wokwi.internal:8883` | Device-specific private configuration and CA; route requires verification |
| Backend container | HTTPS 8443 internally; MQTT host `mosquitto`; database host `postgres:5432` | DataProtection keys and mounted TLS files |
| Mosquitto container | TLS 8883 internally | Broker persistence and read-only account/ACL/TLS mounts |
| PostgreSQL container | Port 5432 on the Docker network only | `postgres-data` volume |

The [Phase 6 demo](../RELEASE.md) uses project `iaq-p6`, HTTPS 38443, MQTT/TLS 38883 and `.secrets/p6/`. The isolated regression stack uses `iaq-test`, 18443, 18883 and `.secrets/test/`. The table shows the default deployment.

Compose names the project `iaq-local` and uses bridge network `iaq`. Host bindings are `127.0.0.1:8443` and `127.0.0.1:8883`. PostgreSQL has no published host port. Other devices on the LAN do not automatically have access.

Named volumes are `postgres-data`, `mosquitto-data` and `dataprotection-keys` under the Compose project. Stopping services preserves these volumes. Two checkouts on the same Docker engine can share the same project volumes/ports and are not isolated deployments.

Private credentials, CA/server certificates and keys live in the ignored `.secrets/` directory generated on each receiving machine. The CA private key is not mounted into application services. A shared-server route needs Role 1's explicit network/TLS configuration; Wokwi's host alias refers to the gateway machine, not another teammate's laptop.

## 6. Interfaces

### MQTT device interface

Topics are `iaq/v1/{device_id}/telemetry`, `/ack`, `/command` and `/status`. A device publishes telemetry/status and subscribes to ack/command. The backend has the inverse permissions. The broker uses the authenticated username as the effective client ID, so a helper and firmware must not share the same device account concurrently.

Wire JSON uses exact snake_case names, required fields, strict numeric types and explicit UTC timestamps. Telemetry has ten fields: device_id, report_id, measured_at, temperature_c, humidity_rh, eco2_ppm, aqi, valid, source and replayed. Payloads are limited to 16 KiB; broker packets to 20 KiB. Firmware must also respect its library's buffer.

Backend publications use QoS 1. Role 3 must document its library's actual QoS support. All publications use retain=false; the broker rejects retained publishing. The application stored acknowledgement confirms commit independently of MQTT broker acknowledgements.

The current contract and examples are in [D6 interface specification](D6_INTERFACE_SPECIFICATION%20By%20role%205.md). Role 5 verifies the examples and prepares the final D6 submission.

### HTTPS operator interface

`GET /api/session`, `POST /api/login` and `POST /api/logout` manage the operator session. Protected device routes expose list, latest, bounded history, alerts, thresholds and correlated status requests/results. `GET /healthz` probes database/MQTT availability. There is no HTTP measurement-submission endpoint bypassing MQTT.

API access uses cookies, not a bearer token. State-changing API requests, including login/logout, require the CSRF cookie/token pair with `X-CSRF-TOKEN`. The UI refreshes session state after authentication changes.

History defaults to the last 24 hours, supports a range of at most seven days and page sizes 1..500. It orders by measured_at then ID. These bounds protect individual queries; they are not stress-test throughput claims.

## 7. Telemetry and stored-ack sequence

```mermaid
sequenceDiagram
    participant Device as Device or labeled publisher
    participant Broker as Mosquitto
    participant API as MQTT worker and ingestion
    participant DB as PostgreSQL
    participant UI as Dashboard
    Device->>Broker: Telemetry with stable report_id
    Broker->>API: Authenticated device topic
    API->>DB: Begin transaction and lock device row
    API->>DB: Check identity and existing report
    alt New acceptable report
        API->>DB: Store report, latest and applicable alert changes
    else Identical retry
        API->>DB: Preserve existing report and alert state
    end
    API->>DB: Commit accepted transaction
    API->>Broker: Stored ack after commit
    Broker->>Device: Match device_id and report_id
    UI->>API: Authenticated latest and alerts reads
    API->>DB: Read consistent response snapshot
    API-->>UI: Values, source, timestamps and state
```

The accepted path above excludes malformed/conflicting reports, which receive no stored ack. The backend records receipt time separately from the original measurement time and proposed storage time.

The acknowledgement sender runs separately from the MQTT receive callback through a bounded 256-entry channel. If publication fails or the ack channel is full, the stored row remains. The server records storage time at PostgreSQL microsecond precision so duplicate acknowledgements return the same timestamp. A later device retry can recover a missed ack through duplicate recognition. The firmware must keep a report until the exact matching application ack arrives.

## 8. Latest values, alerts and thresholds

Fresh alert evidence is valid, nonreplayed, newer than the latest valid measurement, no more than 90 seconds old at ingress and no more than five seconds in the future. A newer valid replay can update latest but cannot activate or clear live alerts. Historical data never moves latest backward.

Each device has server-side thresholds and four per-metric alert states. Default normal ranges are temperature 18..30 C, humidity 30..70 percent RH, estimated eCO2 <=1000 ppm and AQI <=3. Normal boundaries are inclusive.

Two fresh breaches activate an alert; two fresh normal reports clear it. Invalid/nonfresh newly stored data resets pending counts while preserving active alerts. Exact duplicates leave streaks unchanged. Updating a threshold resets pending counts for changed metrics; it does not immediately clear an active alert.

The firmware does not receive threshold-setting commands. Saved settings are confirmed by the backend/API/UI. See [D5](D5_DATABASE_DESIGN%20By%20role%204.md) for persistent state and transaction details.

## 9. Device status and liveness

The operator requests status through the API. The backend stores a command UUID before publishing action=status to that device. The device queues up to 16 status requests and publishes outside the MQTT callback. A full queue logs the dropped request. Firmware replies with the same UUID, device identity, state, current buffer_size, discard_count and source.

The first matching pending reply is accepted if received less than 15 seconds after request creation. An expired/unknown/wrong-device reply does not complete that request. If MQTT publication fails, the request is removed and the API returns a dependency error rather than an accepted phantom command.

Contact time and latest valid measurement time are separate. A status reply or identified invalid input can refresh contact without refreshing the measurement. Offline/stale use their respective ages at a 180-second cutoff. Active alerts survive loss of fresh data.

## 10. Dashboard behavior

The backend serves a static English dashboard with en-GB formatting and Asia/Ho_Chi_Minh display times. Current/alert reads repeat approximately two seconds after each completed poll; request duration also affects the actual interval. History/settings load separately.

The client cancels obsolete requests and uses authentication/device context checks to prevent an old response replacing a newly selected room. Logout and failed room-list reload clear prior room values and chart state.

Metric artwork is static. Decorative animation and the Motion control are removed. Charts support pointer/touch/keyboard inspection and break lines at invalid records or gaps over two minutes. Close visual markers share a dot, while line data, stored records and individual keyboard inspection remain available. Missing readings are not replaced with zero.

## 11. Security configuration

- MQTT and HTTPS use local CA/server certificates. Backend/publisher validation checks the chain and hostname.
- Each device has separate random credentials and exact topic ACLs. Anonymous broker access is disabled.
- The operator password is verified against an ASP.NET password hash. The cookie is Secure, HttpOnly and SameSite Strict, with an eight-hour non-sliding lifetime.
- API mutations use antiforgery protection. Login has a five-request, one-minute rate limit per remote IP.
- PostgreSQL is internal to Docker. Browser code receives no MQTT or database password.
- Backend runtime uses a nonroot container user. Private configuration and generated output stay outside Git.
- DataProtection keys persist across restarts. Preserve their private volume as part of deployment recovery.

These describe configured controls. Independent security acceptance is Role 5 work. Unix TLS mount permissions, container architecture and certificate trust must be checked before claiming Mac/Linux reproduction; Windows is the verified setup baseline.

## 12. Failure and recovery behavior

| Failure | Implemented response or required firmware action |
|---|---|
| Malformed/out-of-range input | No stored measurement/ack; identified contact can update and pending streaks reset |
| Duplicate ID, different immutable payload | Preserve original data; no stored ack for conflict |
| Database transaction failure | No stored ack for uncommitted work; firmware retains the report |
| Ack lost after commit | Same original retry is deduplicated and acknowledged again |
| Broker connection loss | Backend retries its connection; firmware checks its reconnect timer |
| Old/replayed backlog | Store eligible history, never roll latest backward or drive live streaks |
| Backend restart | Apply migrations/seed, restore persistent state and resume MQTT subscriptions |
| Stale/offline device | Show separate freshness/liveness and preserve active alerts |
| Missing credentials with surviving data | Initialization refuses silent replacement; restore the matched private backup |

The C# helper attempts reconnection within its measurement loop. It does not establish the firmware's 30-second resumption target. A configured retry interval is not a measured recovery result.

## 13. Operation and verification boundaries

Use [README](../README.md) for startup, shutdown and dependencies. Startup initializes private configuration, starts Compose, applies EF migrations and seeds ten identities. Stopping preserves volumes. First setup can need Internet for tools, packages, images and Wokwi/time synchronization.

Existing unit, integration, persistence, timing and browser scripts are available. Roles 2/5 map them to requirements and record actual results. Do not run shared-service tests concurrently. The role guides explain fault scope and source limits:

- [Role 2](../ROLE_2_IMPLEMENTATION_GUIDE.md): requirements and contract review.
- [Role 3](../ROLE_3_IMPLEMENTATION_GUIDE.md): actual firmware and gateway integration.
- [Role 5](../ROLE_5_IMPLEMENTATION_GUIDE.md): independent acceptance and presentation.

Role 1 [verified the Wokwi path](../VERIFICATION.md#combined-handoff) and repeated it on the combined build. Independent Role 5 acceptance, the duration trials, cross-platform checks and external reproduction remain open.

## 14. Document maintenance

Update this D3 after an agreed architecture, deployment, source boundary or interface change. Role 1 reviews the technical description with Roles 2/3/4 and the accepted test version. Keep [D5](D5_DATABASE_DESIGN%20By%20role%204.md), README and STATUS consistent. The document is an implemented-design description, not a certificate of final course acceptance.
