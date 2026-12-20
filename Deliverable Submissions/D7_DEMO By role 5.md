# D7 – Live demo and screen evidence

Both screenshots come from the [Role 5 run](../role%205/Results.md) on 20 December 2026, revision `92d4f977c8fa`. All sensor values are simulated.

## Live sequence (about 90 seconds)

Start Docker Desktop and follow the [Wokwi setup](../RELEASE.md#live-wokwi-checks). Use the isolated Wokwi dashboard at https://localhost:28443 with MQTT port 28883. Sign in privately. Reserve Room 01 for one ESP32-C3, use default thresholds and start with an empty queue and no alerts. Keep the serial terminal and dashboard side by side. On the earlier prepared Mac demo, the separate Wokwi.command launcher uses 18443 and 18883. Match the CA and device credentials to the selected deployment.

| Time | Presenter action | Expected result |
|---|---|---|
| 0–15 s | Select Room 01 and enter `normal`. Match the terminal timestamp to history. | Source Wokwi, 25 °C, 50% RH, 600 ppm eCO₂ and AQI 2. A matching stored ACK confirms a database commit. |
| 15–35 s | Enter `high` twice. Wait for each stored ACK before sending the next line. | One breach leaves alerts closed. The second opens four alerts at 35 °C, 85% RH, 1800 ppm and AQI 5. |
| 35–50 s | Enter `normal` twice with the same pauses. | Four alerts remain after the first reading. The second clears them. |
| 50–75 s | Enter `disconnect`, then `normal`. Note the ID and enter `reconnect`. | The queue grows. The same ID is retried and removed on storage confirmation. Reload history to see the replay. |
| 75–90 s | Choose Request status after the queue drains. | The matching command returns online with zero pending reports and zero discards on a clean boot. |

A periodic sample can intervene every minute. If a threshold sequence is interrupted, check the latest values and repeat the pair. If the gateway fails, play the private 49-second Wokwi-Demo.mp4 from the earlier instrumented run. It shows the dashboard and serial output. Live.mp4 uses a local publisher. Neither recording is part of the source archive.

## Screen 1 – ESP32-C3 telemetry

Room 01 shows the four measurements, source, history and alert state. The history row at 16:21:47 UTC+7 corresponds to report `room-01-7A07B044-000002` at 09:21:47 UTC. The UI presents time and values. The test matches the ID in serial output, SQL and API.

![Room 01 after the lost ACK retry](screens/wokwi.png)

## Screen 2 – Operator workflow

Room 09 uses the local publisher on iaq-test. The history contains 26.7 °C. The status panel shows the device reply. The six editable limits appear below the history and status panels.

![Room 09 history, status response and threshold form](screens/status.png)
