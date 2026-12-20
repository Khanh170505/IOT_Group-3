# IAQ simulator release candidate

The source manifest identifies the revision. [Role 1 verification](VERIFICATION.md) covers the combined backend and firmware. For an independent run, record the manifest revision, machine, source, start and end times, failures and evidence with each test in the [requirements matrix](role%202/REQUIREMENTS_MATRIX.md).

Use a separate fresh folder for the [Wokwi integration test](#live-wokwi-checks). The demo instructions below use a different Compose project and ports. Do not run two clients with the same account against one broker. Keep private configuration on the receiving machine.

Use this package for a local rehearsal. [Verification](VERIFICATION.md) records the developer checks. [Status](STATUS.md#integration-and-acceptance-checklist) lists the remaining gates. Keep the archive local until the team approves distribution.

## Repeat the combined regression

Reserve a fresh checkout and the isolated iaq-test project. Follow the [integration](README.md#integration-and-browser-checks) and [disruptive](README.md#disruptive-checks) checks on ports 18443 and 18883. Keep the test services running for the next commands. Do not share this deployment with another checkout or an active trial.

With the test services still running, use these additional checks. They interrupt this test broker and API. The restore check creates and removes a temporary database on the same engine. The login limit check runs last because it deliberately triggers the rate limit.

~~~powershell
python scripts/verify_resilience.py precision burst malformed network
python scripts/verify_restore.py
python scripts/verify_resilience.py auth
pwsh -NoProfile -File scripts/Stop-Local.ps1 -TestStack
~~~

## Produce and check the archive

From a clean Git checkout run `python scripts/export_delivery.py`. The exporter reads HEAD, checks for generated credentials and private keys, and prints the archive name, file count and SHA-256. It excludes ignored files and raw evidence. Review committed changes for unrelated secrets as well. Compare the hash with the handoff before opening the archive. The embedded manifest identifies the commit. Repeating the export with the same Git tree, Python and compression library should give the same bytes. Container base tags and package downloads can change.

In PowerShell 7 set `$zip` to the archive path. Use a fresh folder on a machine with the [required tools](README.md#requirements). Keep the extracted folder with its matching private configuration.

```powershell
Get-FileHash $zip -Algorithm SHA256
if (Test-Path ./demo) { throw 'Choose an empty destination' }
Expand-Archive -LiteralPath $zip -DestinationPath ./demo
Set-Location ./demo
$m = Get-Content ./source-manifest.json -Raw | ConvertFrom-Json
$m.revision
foreach ($f in $m.files) {
    if ((Get-FileHash -LiteralPath $f.path -Algorithm SHA256).Hash -ne $f.sha256) { throw $f.path }
}
# If the pinned SDK is missing, run the next two lines.
# ./scripts/Get-PortableTools.ps1 -SdkOnly
# $env:PATH = "$PWD/.tools/dotnet;$env:PATH"
pwsh -NoProfile -File tests/Verify-StackIsolation.ps1
dotnet test tests/Iaq.Tests/Iaq.Tests.csproj
dotnet run --project simulator/BufferChecks
```

## Start and rehearse

Reserve project `iaq-p6` and loopback ports 38443 and 38883. Check for surviving project volumes and containers before first use. If occupied, use the original deployment folder or a fresh Docker engine. Never substitute another stack's credentials. Clear any inherited Compose password or authentication overrides before startup. Omission of `-DemoStack` targets the normal deployment.

```powershell
docker ps -a --filter label=com.docker.compose.project=iaq-p6
docker volume ls --filter name=iaq-p6_
pwsh -NoProfile -File scripts/Start-Local.ps1 -DemoStack
python -m venv .venv
$py = '.venv/Scripts/python.exe'
& $py -m pip install -r tests/requirements.txt
& $py -m playwright install chromium --only-shell
& $py -c "import requests; r=requests.get('https://localhost:38443/healthz',verify='.secrets/p6/ca.crt',timeout=10); r.raise_for_status(); print(r.status_code)"
& $py tests/browser_smoke.py --demo
```

The browser test uses Room 09 with default limits. Keep that identity free. It records nine checks and screenshots under `evidence/iaq-p6/<UTC>/`. Require a successful exit and all nine results. A failed run can leave a partial report. Check the original eCO2 limit after an interruption. The test uses a temporary browser context with a certificate exception and separately verifies HTTPS against the private CA. The normal integration and fault scripts target `iaq-test`. Do not run them as demo commands.

1. Open https://localhost:38443/ using a browser profile that trusts the demo CA. Sign in privately using `.secrets/p6/ACCESS.md`. Keep the login and developer tools off the projector.
2. Select Room 01. Identify the source as the local C# publisher. Explain estimated eCO2 in ppm and ENS160 AQI on the 1 to 5 scale. Run the following in the extracted root.

```powershell
$device = @('--port','38883','--secrets','.secrets/p6/credentials.json','--ca','.secrets/p6/ca.crt','--device','room-01')
dotnet run --project simulator/Iaq.Publisher -- @device --scenario normal --count 2 --interval 5
dotnet run --project simulator/Iaq.Publisher -- @device --scenario recovery --count 4 --interval 8
dotnet run --project simulator/Iaq.Publisher -- @device --listen-only --listen-seconds 120
```

3. The two normal readings establish a baseline. Two highs should activate four alerts, then two normal readings should clear them. Show history, the source label and timestamps. This is accelerated. Omit the interval for 60-second sampling.
4. During the listener window request status. Show the buffer and discard counts. Save a valid temporary threshold, reload to check persistence and restore the original. Show the Room 09 report ID and status UUID in the rehearsal JSON. The history table shows values and time. Its API response carries report IDs. The reconnect test resends an acknowledged report and checks one history record and an unchanged storage time.
5. For [firmware](firmware/README.md), stop the Room 01 helper first. Use port 38883 with the Room 01 password and public CA from `.secrets/p6/`. Only identify a run as Wokwi after verifying the gateway and observing live firmware data. If unavailable, use the labeled publisher and disclose the missing device checks.

## Optional host firmware rehearsal

Reserve Room 01 with default limits and fewer than 100 recent rows. Stop its publisher. This writes test history. Use a C++17 compiler, OpenSSL, the Python environment above and ArduinoJson 7.4.3 headers. Set `$headers` to the ArduinoJson src directory, for example under `firmware/.pio/libdeps/esp32-c3-devkitm-1/ArduinoJson/src` after a PlatformIO build. Run from the extracted root.

```powershell
New-Item -ItemType Directory -Force .tools/host-include | Out-Null
foreach ($name in 'Arduino','WiFi','WiFiClientSecure','MQTT') {
    New-Item -ItemType File -Force ".tools/host-include/$name.h" | Out-Null
}
Copy-Item firmware/include/secrets.h.example .tools/host-include/secrets.h
g++.exe -std=c++17 "-I$headers" '-I.tools/host-include' tests/firmware-host/driver.cpp -o .tools/host.exe
if ($LASTEXITCODE) { throw 'Host build failed' }
& $py tests/firmware-host/check.py
```

The driver substitutes board interfaces and advances a test clock. Python relays its packets with source `local-publisher`. Expect the inline ack test, a single stored row despite retry, a matching dashboard time, alert recovery, replay, overflow and process restart. This run cannot measure ESP32 timing.

## Shutdown and recovery

Sign out. Stop with `pwsh -NoProfile -File scripts/Stop-Local.ps1 -DemoStack`. Keep the private folder and all three volumes together. Restart from the same folder with the start command above. If startup fails, check Docker Desktop, ports, CA expiry and the matching secrets before retrying. Inspect service status with `docker compose -p iaq-p6 -f compose.yaml -f compose.demo.yaml --env-file .secrets/p6/compose.env ps`. Keep logs private. Never print resolved Compose configuration or remove volumes during recovery.

## Live Wokwi checks

Use a fresh checkout on a trusted network with no existing iaq-p4b deployment. From its root run these commands with PowerShell 7 and Python 3.11.

~~~powershell
pwsh -NoProfile -File scripts/Start-Local.ps1 -WokwiStack
python -m venv .tools/venv
.tools/venv/Scripts/python.exe -m pip install pyserial requests playwright
~~~

Follow the [firmware setup](firmware/README.md) using the generated room-01 credentials, CA and MQTT port 28883. Set rfc2217ServerPort = 29417 under [wokwi] in the local firmware/wokwi.toml. The serial port can listen on all interfaces. Use a licensed gateway, Edge and OpenSSL. Keep the binary private.

Reserve room-01, start a fresh simulation with default thresholds and wait for the first stored acknowledgement. With fewer than 400 readings today, run the [test stages](tests/wokwi/live.py) consecutively. They write measurements and trigger alerts. Allow about five minutes for backlog replay.

~~~powershell
$env:PYTHONUTF8 = '1'
.tools/venv/Scripts/python.exe tests/wokwi/live.py trace
.tools/venv/Scripts/python.exe tests/wokwi/live.py fault
.tools/venv/Scripts/python.exe tests/wokwi/live.py drain
~~~

Stop Wokwi, close its IDE window and confirm port 29417 is closed. Run pwsh -NoProfile -File scripts/Stop-Local.ps1 -WokwiStack to stop the test services.

## Repeat the publisher trials

Use a fresh dedicated checkout after the [regression checks](RELEASE.md#repeat-the-combined-regression). Reserve iaq-test exclusively. The publishers exercise the backend and do not establish firmware uptime. Keep Docker running and disable host sleep for the interval.

~~~powershell
pwsh -NoProfile -File scripts/Start-Local.ps1 -TestStack
dotnet publish simulator/Iaq.Publisher -p:UseAppHost=false -o .runtime/trial
docker build -t iaq-test-publisher:local -f simulator/Iaq.Publisher/Dockerfile .runtime/trial
python scripts/start_trials.py
~~~

Room 01 sends 1,442 samples and Room 02 sends 10,082 at one-minute intervals. The observer samples stored IDs every minute. Wait at least one observation after the last acknowledgement. Run the report before stopping the entire project, including the observer.

~~~powershell
python scripts/report_trials.py
docker compose -p iaq-test -f compose.yaml -f compose.test.yaml -f compose.trials.yaml --env-file .secrets/test/compose.env stop
~~~

Record elapsed time, interruptions, retries, delivery and manual interventions separately. Archive evidence/iaq-test/trials after shutdown before reusing the test deployment. Keep private credentials with their volumes.
