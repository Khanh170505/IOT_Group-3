# Phase 4B local Wokwi integration

Role 1, 20 December 2026. The ESP32-C3 ran in Wokwi Simulator 5.0.1 under Antigravity IDE with the private gateway. This run used firmware from `df7dfd6` and the backend with `f9c20ed` at checkout `4b22f06`. I compared backend and firmware against Phase 5 at `2754692` and the original base against Phase 4A at `55c82b9`. Neither comparison found additional changes to those components. The combined release has not been tested here.

The firmware connected to `host.wokwi.internal:28883` with CA verification enabled. Mosquitto and the authenticated HTTPS API used the existing isolated `iaq-p4b` deployment. Only room-01 ran. The serial driver issued test commands and read output over RFC2217. The ESP32-C3 handled Wi-Fi, MQTT/TLS, telemetry, retries and status. No host publisher or protocol bridge ran.

## Trace through storage and Edge

[Serial, SQL, API and browser observations](PHASE_4B_LIVE_TRACE.txt) use UTC except for the dashboard, which shows Vietnam time.

- The simulator sampled `room-01-A1933AC6-000002` at 07:12:27 UTC. It reported 25 °C, 50% RH, 600 ppm eCO2 and AQI 2, with `valid=true`, `source=wokwi` and `replayed=false`.
- The backend received it at 07:12:27.169622 UTC and recorded storage at 07:12:27.176393 UTC. The serial test deliberately ignored the first matching stored ack. The firmware retried the same ID and accepted `dup=true` at 38,311 ms of uptime. The queue fell to zero.
- PostgreSQL and authenticated history each returned exactly one matching row with identical fields. Edge received the report ID in its history response and rendered 14:12:27, 25 °C, Valid and Wokwi in the history table. The table itself omits report IDs.
- The trace records the firmware's parsed acknowledgements. Raw ack timestamps and packet-level QoS were not captured. The backend commits before returning an ack in Ingestion.cs. Exact equality of both wire timestamps was checked separately in the [host test](PHASE_4B.md).

## Fault results

| Case | Observation |
|---|---|
| Normal and high | Reports 11 and 12 at 35 °C, 85% RH, 1800 ppm and AQI 5 took active alerts from zero to four. Reports 14 and 15 cleared them after the second normal reading. |
| Invalid | Report 13 received a stored ack with valid=false in SQL. Report 12 remained latest and all four alerts stayed active. |
| Malformed | The truncated JSON command produced no stored ack or new row during a 1.2-second check. Latest and active alerts stayed unchanged. |
| Disconnect | Report 16 kept its measurement time of 07:13:27 UTC. Both subscriptions returned and the stored ack arrived 3.766 seconds after the reconnect command. SQL showed replayed=true. No live alert activated. |
| Status | The initial UUID-correlated reply arrived in 141 ms. During replay, a second request returned 59 pending and two discards in 93 ms. |
| Overflow | With an empty queue, the serial burst added 62 reports. The oldest two, 18 and 19, were discarded. Both were absent from SQL. The first survivor, 20, received its stored ack 3.219 seconds after reconnect. |
| Full replay | All 60 surviving reports, 20 through 79, reached storage in 298.5 seconds from reconnect. Each retained its original timestamp and received one stored ack. Five fresh readings arrived at one-minute intervals from 07:14 through 07:18 UTC. |
| Reboot | After draining, status returned zero pending and two discards. I disconnected and queued one reading, then sent reboot. Boot EC38D9DA resubscribed, stored sequence 1 and returned zero pending and zero discards. SQL and authenticated history still agreed on all 82 persisted reports from boot A1933AC6. |

The first test driver mistook an automatic high reading for the requested invalid sample when a scheduled tick coincided with a command. SQL showed the invalid sample separately. I changed the driver to match the scenario and report ID and repeated the sequence. The recorded fault results use the corrected run. The original serial capture filtered some sample lines during replay. The driver checked one pending report before reboot. Its inferred sequence 85 was absent after restart. The saved driver prints every line.

After reboot I repeated the trace and fault stages with the saved script. Report EC38D9DA-000002 again produced one SQL row, one history item and a duplicate ack. The second reconnect took 3.359 seconds. The full drain ran once with the earlier driver. I checked its serial log against SQL and API history after reboot.

The live checks cover the serial disconnect command. A physical network outage remains outside this simulation. Times measure this local run only. The database retained older host-test data under a different source. The comparison selected Wokwi rows for this boot.

## Prepare a fresh checkout

Use a dedicated copy of the [release](../RELEASE.md) on a machine with no existing iaq-p4b project or volumes. This profile uses the root .secrets directory. Keep it separate from the default deployment. From that copy run:

~~~powershell
pwsh -NoProfile -File scripts/Start-Local.ps1 -WokwiStack
python -m venv .tools/venv
.tools/venv/Scripts/python.exe -m pip install pyserial requests playwright
~~~

Follow the [firmware setup](../firmware/README.md) with MQTT_PORT set to 28883. Use the generated room-01 password and CA. Build with PlatformIO and add rfc2217ServerPort = 29417 under [wokwi] in the local firmware/wokwi.toml. Use a licensed simulator with gateway access, Edge and OpenSSL. Open the firmware folder in the IDE and run the three stages below. Stop the simulator, then run pwsh -NoProfile -File scripts/Stop-Local.ps1 -WokwiStack. Keep credentials, binaries and private simulator files out of the archive.

## Repeat in the prepared checkout

Start the existing isolated stack as shown below. The private simulator folder `.secrets/wokwi-p4b` contains a copy of the local BIN, diagram and a Wokwi configuration with `rfc2217ServerPort = 29417`. Keep the BIN private. The extension listens on all interfaces for serial, so limit this test to a trusted development network and stop the simulator immediately afterwards. The broker and API bind only to loopback.

~~~powershell
$stack = @('compose','-p','iaq-p4b','--project-directory','.','-f','compose.yaml','-f','compose.wokwi.yaml','--env-file','.secrets/compose.env')
docker @stack up -d --wait
~~~

Open only the prepared simulator folder in the licensed IDE. Start Wokwi and wait for the first stored ack. Reserve the room-01 account for this simulator. The [live checks](../tests/wokwi/live.py) use Python 3.11, pyserial, requests, Playwright, Edge, OpenSSL and Docker. They write test measurements and trigger alerts. Start on a fresh boot with defaults and fewer than 400 readings for the current day. Run each command soon after the previous one so no automatic sample collides with the short alert sequence.

~~~powershell
$env:PYTHONUTF8 = '1'
.tools/venv/Scripts/python.exe tests/wokwi/live.py trace
.tools/venv/Scripts/python.exe tests/wokwi/live.py fault
.tools/venv/Scripts/python.exe tests/wokwi/live.py drain
~~~

The last check takes about five minutes at the normal replay rate. Stop Wokwi, then run `docker @stack stop`. Keep the credentials and volumes together.
