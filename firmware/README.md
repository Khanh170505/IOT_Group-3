# ESP32-C3 Firmware (Wokwi Simulator) — Role 3

This firmware simulates an Indoor Air Quality (IAQ) sensor node (`room-01`) running on an **ESP32-C3** inside **Wokwi for VS Code**, publishing telemetry over **MQTT over TLS (port 8883)** to the local Docker stack (`iaq-local`).

## Prerequisites
- Running local stack (`./scripts/Start-Local.ps1` from repo root)
- VS Code with **PlatformIO IDE** and **Wokwi Simulator** extensions (with an active simulator license and a gateway that can reach host loopback)

## Setup & Run
1. Copy `firmware/include/secrets.h.example` to `firmware/include/secrets.h`.
2. In `firmware/include/secrets.h`:
   - Set `MQTT_PASS` to the `room-01` password from `.secrets/credentials.json`.
   - Match `MQTT_PORT` to the selected deployment. Check that the gateway routes `host.wokwi.internal` to that listener.
   - Paste the full content of `.secrets/ca.crt` into `CA_CERT_PEM`.
   - **Never commit `secrets.h` or `.secrets/`.**
3. Open the `firmware/` folder in VS Code (so PlatformIO detects `platformio.ini`).
4. Build the project: click the PlatformIO **Build** checkmark (`✓`) in the bottom status bar.
5. Start the simulation: press `F1` → **`Wokwi: Start Simulator`**.

## Architecture & Resilience Features
- **Transport:** Wi-Fi (`Wokwi-GUEST`) → NTP UTC sync → MQTT over TLS (`host.wokwi.internal:8883`) verified with `ca.crt`.
- **Topics (`room-01`):**
  - Publish: `iaq/v1/room-01/telemetry` (QoS 1), `iaq/v1/room-01/status` (QoS 1)
  - Subscribe: `iaq/v1/room-01/ack` (QoS 1), `iaq/v1/room-01/command` (QoS 1)
- **Idempotency & Queue:**
  - Unique `report_id` format: `<device_id>-<boot_id>-<seq>`.
  - Bounded in-memory queue (`MAX_QUEUE_SIZE = 60`). On overflow, the oldest report is dropped and `discard_count` is incremented.
  - Reports remain queued until a matching `stored` ACK is received on `.../ack`.

## Serial Test Commands
Type any command in the **Wokwi Terminal** while the simulation is running:
- `normal` — sends a nominal reading (`25°C`, `50%`, `600 ppm`, `AQI 2`, `valid: true`)
- `high` — sends an alert reading (`35°C`, `85%`, `1800 ppm`, `AQI 5`, `valid: true`)
- `invalid` — sends a reading flagged with `valid: false`
- `lose_ack` ignores the next matching stored acknowledgement. With an empty queue, enter `lose_ack` then `normal` and check for the same ID in `test_ack_loss`, `retry` and `stored_ack` with `dup=true`.
- `malformed` — publishes broken JSON (`{"bad":`) to verify backend resilience
- `disconnect` / `reconnect` — simulates broker disconnect and queue replay
- `overflow` — enqueues 62 readings to verify the 60-item cap and drop counter
- `reboot` — restarts the ESP32-C3 (`ESP.restart()`) and generates a new `boot_id`