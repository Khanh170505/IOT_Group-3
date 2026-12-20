# Phase 4B firmware verification

Role 1, Software Lead, 20 December 2026

**Wokwi offline checks and host integration passed. Direct Wokwi MQTT delivery remains open.** After the initial host run the operator configured Wokwi CLI access. The [Wokwi follow-up](PHASE_4B_WOKWI.md) records the ESP32-C3 results separately. The host trace below is the only database trace in this report. The zero-byte Role 3 report remains unchanged. Its existence does not substantiate the completion claims in the original STATUS at cf5a9f6.

## What ran

I tested firmware commit `df7dfd6` on the Phase 5 timestamp fix `f9c20ed`, based on `cf5a9f6`. Phase 4A at `55c82b9` had the same original backend and firmware as `cf5a9f6`. I matched its Docker context exclusions. I did not run its separate tooling changes or verify a future merged revision.

PlatformIO 6.2.0, espressif32 6.9.0, Arduino framework 3.20017.241212, ArduinoJson 7.4.3 and MQTT 2.6.0 produced the BIN and ELF configured in wokwi.toml. Readelf confirmed ELF32 RISC-V. The build used 40,220 of 327,680 RAM bytes and 903,382 of 1,310,720 flash bytes. The ignored header selected the private room-01 account, public CA and port 28883. Keep that header and both outputs private.

The [host driver](../tests/firmware-host/driver.cpp) compiles the same main.cpp with ArduinoJson and replaces the board, Wi-Fi, clock scheduling and MQTT library. It runs setup, loop, serial input, JSON, callback and queue code. The [test](../tests/firmware-host/check.py) checks the firmware source field and changes it from `wokwi` to `local-publisher` before sending packets through Paho. Mosquitto, ASP.NET, PostgreSQL and Edge ran locally. MQTT and HTTPS clients verified the private CA. Edge pinned the server public key. The host uses wall time for UTC and advances millis explicitly.

Only project `iaq-p4b` used this checkout's fresh credentials, network and named volumes. HTTPS and MQTT bound to loopback on 28443 and 28883. I used a private copy of the launcher settings because the stock scripts select iaq-local or iaq-test. SetupTool ran under SDK 10.0.202 in a local tools directory. The backend built in Docker. I stopped these three containers after testing and kept their volumes.

## D6 trace and results

[Host run output](PHASE_4B_HOST_TRACE.txt) records the final run. The trace line lists the bridged report, first ack, duplicate ack, SQL row and authenticated history item in that order.

Report `room-01-CF69B3D2-000002` measured 25 °C, 50% RH, 600 ppm eCO2 and AQI 2 at 05:53:07 UTC. It was valid and live. The API recorded receipt at 05:53:07.918951 UTC. Both stored acks, one SQL row and one history item agreed on 05:53:07.922340 UTC. Edge received that ID in its history response. The expanded table rendered 12:53:07 Vietnam time, 25 °C, Valid and Local publisher simulation. The table omits report IDs. The backend commit precedes the ack in Ingestion.cs. This run checked persistence after receipt, without separately instrumenting commit timing.

| Case | Observed result |
|---|---|
| AT1 sampling | The host loop took no offline sample at 59,999 ms and took one at 60,000 ms. This checks scheduling logic only. |
| AT2 lost ack and duplicate | The test ignored one matching ack. Wrong device, status and report ID left the report pending. At 5,000 ms only replayed changed. The duplicate ack cleared the queue. |
| AT4 high and normal | Two fresh high samples activated four alerts. Two fresh normal samples cleared all four. |
| Invalid and malformed | A valid=false report received a stored ack and left the high reading latest with four active alerts. Truncated JSON produced no ack or new SQL row during the one-second observation. |
| AT7 disconnect and replay | The bridge disconnected from the broker. On reconnect, report 000008 kept its ID and 05:53:19 UTC timestamp. The replay ack arrived after 2.203 seconds. No active alerts appeared. |
| Overflow | A burst of 62 kept 60 and counted two drops. The first survivor was 000011 after 000009 and 000010. Its ack left 59 queued. |
| Reboot | Serial reboot exited the host process. A fresh process generated boot 987E1C69 and sequence 000001. The original SQL row survived. |
| Status | Three UUID-correlated requests returned buffer/discard counts of 0/0, 60/2 and 0/0 in 125, 141 and 141 ms. |

## Defects and limits of the host run

MQTT 2.6.0 can dispatch callbacks while waiting for PUBACK. On the original firmware a synchronous ack erased the front report and the subsequent timestamp write modified the next report. The two-item regression failed on `cf5a9f6` and passed after copying the ID and stamping the attempt before publish. Status commands now queue up to 16 UUIDs for the main loop. The host rejects nested publishes. Failed subscriptions trigger disconnect, Wi-Fi auto-reconnect is explicit and the TLS handshake timeout is five seconds. The malformed command now sends truncated JSON. The new lose_ack command makes an unchanged retry reproducible.

The original backend acknowledged report `room-01-06C9E370-000002` at 05:48:22.2654494 UTC and its duplicate at 05:48:22.265449 UTC. PostgreSQL stores microseconds. The shared Phase 5 fix truncates once before insertion. Use that commit once. The final run required exact ack equality except for the duplicate flag.

Static D6 review found all ten telemetry fields, numeric types, UTC and boot/sequence IDs, device topics, QoS 1, retain false, CA configuration, stored-ack matching and bounded RAM replay. The 2048-byte MQTT buffer fits the examples. The host did not exercise ESP TLS, packet limits, actual MQTT callback timing, Wi-Fi or NTP. Initial setup waits for Wi-Fi and UTC. Long connection attempts can delay the loop. The host run cannot establish real cadence, recovery within 30 seconds, ESP.restart behavior or full backlog drain.

## Repeat in this prepared Windows worktree

Run from the repository root. Reserve room-01 exclusively. The fixture assumes a dedicated database with default limits and fewer than 100 recent readings for that room. It writes measurements and alert history. Keep the host fixture stopped during a Wokwi run.

~~~powershell
$stack = @('compose','-p','iaq-p4b','--project-directory','.','-f','.tools/compose.yaml','--env-file','.secrets/compose.env')
docker @stack up -d --wait
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
$env:PLATFORMIO_CORE_DIR = "$HOME\p4b-pio"
.tools/venv/Scripts/python.exe -m platformio run -d firmware -j 4
g++.exe -std=c++17 '-I.tools' '-Ifirmware/.pio/libdeps/esp32-c3-devkitm-1/ArduinoJson/src' tests/firmware-host/driver.cpp -o .tools/host.exe
.tools/venv/Scripts/python.exe tests/firmware-host/check.py
docker @stack stop
~~~

The short p4b-pio junction targets this worktree's .tools/pio. GCC failed to launch cc1plus at the long path. The host include folder .tools contains empty Arduino.h, WiFi.h, WiFiClientSecure.h and MQTT.h plus a placeholder secrets.h copied from the example. The Python 3.11 environment uses platformio, requests, paho-mqtt 2 and playwright with installed Edge. Private setup files are intentionally absent from Git.

For Wokwi, start only the stack and build steps above. With an authorized local gateway, open firmware in VS Code, run Wokwi: Start Simulator and check both subscriptions. Capture consecutive 60-second readings. Use lose_ack then normal with an empty queue. Match serial IDs and stored acks to SQL and the dashboard history response. Repeat the fault matrix and measure recovery from link restoration. Stop the simulator before stopping the dedicated stack.
