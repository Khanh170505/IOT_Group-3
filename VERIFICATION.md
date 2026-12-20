# Verification register

Role 1 maintains local results. Role 5 records independent runs separately. Update this register and [project status](STATUS.md) after each run or change to the tested software, configuration or acceptance criteria.

## Phase 7 combined release check, 20 December 2026

Role 1 tested the combined application and firmware from ba1130c on Windows. The release adds test tooling and documentation. The application and firmware source trees are unchanged. The archive manifest gives the packaged revision. These are developer checks. Role 5 should record independent results against that manifest.

| Check | Observed result |
|---|---|
| Build and isolation | ESP32-C3 compiled with placeholders. The host callback fixture passed. Compose checks covered local, test, 4A, 4B, 5, 6 and 7 projects. |
| HTTPS and MQTT | Seven integration groups passed, then eight with backend restart. Five persistence and broker-policy checks passed. Twelve Chromium checks passed. One report reached visible display in 1.995 seconds. |
| D1 AT6 | Room 08 on the isolated 4B stack used a Python client. The same valid reading stayed fresh at 60 and 120 seconds and became stale while online at 181 seconds. After disconnect, an unanswered request timed out in 15.13 seconds. The device went offline after 180.189 seconds with its active alert intact. |
| Wokwi | The private gateway ran the prepared Room 01 binary from the unchanged firmware against a freshly built backend. Report room-01-AE81F25B-000002 matched the duplicate ack, one database row, API history and Edge. Status, high, invalid, malformed, recovery and reboot checks passed. Delivery resumed in 3.546 seconds. |
| Overflow | Two oldest reports dropped. Sequences 14 to 73 retained all 60 serial timestamps. First recovery ack took 3.141 seconds and the queue drained in 298.516 seconds. Five fresh samples remained 60 seconds apart. All 76 first-boot SQL records matched API history. Reboot C2E4856F reset both counters. |
| Faults and access | Ten retry pairs had identical storage times. Ten concurrent clients stored distinct reports. Five malformed inputs, TLS hostname rejection, anonymous access, CSRF, logout, login throttling and MQTT credential checks passed. The broker partition produced no stored ack. The same report recovered in 3.202 seconds. |
| Recovery | A same-engine restore matched all seven table snapshots. Four alert episodes shared an opening timestamp. Their order changed after restore, causing the original list comparison to fail. The revised check validates newest-first order before comparing tied records by ID. The rerun passed API reads and a write confined to the copy. The original database returned to service and the temporary copy was removed. |

Local records are in evidence/iaq-p7, evidence/iaq-p4b/20261220T074626Z and .runtime in the coordinating checkout. The [release guide](RELEASE.md) covers reruns. The deployment tests stopped after verification. No endurance trial was restarted. Internet loss, independent acceptance and a receiving team's rebuild remain open.

## Combined handoff

The [live Wokwi run](role%201/PHASE_4B_LIVE.md) followed the Phase 6 rehearsal. All 82 first-boot reports matched API history. Recovery took 3.766 seconds. Draining 60 queued reports took 298.5 seconds. The [Phase 5 record](PHASE5.md) confirms that both trials stopped after about 34 minutes. Neither duration passed. The entries below describe individual revisions.

## Phase 6 provisional candidate, 20 December 2026

Role 1 ran local checks on Windows with PowerShell 7.6.9, .NET SDK 10.0.404, Docker Compose 5.5.1, PostgreSQL 17.12, Python 3.14.3, Paho 2.1.0, Requests 2.33.1 and Playwright 1.65.2. Use [the release runbook](RELEASE.md) to repeat the rehearsal. The archive manifest supplies its exact revision. Evidence below stays on the originating machine.

### Revisions and scope

