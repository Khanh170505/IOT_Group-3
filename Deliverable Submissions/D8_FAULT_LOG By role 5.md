# D8 – Fault log and lessons

## Candidate 92d4f977c8fa, 20 December 2026

[Run log](../role%205/Results.md) · [D6 request results](D6_INTERFACE_SPECIFICATION%20By%20role%205.md#postman-handoff)

| Symptom | Cause and action | Retest and lesson |
|---|---|---|
| Postman login 400 and subsequent 401 | Empty login fields left the session anonymous. Select the isolated environment and populate credentials locally. | User confirmed the interactive run. permissions.py reproduced 400 with empty values and authenticated with valid ones. Check the first failed request before diagnosing later ones. |
| Equal-time rows appeared out of order at 09:24:01 UTC | The first test assumed insertion order. D6 specifies database ID for ties. Query SQL by measured_at, id with a fixed API window. | 09:24:31 UTC, all four IDs matched across two pages twice. Test the documented tie-breaker. |
| Missing first ACK | Wokwi suppressed the ACK for 000002. The queue retained the ID and retried. | Duplicate confirmed at 09:21:56 with one history row. A publish alone cannot prove storage. |
| Malformed message and invalid measurement | Inject both separately. Drop malformed JSON and exclude invalid readings from live decisions. | Seven rows remained after malformed input, four alerts stayed active until two normal reports. Distinguish invalid data from a parsing failure. |
| Backend or database unavailable | Stop each isolated dependency separately. Restart and retry the original ID. | Integration and persistence checks at 09:20 passed without premature ACK. Preserve pending data across transient service failures. |
| First follow-up burst failed at 09:27:33 UTC | A client lost its MQTT connection just after broker restart. The precise cause is unconfirmed. Let the stack settle and rerun with fresh clients. | All ten SQL counts were one at 09:28:17. A single successful health check does not guarantee every client remains connected. |
| Broker link lost | Isolate the test broker, verify no ACK or row, restore its network alias and retry. | Same ID stored after 1.136 s. Keep the original ID until confirmation. |
| Two missing reports during overload | Queue capacity was 60 for 62 offline samples. Restore the connection and compare IDs with SQL. | 60 retained IDs delivered, two oldest evicted. Reboot reset both counters. Monitor drops before restarting. |

## Earlier runs

Role 5 ran the following checks against iaq-test. Reproduce with the commands in README. Test failures and deliberate outages have different causes.

## Test environment incidents

1. **MQTT connection failure, resolved locally.** On macOS the first integration run failed at Paho connect with errno 61. Setting only the destination to IPv4 still produced errno 49. Compose exposes the broker on 127.0.0.1. Role 5 bound the localhost test client to IPv4 at both ends in scripts/verify_integration.py. All six service scripts could then connect. Keep test addressing consistent with Compose.
2. **Login throttling, expected control.** Rapid reruns returned HTTP 429 after the login budget ran out. Role 5 waited for the window to reset and reran sequentially. Login then passed. Preserve the rate limit and pace retries.

## Deliberate faults

- **Backend restart.** Stop backend while publishing. No storage ACK arrived during downtime. Restart and replay the same ID. The service confirmed storage at 061154Z.
- **Database loss.** Stop PostgreSQL and attempt delivery. No storage ACK arrived. Retry after recovery succeeded at 061212Z. A broker receipt alone cannot prove persistence.
- **Malformed input.** Publish truncated JSON. No storage ACK arrived within two seconds. The next valid message received confirmation. Test invalid inputs separately from recovery.
- **Simultaneous load.** Release ten connected clients at one barrier. All ten distinct reports received nonduplicate storage confirmations in 0.163 seconds from the earliest send start to the last confirmation. This single burst measures neither sustained throughput nor a maximum.
- **MQTT connection loss.** Stop the isolated broker for three seconds. Health reported MQTT unavailable. Restart the broker and wait for healthy status. A fresh client stored a report successfully. This simulates a broken service connection. See the later Wokwi run for device-side interruption and replay.

Role 5 reproduced these last three cases using scenarios.py. No application changes were necessary for the observed faults.

## Wokwi follow-up

A diagnostic subscriber reused the room-01 credentials during the first disconnect test. Mosquitto uses the username as client ID, so the two processes displaced each other. The terminal showed repeated reconnects and a status request remained pending at the five-second check. Role 5 stopped the observer and repeated the outage using only PostgreSQL and HTTPS for observation. The replay succeeded, the next live report arrived and status showed no queued or discarded reports. See [Wokwi](../role%205/Wokwi.md). Use only one client per room on the same broker.

### Extended fault results

The instrumented Wokwi run reproduced loss of one application acknowledgement and a simulated Wi-Fi interruption. Both recovered. The overflow test dropped the oldest two reports. A subsequent reboot cleared 58 remaining unsent reports and the discard counter. This matches OR6. For the demonstration, check the queue before rebooting because a zero count after boot cannot prove successful delivery. The precise IDs and test method are in [Wokwi acceptance](../role%205/Wokwi.md).
