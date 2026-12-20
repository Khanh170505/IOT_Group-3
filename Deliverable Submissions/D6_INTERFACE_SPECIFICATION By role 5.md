# D6: Interface specification

Role 2 prepared the original v0.1 contract on 17 December 2026. Role 5 now owns the submission, including a runnable Postman collection and a sanitized environment. [Role 1 verified Wokwi](../VERIFICATION.md) on 20 December. See the [independent results](#postman-handoff) for the merged revision.

Use the [MQTT interface](#mqtt-interface) for device traffic and the [HTTP API](#http-api) for dashboard and operator requests. The API has no telemetry write route.

## Connection settings

| Deployment | HTTPS origin | MQTT over TLS | Private directory |
|---|---|---|---|
| Wokwi test | `https://localhost:28443` | `localhost:28883` | `.secrets/` in a dedicated checkout |
| Demo | `https://localhost:38443` | `localhost:38883` | `.secrets/p6/` |
| Everyday | `https://localhost:8443` | `localhost:8883` | `.secrets/` |
| Isolated tests | `https://localhost:18443` | `localhost:18883` | `.secrets/test/` |

Follow [setup](../README.md#1-clone-and-start) or [test setup](../README.md#integration-and-browser-checks). Use the selected deployment's `ca.crt` to verify the server and `ACCESS.md` for operator access. MQTT uses separate device accounts. Ports bind to host loopback. In Wokwi, use `host.wokwi.internal` with the selected MQTT port through a gateway that reaches the host. Verify the route before claiming firmware connectivity.

## Implementation references

| Source | Behavior |
|---|---|
| [Telemetry.cs](../backend/Iaq.Api/Domain/Telemetry.cs) | Required fields, ranges, freshness, duplicate comparison, JSON options and thresholds |
| [StrictUtcConverter.cs](../backend/Iaq.Api/Domain/StrictUtcConverter.cs) | Accepted UTC timestamps |
| [Ingestion.cs](../backend/Iaq.Api/Services/Ingestion.cs) | Stored ack, immutable report identity, latest/alerts and status matching |
| [MqttWorker.cs](../backend/Iaq.Api/Services/MqttWorker.cs) | Routing, QoS and TLS handling |
| [DeviceEndpoints.cs](../backend/Iaq.Api/Services/DeviceEndpoints.cs) | HTTP routes, history bounds and status timeout |
| [mosquitto.conf](../infra/mosquitto/mosquitto.conf) | Broker limits, retained policy and effective client identity |
| [Program.cs](../backend/Iaq.Api/Program.cs) | Session, login, logout, authorization and health |
| [HistoryWindow.cs](../backend/Iaq.Api/Domain/HistoryWindow.cs) | Query time defaults and bounds |

## MQTT interface

### Identity and topics

The server registers `room-01` through `room-10`. Start with one assigned identity and its device MQTT account. Give firmware only its assigned MQTT credentials and the public CA certificate. Never embed the CA private key, operator credentials or another account.

| Firmware direction | Topic for room-01 | Purpose |
|---|---|---|
| Publish | `iaq/v1/room-01/telemetry` | Measurement |
| Subscribe | `iaq/v1/room-01/ack` | Database storage acknowledgement |
| Subscribe | `iaq/v1/room-01/command` | Status request |
| Publish | `iaq/v1/room-01/status` | Correlated status reply |

Use verified TLS on the selected MQTT port and `retain=false`. The broker rejects retained publications. The backend subscribes to telemetry and status and publishes acknowledgements and commands at quality of service (QoS) 1. The C# publisher requests QoS 1. Record the actual firmware QoS during integration. A broker PUBACK does not confirm database storage.

The broker uses the authenticated username as the effective client ID. Do not run two clients with the same account, including publisher plus firmware. Restore ack/command subscriptions after reconnect as required by the session configuration.

### Telemetry

All ten fields are required. Names are case-sensitive snake_case. Extra fields, quoted numbers and wrong types are rejected. This is a shape example: replace its ID and timestamp with a unique ID and synchronized UTC for each new measurement.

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
| `temperature_c` | Finite number in degrees Celsius in [-40, 85] |
| `humidity_rh` | Finite relative humidity percentage in [0, 100] |
| `eco2_ppm` | Integer in parts per million in [400, 65000] |
| `aqi` | Integer on the ENS160 air quality scale in [1, 5] |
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

### Alert rules

Thresholds stay on the server. There is no threshold-setting firmware command; `status` is the implemented action. Normal limits are inclusive. Two fresh breaches activate an alert and two fresh normal reports clear it. Invalid/nonfresh newly stored reports reset pending counts but preserve active alerts. Exact duplicates do not change streaks. A threshold edit resets pending counts only for changed metrics.

Rejected telemetry reaching ingestion for a known device also resets pending counts. A conflicting retry leaves counts unchanged. Replayed backlog can reset pending alert streaks when interleaved with live reports. Preserve replay metadata and coordinate test expectations with roles 1/2.

## HTTP API

Use the HTTPS origin for your deployment. Each heading gives the method and path. Examples use `room-01`. Replace it with a registered device ID. GET requests have no body. Use `Content-Type: application/json` for login and settings updates. JSON names are case-sensitive. Send numeric fields as numbers and omit unknown fields.

### Session and permissions

Keep cookies in one client and use the same hostname throughout. A cross-site request forgery (CSRF) token binds a write to the current session. Get the token before login, then refresh it after login and logout. Send it as `X-CSRF-TOKEN` on every POST and PUT. The operator authentication ticket expires after eight hours without sliding renewal. Keep credentials and tokens private.

| Request | Access and input | Success example | Expected failures |
|---|---|---|---|
| `GET /healthz` | Public, no parameters | 200 `{"status":"ok","database":true,"mqtt":true}` | 503 with `status:"degraded"` if a dependency is unavailable |
| `GET /api/session` | Public, no parameters | 200 `{"authenticated":false,"username":null,"csrf_token":"<token>"}` | See shared service errors below |
| `POST /api/login` | Public with CSRF. Body `{"username":"<operator>","password":"<password>"}` | 200 `{"authenticated":true}` and authentication cookie | 400 invalid input, 401 invalid credentials, 403 CSRF, 429 rate limit |
| `POST /api/logout` | Operator with CSRF, no body | 200 `{"authenticated":false}` and cookie removal | 401, 403 |

The username must contain a non-whitespace character and fit within 128 characters. The password must contain 1 to 1024 characters. Login allows five requests per remote IP per fixed one-minute window. Successful attempts count. An authenticated session response includes the operator name and a fresh request token.

### Device requests

All eight operations below require the operator cookie. Each can return 401 without it. POST and PUT also require CSRF and can return 403. Device-specific routes return 404 for an unknown device. See [shared errors](#shared-errors) for other failures. Example timestamps and identifiers illustrate response shapes.

#### GET /api/devices

No parameters. Returns 200 with devices ordered by ID. Example array shortened to one entry.

```json
[{"device_id":"room-01","name":"Room 01","last_contact_at":null,"offline":true,"stale":true,"source":null}]
```

`offline` means the last contact is missing or at least 180 seconds old. `stale` applies that rule to the latest valid measurement time. Status traffic or rejected telemetry from an identified device can refresh contact while its reading stays stale. `source` comes from the latest valid measurement.

#### GET /api/devices/{id}/latest

Example request: `GET /api/devices/room-01/latest`. Returns 200 even before the first report.

```json
{"device_id":"room-01","last_contact_at":null,"offline":true,"stale":true,"latest":null,"active_alerts":[],"last_status":null,"last_status_at":null}
```

When available, `latest` contains the ten [telemetry fields](#telemetry) plus UTC `received_at` and `stored_at`. `last_status` contains the last accepted [status reply](#status-command-and-reply) and `last_status_at` records receipt. Active alerts use the format below.

#### GET /api/devices/{id}/history

Example request: `GET /api/devices/room-01/history?from=2026-12-17T00:00:00Z&to=2026-12-18T00:00:00Z&page=1&pageSize=100`.

All parameters are optional. `to` defaults to now and `from` to 24 hours before `to`. Include the start and exclude the end. Use explicit UTC and encode a plus sign as `%2B` in a query. The range must be positive and at most seven days. `page` defaults to 1 and must be positive. `pageSize` defaults to 100 and accepts 1 to 500. Invalid ranges, pagination or offsets beyond a signed 32-bit integer return 400.

A 200 response orders measurements by time then database ID. Each item has the same fields as `latest` and can include invalid or replayed data. `total` counts all matches before pagination. Example empty page:

```json
{"items":[],"page":1,"page_size":100,"total":0}
```

#### GET /api/devices/{id}/alerts

Example request: `GET /api/devices/room-01/alerts`. Returns 200 with all active alerts and up to 500 episodes opened or closed in the last seven days, newest opening first. Metrics are `temperature`, `humidity`, `eco2` and `aqi`.

```json
{"active":[{"metric":"eco2","opened_at":"2026-12-17T10:01:00Z","last_value":1800}],"history":[{"id":"5905bb85-1eff-45e1-b854-32ac636a1a85","metric":"eco2","opened_at":"2026-12-17T10:01:00Z","closed_at":null,"last_value":1800}]}
```

#### GET /api/devices/{id}/settings

Example request: `GET /api/devices/room-01/settings`. Returns 200 with the six saved limits. Initial values:

```json
{"temperature_min":18,"temperature_max":30,"humidity_min":30,"humidity_max":70,"eco2_max":1000,"aqi_max":3}
```

#### PUT /api/devices/{id}/settings

Example request: `PUT /api/devices/room-01/settings` with the CSRF header and this complete JSON body. Success returns 200 with the saved object in the same format.

```json
{"temperature_min":18,"temperature_max":30,"humidity_min":30,"humidity_max":70,"eco2_max":1100,"aqi_max":3}
```

Both minimums must be strictly below their maximums. Temperature and humidity must be finite and within the telemetry ranges. The eCO2 and AQI maxima must be integers in their respective ranges. Missing fields or invalid limits return 400. Save the original settings before testing and restore them afterwards.

#### POST /api/devices/{id}/status

Example request: `POST /api/devices/room-01/status` with the CSRF header and no body. The server stores the request before publishing its MQTT command. HTTP 202 confirms publication. Poll for the device reply.

```json
{"command_id":"b23ed180-28df-4a0b-87e1-5f26705bef63","state":"pending","requested_at":"2026-12-17T10:00:00Z"}
```

If MQTT is disconnected the server returns 503 before checking the device ID. If publication fails it deletes the pending request and returns 503.

#### GET /api/devices/{id}/status/{commandId}

Example request: `GET /api/devices/room-01/status/b23ed180-28df-4a0b-87e1-5f26705bef63`. Use the UUID from the POST response. A malformed, unknown or wrong-device ID returns 404. An unanswered request returns 200 with `pending` until 15 seconds have elapsed, then 200 with `timeout`.

```json
{"command_id":"b23ed180-28df-4a0b-87e1-5f26705bef63","state":"timeout","requested_at":"2026-12-17T10:00:00Z","replied_at":null,"reply":null}
```

A matching reply changes the state to `replied` and supplies a UTC `replied_at` and the six-field MQTT reply in `reply`.

### Shared errors

Application errors usually contain `{"error":"Unknown device or command"}` or another message. Check the status first. Framework parsing failures can have an empty body. Invalid JSON or parameters can return 400 and unsupported body media types can return 415. Unauthenticated protected requests return 401. A missing or invalid CSRF token can return 403 before body validation. Unhandled service failures can return 503. Health responses have their own shape.

## Postman handoff

Import the [collection](../role%205/Airspace.postman_collection.json) and [blank environment](../role%205/Airspace.postman_environment.json). Follow the [private setup](../role%205/README.md#postman). Run in order to maintain the session, refresh CSRF and restore settings. Never export the populated environment.

Role 5, [92d4f977c8fa](../role%205/Results.md), Newman 6.2.3 against HTTPS 18443 on 20 December 2026 at 09:27:16 UTC. The table maps each request to its named collection assertion. Negative cases pass when the service denies the request as specified.

| # | Method and path | Assertion | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | `GET /healthz` | Healthy dependencies | 200 | 200 | PASS |
| 2 | `GET /api/session` | Anonymous session | 200 | 200 | PASS |
| 3 | `GET /api/devices` | Private devices | 401 | 401 | PASS |
| 4 | `POST /api/login` | Operator login | 200 | 200 | PASS |
| 5 | `GET /api/session` | Refresh token | 200 | 200 | PASS |
| 6 | `GET /api/devices` | Ten rooms | 200 | 200 | PASS |
| 7 | `GET /api/devices/room-05/latest` | Latest response | 200 | 200 | PASS |
| 8 | `GET /api/devices/room-05/history?pageSize=2` | Bounded history | 200 | 200 | PASS |
| 9 | `GET /api/devices/room-05/history?pageSize=501` | Reject oversized page | 400 | 400 | PASS |
| 10 | `GET /api/devices/room-05/alerts` | Alert episodes | 200 | 200 | PASS |
| 11 | `GET /api/devices/room-99/latest` | Unknown device | 404 | 404 | PASS |
| 12 | `GET /api/devices/room-05/settings` | Save original | 200 | 200 | PASS |
| 13 | `PUT /api/devices/room-05/settings` | Missing token | 403 | 403 | PASS |
| 14 | `PUT /api/devices/room-05/settings` | Invalid threshold | 400 | 400 | PASS |
| 15 | `PUT /api/devices/room-05/settings` | Change threshold | 200 | 200 | PASS |
| 16 | `GET /api/devices/room-05/settings` | Confirm change | 200 | 200 | PASS |
| 17 | `PUT /api/devices/room-05/settings` | Restore limits | 200 | 200 | PASS |
| 18 | `GET /api/devices/room-05/settings` | Verify restoration | 200 | 200 | PASS |
| 19 | `POST /api/devices/room-05/status` | Request status | 202 | 202 | PASS |
| 20 | `GET /api/devices/room-05/status/{{command}}` | Match command | 200 | 200 | PASS |
| 21 | `POST /api/logout` | Logout | 200 | 200 | PASS |
| 22 | `GET /api/session` | Session closed | 200 | 200 | PASS |
| 23 | `GET /api/devices` | Access revoked | 401 | 401 | PASS |

The [permission checks](../role%205/permissions.py) also verified anonymous denial on all eight device routes and logout, empty login rejection, missing CSRF on status creation and an unknown status UUID. [Resilience checks](../scripts/verify_resilience.py) cover the login budget and MQTT denials. A 202 confirms submission. The [Wokwi trace](../role%205/Results.md#wokwi) verifies the device reply separately.