- Phase 4A recorded the `cf5a9f6` baseline in `55c82b9`. It passed 24 unit, 8 integration with restart, 5 persistence and 12 browser checks. Offline and stale flags changed 179.74 seconds after client close with the active alert preserved. Those times predate the candidate changes. Phase 6 includes the SDK-only installer option from `5128a70`.
- The Role 3 report at `cf5a9f6` had zero bytes. The earlier connectivity and scenario claims lack a trace there. The current firmware matches Phase 4B `df7dfd6`, including deferred status publishing, safe handling of an ack during publish and the lost-ack command. Phase 6 built it with placeholder credentials using PlatformIO 6.2.0, Espressif32 6.9.0, ArduinoJson 7.4.3 and MQTT 2.6.0. RAM usage was 40,220 bytes and flash usage was 901,982 bytes. See `.runtime/pio.log`.
- The backend matches Phase 5 `f9c20ed`. Its first ack now uses PostgreSQL microsecond precision. Phase 5 also exercised a disposable restored database, authenticated reads, a new isolated MQTT write, malformed inputs, ten concurrent senders and broker partition recovery. The first network probe waited for socket closure and timed out. The delivery probe found no ack during the partition and recovered the same report in 3.26 seconds. See Phase 5 local restore, adverse and recovery logs. This was a separate database on the same Docker engine. The publisher includes queue logging from `2ea8bf3`. Phase 5 register `b5f51b9` records both 60-second publisher trials starting 20 December at 05:53:28 UTC. Four initial reports matched SQL and acknowledgements. Review actual elapsed time, delivery, restarts and interventions after 21 and 27 December around 05:55 UTC respectively. Whole-host internet loss and dashboard continuity remain open. Phase-specific orchestration and trial scripts remain in their own branches to keep their deployment targets out of this demo.

### Phase 6 runs

The first clean export at `33850ce` initialized empty project volumes. Its 24 unit tests, buffer checks and four accelerated Room 01 C# reports passed. After incorporating the timestamp fix, Role 1 rebuilt the API and reran the extended Chromium test at `8db0cca`. All traffic used `local-publisher`.

| UTC run on 20 December | Observation |
|---|---|
| 05:49:11, Room 09 | Nine browser checks passed. Report `verify-f327a5c352234874b5bb7b28efc7200c` reached visible display in 2.009 seconds. Reconnect and retry returned the same storage time and one history row. Alert counts were 0, 1, 1, 0. Settings saved and reverted. Status UUID `81b3f8f2-242d-4a83-8772-375c069e4538` matched MQTT. |
| 05:49:59, Room 01 | The host fixture compiled the candidate main.cpp with ArduinoJson and substituted board, clock and transport adapters. Python relayed packets to real MQTT/TLS with the helper source label. After a simulated lost ack, `room-01-2CF84761-000002` matched one SQL row, API history, original and duplicate acks at 05:49:59.488556 UTC. Chromium displayed the history values. Two highs, invalid, malformed and two normal readings passed. Replay retained ID and time. Overflow reported 60 queued and 2 discarded, then 0 and 0 after process restart. |
| 05:50:47, Room 09 and ten identities | All eight integration groups passed including conflicting reports and a retry after backend restart. A local adapter selected only the demo ports, CA, credentials and Compose project before invoking the integration suite with faults. |

Find the browser and integration JSON under `output/demo/evidence/iaq-p6/20261220T054911Z/` and `20261220T055047Z/` respectively. The development fixture and trace are in `.runtime/host/` and `.runtime/host.log`. The packaged fixture adapts Phase 4B `56cfe12` to the demo endpoints and Chromium. Host tests cannot establish board behaviour, Wokwi access, the 60-second cadence or 30-second firmware recovery. One browser latency sample cannot establish sustained performance. The 24-hour and seven-day gates require elapsed trials. No independent acceptance or external rebuild is claimed.

### Final rehearsal

At 05:55 UTC the clean `83dde76` export passed the 24 unit tests, buffer checks and all three Compose isolation checks. The publisher built without warnings or errors. After a stop and start with preserved volumes, all nine Chromium checks passed in `output/demo/evidence/iaq-p6/20261220T055526Z/browser.json`. The display sample took 2.007 seconds. Two normal reports and four accelerated recovery reports produced six queued events, six sends and six stored acknowledgements with zero pending or discarded at exit. See `.runtime/normal.log` and `.runtime/recovery.log`.

The final package adds only documentation and the adapted host fixture to that tree. The fixture passed at 05:56 UTC, including an inline ack during publish and rejection of unrelated acks. The original and duplicate for `room-01-9238428B-000002` both returned 05:56:36.730016 UTC. SQL contained one row. See `.runtime/host-final.log`. The Phase 5 trial stack remains separate.

## Phase 4A on 20 December 2026

Role 1 ran the simulator baseline on Windows x64 starting at 05:42 UTC. Application and firmware sources came from `cf5a9f6`. The setup and isolation changes are in `5128a70`. Tests used the Python MQTT clients with source `local-publisher`. The C# publisher ran its buffer checks. The ESP32-C3 build used placeholder credentials on port 18883 and never connected to a broker.

