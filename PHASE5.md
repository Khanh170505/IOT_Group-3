# Phase 5 simulator verification, 20 December 2026

Software Lead run on Windows, Docker Desktop Linux containers and PostgreSQL 17.
The short checks passed. Both duration trials were stopped early by request.
Neither duration was verified. All times below are UTC.
The original run used iaq-p5. The current [trial instructions](#repeat-the-publisher-trials) use iaq-test. Its only published ports are loopback HTTPS 25443
and MQTT TLS 25883. No other project's credentials or volumes were used.

## Results

Base cf5a9f6 failed D6 retry identity on verify-479585fba44442b19f6afb8aa0da544a.
The first stored_at ended in 42.2420855 and the retry in 42.242085.
PostgreSQL stores microseconds. Commit f9c20ed truncates the timestamp once,
before serializing the latest value and first ack. Ten fresh retry pairs matched
exactly and the existing integration suite now compares both timestamps.

The backend under test was f9c20ed. The trial and test code is at 2ea8bf3.
During initial setup the dedicated worktree used .secrets/test. Before the trials
I renamed that private directory to .secrets/p5, recreated only this project's
broker and backend with the same credentials and verified health. The Python
environment was local to .runtime/venv. PowerShell 7 and SDK 10.0.404 were
unavailable on PATH. I used an ignored setup copy with Windows PowerShell,
OpenSSL and SDK 10.0.202 for local tools and tests. Docker built the API.
The normal PowerShell 7 setup path below was not exercised here.

Raw files are local under evidence/iaq-p5, excluded from Git. The following index records the measured results.

| Check | Observed result | Local record |
|---|---|---|
| Unit suite | 24 passed, zero failed or skipped | unit.txt |
| AT2 retry defect | Original mismatch, then ten matching pairs | baseline.txt, live.txt |
| AT9 | Anonymous reads and status denied, wrong credentials 401, valid login, complete changed settings and logout denied without CSRF, settings unchanged, logout revoked client access. Five failed logins then 429 on the sixth in a fresh window. Anonymous and wrong-password MQTT both returned 135. Wrong TLS hostnames rejected on both ports. | live.txt, recovery.txt |
| AT2, AT4-7, server restart | 8/8 groups passed including duplicate, conflict, replay, invalid values, status correlation and retry after backend stop | 20261220T054858Z/integration.json |
| AT7-9 | 5/5 groups passed including dated cleanup, zero duplicate groups, database outage and retry, cross-device publish denial and retained publish rejection | 20261220T054946Z/persistence.json |
| Malformed input | Truncated JSON, extra field, quoted number, local time and missing validity yielded no ack or row. The next valid ID succeeded. | recovery.txt |
| Network loss | Detached only the broker network. No stored ack or row during partition. Reconnected the test client and replayed the same ID. Stored ack observed 3.26 s after reattachment. | recovery.txt |
| AT8 spike | Ten Python clients released together, 1.2112 ms spread between send calls. Ten matching acks and one row per ID. Separate C# --device all --count 1 run confirmed all ten identities. | live.txt, all.jsonl, all-rows.txt |
| Recovery | Quiesced writes, streamed pg_dump custom format in memory, restored to a new database on the same instance. Counts and sorted row checksums matched for 3 migrations, 10 devices, 49 measurements, 10 settings, 40 states, 3 episodes and 1 status request. Logged in and matched latest, history, settings and alerts. New MQTT report verify-a7715a61e69e40dea4630a43a040860c appeared through HTTPS, once in the copy and zero times in the original. Reconnected the original, repeated reads and dropped only the copy. | restore.txt, exits.txt |

The earlier adverse.txt attempt failed because the Docker proxy kept a client socket
open for 40 seconds. The final test verifies delivery and database state directly.
The initial live.txt partition check only held a report locally. Use recovery.txt
for the actual send during the partition. The recovery check uses an explicit
client reconnect. It does not time firmware reconnection. The restore check covers
application recovery on the same database server, not loss of that host.

Phase 4B at df7dfd6 includes f9c20ed and has the same backend. Its firmware changes
were outside this run. Phase 4A at 55c82b9 tested the earlier backend. No merged
revision was tested here. Whole-host internet isolation and dashboard continuity
under WAN loss remain open. The trial publishers use an internal Docker network.
No host network settings were changed.

## Duration trials stopped early

Both publishers stopped at 06:27:28 on 20 December after about 34 minutes.
The observer stopped at 06:27:31. The backend, broker and database stayed up.
The trials directory contains stopped.txt and partial-report.txt. Use a new
interval for any future acceptance run.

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
