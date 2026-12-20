# Wokwi acceptance, 20 December 2026 (earlier run)

See [current results](Results.md) for the merged release candidate.

Role 5 local automated run on macOS, revision 3aa80d3, firmware from cf5a9f6. VS Code Wokwi 5.0.1, ESP32-C3, room-01, boot 0CC25CA5. The firmware generates synthetic measurements. PlatformIO built the project using the isolated room credentials and CA with host.wokwi.internal port 18883. Use HTTPS port 18443. Keep the header, binary and credentials private.

All times below are UTC. Prefix each six-digit sequence with room-01-0CC25CA5-.

| Check | Action and observed result |
|---|---|
| AT1, AT3 | 000001 reached PostgreSQL at 06:29:52. The firmware sent 25 °C, 50% RH, 600 ppm eCO₂ and AQI 2. Periodic 000010 and 000012 were 60 seconds apart with one manual report between. |
| AT4 | Send high twice, waiting for each terminal confirmation. 000002 and 000003 carried 35 °C, 85% RH, 1800 ppm and AQI 5. At 000004 the API and dashboard showed four active alerts. After two normal reports 000006 and 000007, both showed zero. This checks combined high and recovery states. |
| AT6 | Command 0c34a3a9-750d-4079-a6a6-bd7ba832c62c matched the stored Wokwi reply, online, queue 0/60 and zero discards. |
| AT2, AT7 | The terminal showed retry and stored_ack with dup=false for 000009. PostgreSQL stored the same ID at 06:33:12. A second MQTT client interfered with this first run. See D8. |
| AT7 repeat | With only Wokwi publishing, send disconnect, normal, reconnect separately. At 06:34:34 the DB still ended at 000010. The ESP32 measured 000011 at 06:34:27. PostgreSQL received it at 06:34:41.933 with replayed=true. The API returned the same ID, the dashboard showed zero alerts and the device replied with queue 0 and zero discards. 000012 arrived live. The first 12 rows contained 12 distinct IDs. |

The measured-to-received gap includes the deliberate pause. It does not isolate reconnect latency. This was a controlled MQTT disconnect. The following supplementary run covers the remaining firmware scenarios.

## Extended checks with temporary firmware instrumentation

Use only the isolated stack. Stop the regular simulation and all other room-01 publishers. Configure firmware/include/secrets.h for the test CA, room-01 test password and port 18883. From the repo root run

```sh
python3 "role 5/fixture.py"
pio run -d .runtime/wokwi-r5
code -n .runtime/wokwi-r5
```

Start Simulation in this folder. The generator copies the project and test header into ignored local storage, adds serial input cases and enables the Wokwi RFC2217 serial server on port 44005. Use a trusted local network, stop the test instance after use and never distribute its header or compiled files. The standard source and sampling interval stay unchanged. The extension must keep the simulator visible.

At default thresholds, send each command on its own line, at least two seconds apart. Inspect each ACK and check room-01 latest and alerts between commands. For the rejection cases wait for the next good reading. Use only the isolated test device for overflow and reboot because reboot discards unacknowledged RAM data.

1. Send lower twice, upper twice, below twice, normal twice. Then send minimum, maximum and two normal reports.
2. Send malformed, outside, invalid and normal. The outside fixture bypasses queue insertion so a permanently rejected AQI cannot block other reports.
3. Send loseack once and allow 12 seconds for a retry. Check the original report ID in PostgreSQL.
4. Send wifiout, wait two seconds, send normal and watch for reconnect and delivery.
5. From an empty queue, send disconnect and overflow. Check the discarded IDs, then reconnect. Allow some retries before sending reboot to check the volatile queue reset.

### Observations on 20 December 2026, UTC

The test used revision 79edc9b plus fixture.py. The boot prefix was room-01-18999B3C-. Sequence numbers below omit leading zeroes. Role 5 monitored the simulated UART and HTTPS API, then inspected PostgreSQL. The observer used serial forwarding, leaving the MQTT identity exclusively with the ESP32.

| Case | Expected outcome and observation |
|---|---|
| Threshold equality | Reports 3–6 at 18 °C and 30% RH, then 30 °C, 70% RH, 1000 ppm and AQI 3 left the alert list empty. |
| Lower breaches | 17 °C and 29% RH produced no alerts at 7 and both alerts at 8. Normal report 9 preserved both. Report 10 cleared both. |
| Physical input ranges | PostgreSQL accepted 11 at −40 °C, 0% RH, 400 ppm, AQI 1 and 12 at 85 °C, 100% RH, 65000 ppm, AQI 5. Both breached temperature and humidity. Two normal reports cleared both alerts. |
| Invalid input | The stock malformed command sends an incomplete object. Latest remained 14. AQI 6 at 15 yielded no stored acknowledgement or row. The backend stored 16 with valid=false and acknowledged it. Latest remained 14 until valid report 17. |
| Lost ACK | The fixture ignored the application ACK at 60654 ms. The client retried 18 at 66350 ms and received duplicate=true at 66396 ms. Queue returned to zero. PostgreSQL held one row for 18. |
| Wi-Fi interruption | The fixture forced Wi-Fi down for 6.5 s and restarted Wi-Fi explicitly. DNS failed during the outage. Firmware retried MQTT, connected at 87333 ms and retried 20 at 87359 ms. PostgreSQL stored it as replayed 8.68 s after measurement. The 26 ms interval is from MQTT reconnect to retry, not from initial radio loss. |
| Overflow | The accelerated command enqueued 62 while disconnected. The firmware dropped 22 and 23, kept 60 and counted two discards. It resumed with 24 and 25 five seconds apart. |
| Reboot | Before restart 58 reports remained queued. Firmware restarted with boot A2040BCF, empty RAM queue and zero discards. The first report under the new prefix received a nonduplicate storage acknowledgement. Unsaved RAM entries did not survive. |

The control cases cover a simulated radio interruption and deliberate application ACK suppression. They do not measure physical hardware reliability or a full 60-entry drain.

## Backup recording

Wokwi-Demo.mp4 (49.2 s, silent) shows a real browser session on the isolated deployment during the instrumented run. The lower strip combines English cues with live UART messages. This is a dashboard recording, not a recording of the circuit view. Under boot A2040BCF the video used the stock commands normal, high twice, normal twice, disconnect, normal and reconnect. PostgreSQL shows report 8 as replayed and 9 as live. The firmware replied to command 50aa9db5-2977-473a-bc9c-336ef18b05d4. The regular firmware resumed afterwards with report room-01-9F4416CD-000001.