| Check | Expected and observed | Local evidence under `evidence/iaq-p4a/20261220T…` |
|---|---|---|
| ESP32-C3 release | Built ELF and BIN. RAM 40,220 bytes, flash 900,622 bytes | Build output in `.tools/fw-ac52bd8/.pio/build/esp32-c3-devkitm-1/` |
| API, publisher, SetupTool, BufferChecks and test project | All built with zero warnings and errors. 24 tests passed, none skipped. Queue overflow, churn, ordering and bounds passed | `.tools/buildcheck.log` |
| Isolation | Default and phase configurations passed. An occupied port blocked a second launch before startup | Three project volumes under `iaq-p4a_` |
| Offline and stale with active eCO2 alert | Both flags false at 178.732 s and true at 179.739 s after client close. Alert preserved within the 175 to 185 s test window | `055007Z/timing.json` |
| Standard integration | 7/7 passed, including ten sequential identities | `055008Z/integration.json` |
| Chromium dashboard | 7/7 passed. One matched report took 2.003 s from ingress to visible display against a 5 s target, using the same host clock | `055055Z/browser.json` and desktop and mobile screenshots |
| Chromium interaction | 5/5 passed. Both browser runs recorded zero page errors | `055115Z/browser.json` |
| Integration with backend restart | 8/8 passed, including the same seven checks. No acknowledgement during interruption. Retry succeeded after restart | `055122Z/integration.json` |
| Persistence and broker policy | 5/5 passed. Zero duplicate groups. Database outage retry stored one row. Cross-device and retained writes stored none | `055211Z/persistence.json` |

**Local baseline passed.** Recovery with `-SkipBuild` retained the credentials file hash. CA-verified health returned `ok` with database and MQTT connected. At 05:53 UTC all three phase containers had stopped with exit code 0. The everyday PostgreSQL container remained healthy. The six JSON reports contained no generated device or operator passwords. Raw reports and screenshots stay in this checkout.

### Reproduce Phase 4A

