# Independent acceptance · 20 December 2026

Role 5 used automated checks on the merged PR #4 candidate. All entries below, D6–D8 and the [matrix](../role%202/REQUIREMENTS_MATRIX.md) refer to revision `92d4f977c8fa66269782547ca897e2a4ea2994d4` unless marked earlier. Tested provisional archive SHA-256 `74752506868d528b77a7e21071e9799118abd92c2b09c9f4ce7921a923d297ef`. The final documentation archive has a different hash.

- macOS 27.0.1 arm64, Docker 29.2.1, Compose 5.1.0, PowerShell 7.7.1, .NET SDK 10.0.405, Python 3.12.7, Playwright 1.66.1, Node 22.16.0, Newman 6.2.3, PlatformIO 6.2.0.
- Service tests ran from the matching checkout with existing isolated iaq-test data on HTTPS 18443 and MQTT 18883. The fresh unpacked archive started independently with Start-Local.ps1 -WokwiStack on 28443 and 28883. Credentials stayed local. This was a same-machine rebuild.
- [Run commands](README.md) include additional Role 5 test clients. The resilience client binds to IPv4 loopback on macOS. For [live checks](../RELEASE.md#live-wokwi-checks), use `export WOKWI_BROWSER=chrome` on this Mac. The run used Chrome with the server pin, IPv4 serial loopback and a local screenshot capture. Firmware logic was unchanged.

## Service checks

UTC times identify local evidence. Raw logs, populated environments, private configuration and video stay outside the repository.

| UTC | Test and expected result | Observed |
|---|---|---|
| 09:19:22–09:19:48 | Unit, FIFO, isolation and startup | 24/24 unit tests passed. Oldest removal, 200 acknowledged and 200 duplicate cycles, out-of-order ACKs and stack isolation passed. |
| 09:19:49–09:20:11 | Integration, room-09 and ten local clients | Seven checks passed. One row on duplicate with identical stored time, conflicting report denied, older readings did not replace latest, valid settings preserved active alerts, UUID matched and all ten rooms retained their own IDs. |
| 09:20:12–09:20:50 | Service outages, storage constraints and retention | Eight integration checks including backend restart and five persistence checks passed. No storage confirmation during DB outage. Retried after recovery. Expired fixtures removed with live state preserved. |
| 09:20:51–09:21:08 | Real browser plus UI checks, room-09 | 7 browser and 5 UI checks passed. Report `verify-48b1a1e5b5814b2f972995d4cd450ddc` received 09:20:53.823932, visible 09:20:56.273151. **2.449219 s** against 5 s, one local sample. |
| 09:24:24–09:24:31 | [Thresholds and pagination](boundaries.py), room-06 | Six individual breaches opened on the second report and cleared on the second normal. Equality stayed normal. A changed limit reset the pending count. Two reads of two pages matched SQL order for four equal timestamps. First attempt documented in D8. |
| 09:25:32 | [Access checks](permissions.py), room-05 | All eight device routes and logout returned 401 anonymously. Empty credentials gave 400, missing status CSRF 403 and unknown UUID 404. |

## Wokwi

Room 01, ESP32-C3, VS Code Wokwi. All sequence numbers before reboot share the prefix `room-01-7A07B044-`. [Screens and demo](../Deliverable%20Submissions/D7_DEMO%20By%20role%205.md).

1. **09:21:45–09:22:01 · trace.** Serial sampled `room-01-7A07B044-000002` at 09:21:47 UTC. The device ignored the first ACK. SQL and API agreed on 25 °C, 50% RH, 600 ppm, AQI 2, valid Wokwi source and storage at 09:21:47.269155. The same ID received stored_ack with dup=true at 09:21:56. One matching API row. The browser showed 16:21:47 UTC+7, 25 °C, Valid and Wokwi.
2. **09:22:01–09:22:21 · fault.** Two high samples opened four alerts. Invalid data left latest at 000006. Malformed input left seven rows. Two normal samples cleared all four. After disconnect, 000010 retained 09:22:14 UTC and arrived replayed. Storage ACK took 3.311 s from reconnect. Active alerts stayed at zero.
3. **09:22:21 onward · drain.** With 62 accelerated samples offline the device discarded 000012 and 000013. First recovered ACK for 000014 took 3.226 s. Command `804e8545-5ce9-4073-ae7e-f273228c2503` returned 59 pending and two discards in 0.072 s. Live samples 000074–000076 continued at 09:22:46, 09:23:46 and 09:24:46 during replay.

By 09:27:27 UTC the queue had drained in 298.561 s and the reboot check passed. SQL contained exactly 000014 through 000073 from the batch, in sequence. **60/60 retained reports delivered, 60/62 generated in the overflow exercise (96.8%)**. Both intentional evictions were absent. This is a bounded queue test. The device then queued one unsent sample before reboot. Boot 5D129BF9 started with zero pending and zero discards, stored 000001 and confirmed both counters by status.

## Timing, HTTP and recovery

- 09:21:08–09:27:16 UTC, room-08. Status replies kept contact current while measurement age reached 181 s. The unanswered command timed out at 15.116 s. After 179.956 s of observed silence the device was offline with its active alert preserved.
- 09:27:16–09:27:18 UTC, room-05. [Newman results](../Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md#postman-handoff) cover all 12 routes, 23/23 checks passed.
- 09:27:18–09:27:30 UTC. [Scenarios](scenarios.py) confirmed malformed JSON received no ACK, the next valid message succeeded, ten clients received stored ACKs in 0.163 s and broker stop/start changed health then allowed a new write.
- 09:28:14–09:28:31 UTC. After a failed first burst (D8), room-01 through room-10 started within 0.860 ms. Each ID had one committed row. Ten duplicate pairs preserved storage time. Five malformed inputs yielded no row or ACK. Both services rejected the wrong TLS hostname. Broker isolation suppressed storage ACK for `verify-41510cd569554195a882852580c36c94`. Replaying after link recovery took 1.136 s. Five bad logins gave 401, then 429. Anonymous MQTT and wrong password both returned 135.

## Scope

No WAN disconnection, 24-hour Wokwi trial, seven-day system trial or external rebuild was performed in this group-only run. The short tests cannot establish sustained delivery or physical sensor reliability. See [D8](../Deliverable%20Submissions/D8_FAULT_LOG%20By%20role%205.md) for failed attempts and retests.
