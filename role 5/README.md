# Group 3 testing and presentation

Start with the [current acceptance results](Results.md) and [requirements matrix](../role%202/REQUIREMENTS_MATRIX.md).

Earlier Role 5 automated rerun on 20 December 2026, base cf5a9f6 plus the loopback fix in this branch. macOS arm64, Python 3.12, .NET SDK 10.0.405, Docker Desktop Linux containers. Codex executed the tests locally for Role 5. These results cover simulated traffic and real services. The ESP32-C3 firmware compiled with PlatformIO. See [Wokwi acceptance](Wokwi.md) for the subsequent ESP32 run.

## Reproduce

Run from the repository root. Reserve iaq-test exclusively. The fault suite interrupts services. Keep the demo on 8443 and 8883 separate. On this Mac prepend /usr/local/share/dotnet to PATH before running .NET commands.

```sh
pwsh -NoProfile -File scripts/Start-Local.ps1 -TestStack
python3 -m venv .runtime/venv
source .runtime/venv/bin/activate
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
dotnet test tests/Iaq.Tests
dotnet run --project simulator/BufferChecks
dotnet build simulator/SetupTool
python scripts/verify_integration.py
python scripts/verify_integration.py --faults
python scripts/verify_persistence.py
python tests/browser_smoke.py
python tests/ui_polish_smoke.py
python scripts/verify_timing.py
python 'role 5/boundaries.py'
python 'role 5/permissions.py'
python scripts/verify_resilience.py burst precision malformed network auth
python 'role 5/scenarios.py'
```

Run Postman before the auth test or wait a minute afterwards. Stop on failure and check health before continuing. Keep evidence/iaq-test and .secrets private. The original scripts retain their author labels. See [the matrix](Matrix.md) for the independent run index and [D8](../Deliverable%20Submissions/D8_FAULT_LOG%20By%20role%205.md) for incidents.

## Postman

Import both Airspace JSON files into a private local workspace. Select Isolated test. Use the local username and password from .secrets/test/ACCESS.md. Never sync or export populated variables. Add .secrets/test/ca.crt as a CA in Postman. Keep TLS verification and cookies enabled. Start with an empty localhost cookie jar dedicated to this run. Run all 23 requests in order once against https://localhost:18443. The collection refreshes CSRF on session changes and restores room-05 thresholds. If interrupted during a write, restore the initial GET settings response with a fresh authenticated token before repeating. Wait a minute after a 429.

Newman executed all 23 assertions successfully, including denied requests and restored settings. A 202 and matching ID prove command submission. A device reply requires the separate MQTT test.

## Team handoff

Keep slides and backup videos private. D7 contains two reviewed dashboard captures. See [D7](../Deliverable%20Submissions/D7_DEMO%20By%20role%205.md) for the sequence. Role 2 can use the matrix for self-assessment. Role 4 can include the reviewed files in the internal package.