Use a dedicated Windows checkout with Docker Desktop running, Git, Python 3.14, OpenSSL and free loopback ports 18443 and 18883. Reserve `iaq-p4a` for this checkout. Keep its ignored `.secrets/test/` with its volumes. Run each command in a new process as shown.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/Install-Phase4A.ps1
.tools/pwsh/pwsh.exe -NoProfile -File scripts/Verify-Phase4A.ps1 -Stage Build
.tools/pwsh/pwsh.exe -NoProfile -File scripts/Verify-Phase4A.ps1 -Stage Stack
```

The runner selects `IAQ_PHASE4A=1` for PowerShell and Python. It runs the timing check first, then integration, both browser suites, integration with backend interruption and persistence with database interruption. It checks health again after recovery and stops only the phase project, retaining data. The first run used these commands in steps while the runner was being written. Build and Stack can also run together by omitting `-Stage`.

The host SDK 10.0.202 did not satisfy `global.json`. The local SDK 10.0.404 matched the repository SHA512. Other versions were PowerShell 7.5.4, Python 3.14.3, Compose 5.5.1, Playwright 1.66.1, Chromium headless shell 1260, PlatformIO 6.2.0, Espressif32 6.9.0, ArduinoJson 7.4.3 and MQTT 2.6.0. The first GCC build failed with `CreateProcess: No such file or directory`. A temporary drive mapping shortened the path and both builds then passed. The runner removes its mapping on exit.

Windows curl reported unknown revocation status for the private CA. Python verified the certificate and hostname with the generated test CA. Chromium used the existing temporary private CA exception. These checks cover a local baseline. They do not establish Wokwi runtime behavior, simultaneous load, sustained retention or independent acceptance.

## Local results on 17 December 2026

Both runs used Windows, PowerShell 7, .NET SDK 10.0.404, Docker Compose and simulated readings. The Python checks exercised the local broker, backend, database and dashboard. Neither run exercised Wokwi firmware or its gateway.

- **Phase 2** used an archive of `cc25eec`. The operator adjusted the database volume check in that copy for a temporary Compose project. The manual dashboard walkthrough also used the C# publisher with accelerated readings.
- **Isolated deployment** used `docs/resolve-discrepancies` at `59565dc` with uncommitted test deployment changes. The base commits have identical tracked contents. The second run used the new `iaq-test` project and separate credentials, certificates, ports and volumes. The commit alone cannot reproduce these edits.

| Check | Phase 2 | Isolated deployment |
|---|---|---|
| Backend unit tests | 24 passed | 24 passed, 0 failed, 0 skipped |
| C# publisher buffer | Passed | Passed |
| SetupTool build | Passed | Passed with no warnings or errors |
| Integration including backend restart | 8 passed | 8 passed |
| Persistence and broker policies | 5 passed | 5 passed |
| Dashboard functionality | 7 passed | 7 passed on rerun |
| Dashboard layout and interaction | 5 passed | 5 passed on rerun |
| Offline and stale transition with active alert preserved | 180.14 seconds | 180.30 seconds |
| Deployment isolation | Manual setup | Both Compose configurations passed the isolation check |
| Missing credentials with existing database | No separate result | Both projects refused credential generation |

The first two isolated browser launches ran zero checks because Playwright lacked its matching Chromium build. Both suites passed after installation. Browser automation used a private certificate exception. A separate HTTPS health check verified the test certificate against the generated CA and confirmed database and broker connectivity after restart.

The test project retained its credentials after restart. The everyday database stayed healthy while the test services stopped and restarted. The fault command rejected the everyday HTTPS endpoint.

## D6 interface review

On 17 December, Role 1 checked all 12 [HTTP operations](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md#http-api) on the isolated deployment described above using a Python HTTPS client with the test CA. The check read the device list, latest reading, history, alerts and settings, then submitted the existing settings unchanged. It verified login, logout, health and status polling. With no responder, the command changed from pending to timeout on a poll after 16 seconds.

The server returned 400 for invalid limits and oversized pages, 401 for an unauthenticated read, 403 for a missing CSRF token and 404 for a malformed command ID. This local check did not exercise every error path. Role 5 still owns the independent Postman run.

## Database recovery drill

On 17 December 2026, the [Role 4 recovery procedure](ROLE_4_IMPLEMENTATION_GUIDE.md#practice-backup-and-restore) restored an isolated test dump into a disposable PostgreSQL 17.12 container with networking disabled. Counts and sorted row checksums matched for 10 devices, 49 measurements, 10 threshold records, 40 alert states, 4 alert episodes, 3 status requests and 3 migration records. The temporary target was removed. The source deployment passed its health check after restart. Phase 5 later exercised the application on a restored copy as described above.

## Limits of the 17 December evidence

- The publisher checks cover queue overflow, repeated acknowledgements, duplicate reports, out-of-order acknowledgements and queue size. Firmware recovery within 30 seconds still needs a Wokwi run.
- The ten-device check sent reports sequentially. Role 5 still needs a simultaneous load spike and evidence for all four adverse scenarios on the integrated version.
- The persistence suite recorded live migrations, indexes and duplicate counts. It exercised cleanup with eight-day-old fixtures. A full schema comparison, application recovery and seven days of continuous operation require separate evidence.
- The offline check timed the backend response when reports stopped. It does not establish 24-hour stability or end-to-end dashboard latency.

See the [acceptance checklist](STATUS.md#integration-and-acceptance-checklist) and [D1 acceptance checks](Deliverable%20Submissions/D1_REQUIREMENTS%20By%20role%202.md#planned-acceptance-checks) for outstanding work.

## Reproduce the checks

Run from the repository root with the [required tools](README.md#requirements). The first three commands need no running services. The last resolves both Compose configurations using example values.

```powershell
dotnet test tests/Iaq.Tests/Iaq.Tests.csproj
dotnet run --project simulator/BufferChecks/BufferChecks.csproj
dotnet build simulator/SetupTool/SetupTool.csproj
pwsh -NoProfile -File ./tests/Verify-StackIsolation.ps1
```

Follow [test setup and browser checks](README.md#integration-and-browser-checks) and [disruptive checks and recovery](README.md#disruptive-checks). Run suites sequentially. The fault checks interrupt services. Reserve the test deployment before starting.

## Evidence and status labels

Phase 2 records are local under `evidence/phase2-*`. The isolated reports are under `evidence/iaq-test/` in UTC run directories dated 17 December 2026. Integration started at 10:00:56 UTC and persistence at 10:01:42. The timing report was saved at 10:05:28. Successful browser runs started at 10:05:34 and 10:05:50. These ignored files are available only in the originating workspace.

For each new run, record the tester, revision, local changes, source, environment, commands, expected and observed outcomes, timestamps and limitations. Keep summaries in Git. Share sanitized reports, screenshots and recordings through the group Drive when approved. Keep raw logs, private credentials and machine-specific paths out of shared evidence.

| Label | Meaning |
|---|---|
| Implemented | The behavior exists in source code. |
| Locally verified | A developer ran the check and recorded the outcome. |
| Independently verified | Role 5 reproduced the result independently. |
| Accepted | The evidence satisfies the agreed acceptance criteria for the stated scope. |
| Pending | Work or supporting evidence remains outstanding. |
| Out of scope | The agreed deliverable excludes this item. |
