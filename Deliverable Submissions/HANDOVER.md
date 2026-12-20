# Handover dossier for the IAQ simulator

Give the receiver the full archive, including source, and this guide. The six sections follow Chapter 5, slides 17 and 78. Record the revision in source-manifest.json. This package is for classroom simulation. A receiving team still needs to demonstrate an unaided rebuild.

## 1. Rebuild and prove operation

Use a fresh Windows checkout on a machine with Docker Desktop in Linux container mode, PowerShell 7, the [.NET SDK and OpenSSL prerequisites](../README.md#requirements), internet for the first build and free ports 8443 and 8883. Avoid a pre-existing iaq-local project. From the extracted root, start the backend, broker and database with one command.

~~~powershell
pwsh -NoProfile -File ./scripts/Start-Local.ps1
~~~

Check [service health](https://localhost:8443/healthz) after configuring trust for the generated local CA as described in the [setup guide](../README.md#1-clone-and-start). Expect status ok and both database and MQTT true. Startup creates ten identities. It does not start a data source.

For a first measurement, leave the services running and start the helper in a separate terminal.

~~~powershell
dotnet run --project simulator/Iaq.Publisher -- --device room-01 --scenario normal --count 3
~~~

Confirm at least one stored acknowledgement and the same room, time and values on the dashboard. The source should be Local publisher. For firmware proof use the [separate Wokwi setup](../role%201/PHASE_4B_LIVE.md#prepare-a-fresh-checkout) in its own folder. It needs the IDE, gateway and a private firmware build. Record which path ran. The one-command claim covers the service stack only.

Stop the helper and run `pwsh -NoProfile -File ./scripts/Stop-Local.ps1` in the original folder. Keep the private folder with the persistent volumes. Never reset a receiver's data to work around a startup error.

## 2. What runs where

[D3](D3_SYSTEM_ARCHITECTURE%20By%20role%201.md) shows the four layers and ownership. [D4](D4_WIRING_REFERENCE%20By%20role%203.md) shows the installed serial connections. The board produces synthetic values. No real sensor, hospital, classroom or other physical site was instrumented.

## 3. Asset register

| ID | Location and use | Version and date | Access |
|---|---|---|---|
| room-01 | Wokwi ESP32-C3 on the lead's Windows host | Firmware Git tree 2380a43, verified 20 Dec 2026 | Individual device account and local CA |
| room-01 through room-10 | Logical room identities on the local host, exercised by software clients | Publisher from the archive revision, verified 20 Dec 2026 | One generated account per ID. Only one producer per ID at a time. |
| iaq-local | Receiver's local server, broker, database and dashboard | Archive revision, PostgreSQL 17, Mosquitto 2 and .NET 10 | Local operator login and separate backend account |

There is no physical installation date. The receiver records the host, setup date, manifest revision, chosen ports and custodian when deploying. Credentials are generated on that host. The administrator keeps .secrets private and gives each person only the access they need.

## 4. Operator guide

1. Open [the dashboard](https://localhost:8443/) on the server computer. Sign in with the operator account provided by the administrator.
2. Select the room. Check the source and time before reading the four cards. Times display in Vietnam time. eCO2 is an estimate and AQI uses a 1 to 5 scale. All readings are simulated.
3. Open history, choose the time range and select a point to inspect its value. A stale reading is at least three minutes old. An offline room has had no contact for three minutes.
4. Select **Request status**. A reply confirms contact. It does not refresh an old measurement. If there is no reply after 15 seconds, use the table below.
5. Review active alerts. Two fresh breaches open an alert and two fresh normal reports clear it. If authorized, record the original limits, change the selected room's limits, choose **Save thresholds** and check the saved values. Restore test changes and sign out.

## 5. Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| Browser cannot connect | Service stopped or wrong profile | Ask the administrator to check service health and the URL in the local access guide. |
| Certificate warning | Wrong hostname or missing trust | Stop. Confirm the hostname and verify the local CA with the administrator. Never bypass the warning. |
| Sign-in fails repeatedly | Wrong deployment or throttling | Check the local account, wait a minute and retry once. |
| Empty dashboard | No publisher or wrong room | Choose the producer's room and check its first stored acknowledgement. |
| Online but stale | Status replies continue without valid samples | Check history for invalid data and ask the operator running the simulator to send two normal readings. |
| Offline or command timeout | Producer stopped, wrong broker port or gateway down | Check source, gateway and broker. Stop conflicting clients before reconnecting. |
| Queue grows or discards increase | Storage acknowledgements stopped | Check database and broker health. Avoid rebooting while reports are pending. Record discarded counts. |
| Restart fails after moving folders | Existing volumes and new credentials disagree | Recover the matching original private folder and [follow the recovery guide](../ROLE_4_IMPLEMENTATION_GUIDE.md). |

## 6. Security dossier and limits

The [architecture](D3_SYSTEM_ARCHITECTURE%20By%20role%201.md), [interface contract](D6_INTERFACE_SPECIFICATION%20By%20role%205.md) and [verification register](../VERIFICATION.md) describe the implemented controls and tests. Section 4.5.5 was unavailable. Reconcile this inventory with its twelve official items before claiming full coverage.

| Boundary | Control and remaining check |
|---|---|
| Browser and operator | HTTPS, secure cookies, password hashing, CSRF and login throttling. One operator can read all rooms. Per-tenant isolation is outside this model. |
| Device and broker | CA-verified MQTT/TLS, separate passwords and topic ACLs. Check wrong-device writes, retained messages and invalid credentials. |
| Database | Private Compose network, generated password and persistent volumes. Do not claim TLS on every internal hop. Keep dumps private and rehearse restore. |
| Simulator | The serial test port can listen beyond localhost. Use a trusted isolated network, stop the simulator and close the IDE test window after the run. Confirm port 29417 is closed. |
| Secrets and incident response | Keep credentials, private keys, cookies, connection strings and firmware binaries out of submissions. Redact screenshots and exports. If exposed, stop affected clients, notify the custodian, rotate affected credentials and retest. |

## Receiving team's record

Record the package hash, receiver, host, start and end times, exact commands, health result, one matching report, issues, assistance requested and verdict. If clarification was needed, record where the guide failed, revise it and arrange a fresh unaided attempt. Keep the original result.
