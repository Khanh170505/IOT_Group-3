# Phase 5 simulator verification, 20 December 2026

Software Lead run on Windows, Docker Desktop Linux containers and PostgreSQL 17.
The short checks passed. Both duration trials were stopped early by request.
Neither duration was verified. All times below are UTC.
The isolated project is iaq-p5. Its only published ports are loopback HTTPS 25443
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

Raw files are local under evidence/iaq-p5, excluded from Git. Keep this worktree
while the trials run. The following index records the measured results.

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
were outside this run. Phase 4A at 55c82b9 tested the earlier backend. Preserve both
project selectors in LocalStack.ps1 and test_stack.py during integration. No merged
revision was tested here. Whole-host internet isolation and dashboard continuity
under WAN loss remain open. The trial publishers use an internal Docker network.
No host network settings were changed.

## Duration trials stopped early

Both publishers stopped at 06:27:28 on 20 December after about 34 minutes.
The observer stopped at 06:27:31. The backend, broker and database stayed up.
The trials directory contains stopped.txt and partial-report.txt. Use a new
interval for any future acceptance run.

### Code-based forecast

With uninterrupted service and timely acknowledgments, both publishers should
finish with every scheduled report committed once and no discards. This assumes
the host stays awake, Docker keeps running and storage remains available.
An outage that fills the 60-report RAM queue can cause loss on the next sample.
Neither publisher restarts automatically. Hourly retention can remove measurements
older than seven days, so compare cumulative IDs before cleanup.

Both C# publishers started at 05:53:28 on 20 December, source local-publisher,
normal 60 s cadence. Room-01 was configured for 1,442 cycles and room-02 for 10,082 cycles.
The extra cycle gives a minute of margin after each target. Earliest planned
finishes were 21 and 27 December respectively around 05:54:29. At 05:54:36 the
first two samples per room spanned 59.999 and 60.000 s. All four IDs had stored
acks and matching rows in initial-trial-rows.txt. No interventions or restarts
during that interval. Do not infer completion from scheduled dates.

From the worktree root use only read-only checks while running.

~~~powershell
$stack = @('compose','-p','iaq-p5','-f','compose.yaml','-f','compose.p5.yaml','--env-file','.secrets/p5/compose.env','-f','compose.trials.yaml')
docker @stack ps -a
docker @stack logs --tail 10 day week observer
.runtime/venv/Scripts/python.exe scripts/phase5_report.py
Get-Content evidence/iaq-p5/trials/observer.log -Tail 5
~~~

The trials directory holds revision.txt, containers.txt, day.jsonl, week.jsonl,
observer.log and rows.psv. Each minute the observer saves five overlapping minutes
of committed IDs before retention can expire them. The summary deduplicates by
device and ID. Allow one poll after the final ack. Delivery is confirmed unique
sent IDs divided by unique published IDs. Retries, never-published samples,
pending IDs and discards are separate. A missed observation is unconfirmed until
checked against PostgreSQL. Review daily counts, connection failures, sample gaps
over 65 s, observer gaps over 90 s, service logs and actual elapsed time. Record
any intervention and its UTC time in a separate local log. The gap thresholds are
review flags. Longest sample span alone cannot certify uninterrupted service.

Publishers exit after their count and have automatic restart disabled to prevent
a silent reset. Docker shutdown, suspend or restart can invalidate continuity.
Preserve partial logs and start a new qualifying interval after interruption.
After both runs finish and evidence is saved, stop only this stack with
`docker @stack stop`. This also stops the observer, which otherwise keeps polling.
Keep volumes, private credentials and evidence for handoff.

## Fresh reproduction only

Use an unused iaq-p5 project, a fresh checkout and free ports. Do not run these
commands during a trial. Use PowerShell 7, the pinned SDK and Python with requests
and paho-mqtt. Each command must succeed before continuing.

~~~powershell
$env:IAQ_PHASE5='1'
./scripts/Start-Local.ps1 -TestStack
python scripts/phase5.py precision burst malformed network
python scripts/verify_integration.py --faults
python scripts/verify_persistence.py
python scripts/phase5_restore.py
python scripts/phase5.py auth
dotnet publish simulator/Iaq.Publisher -p:UseAppHost=false -o .runtime/trial
docker build -t iaq-p5-publisher:local -f simulator/Iaq.Publisher/Dockerfile .runtime/trial
python scripts/start_phase5_trials.py
~~~

The auth check intentionally consumes a login window. Allow 60 seconds before
another login. Keep IAQ_PHASE5 set for the test commands. The stock scripts
otherwise target iaq-test. The launch script refuses to reuse a trials directory.
