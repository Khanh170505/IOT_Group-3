# Wokwi acceptance, 20 December 2026

Role 5 local automated run on macOS, revision 3aa80d3, firmware from cf5a9f6. VS Code Wokwi 5.0.1, ESP32-C3, room-01, boot 0CC25CA5. The firmware generates synthetic measurements. PlatformIO built the project using the isolated room credentials and CA with host.wokwi.internal port 18883. Use HTTPS port 18443. Keep the header, binary and credentials private.

All times below are UTC. Prefix each six-digit sequence with room-01-0CC25CA5-.

| Check | Action and observed result |
|---|---|
| AT1, AT3 | 000001 reached PostgreSQL at 06:29:52. The firmware sent 25 °C, 50% RH, 600 ppm eCO₂ and AQI 2. Periodic 000010 and 000012 were 60 seconds apart with one manual report between. |
| AT4 | Send high twice, waiting for each terminal confirmation. 000002 and 000003 carried 35 °C, 85% RH, 1800 ppm and AQI 5. At 000004 the API and dashboard showed four active alerts. After two normal reports 000006 and 000007, both showed zero. This checks combined high and recovery states. |
| AT6 | Command 0c34a3a9-750d-4079-a6a6-bd7ba832c62c matched the stored Wokwi reply, online, queue 0/60 and zero discards. |
| AT2, AT7 | The terminal showed retry and stored_ack with dup=false for 000009. PostgreSQL stored the same ID at 06:33:12. A second MQTT client interfered with this first run. See D8. |
| AT7 repeat | With only Wokwi publishing, send disconnect, normal, reconnect separately. At 06:34:34 the DB still ended at 000010. The ESP32 measured 000011 at 06:34:27. PostgreSQL received it at 06:34:41.933 with replayed=true. The API returned the same ID, the dashboard showed zero alerts and the device replied with queue 0 and zero discards. 000012 arrived live. The first 12 rows contained 12 distinct IDs. |

The measured-to-received gap includes the deliberate pause. It does not isolate reconnect latency. This was a controlled MQTT disconnect. Radio loss, deliberate ACK suppression, reboot, overflow, individual boundaries and firmware invalid input remain unverified.
