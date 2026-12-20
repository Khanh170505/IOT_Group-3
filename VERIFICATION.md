# Verification register

Role 1 maintains local results. Role 5 records independent runs separately. Update this register and [project status](STATUS.md) after each run or change to the tested software, configuration or acceptance criteria.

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

On 17 December, Role 1 checked all 12 [HTTP operations](role%202/D6_INTERFACE_SPECIFICATION.md#http-api) on the isolated deployment described above using a Python HTTPS client with the test CA. The check read the device list, latest reading, history, alerts and settings, then submitted the existing settings unchanged. It verified login, logout, health and status polling. With no responder, the command changed from pending to timeout on a poll after 16 seconds.

The server returned 400 for invalid limits and oversized pages, 401 for an unauthenticated read, 403 for a missing CSRF token and 404 for a malformed command ID. This local check did not exercise every error path. Role 5 still owns the independent Postman run.

## Database recovery drill

On 17 December 2026, the [Role 4 recovery procedure](ROLE_4_IMPLEMENTATION_GUIDE.md#practice-backup-and-restore) restored an isolated test dump into a disposable PostgreSQL 17.12 container with networking disabled. Counts and sorted row checksums matched for 10 devices, 49 measurements, 10 threshold records, 40 alert states, 4 alert episodes, 3 status requests and 3 migration records. The temporary target was removed. The source deployment passed its health check after restart. Application checks against a restored copy remain pending.

## Limits of the evidence

- The publisher checks cover queue overflow, repeated acknowledgements, duplicate reports, out-of-order acknowledgements and queue size. Firmware recovery within 30 seconds still needs a Wokwi run.
- The ten-device check sent reports sequentially. Role 5 still needs a simultaneous load spike and evidence for all four adverse scenarios on the integrated version.
- The persistence suite recorded live migrations, indexes and duplicate counts. It exercised cleanup with eight-day-old fixtures. A full schema comparison, application recovery and seven days of continuous operation require separate evidence.
- The offline check timed the backend response when reports stopped. It does not establish 24-hour stability or end-to-end dashboard latency.

See the [acceptance checklist](STATUS.md#integration-and-acceptance-checklist) and [D1 acceptance checks](role%202/D1_REQUIREMENTS.md#planned-acceptance-checks) for outstanding work.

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
