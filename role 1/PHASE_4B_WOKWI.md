# Phase 4B Wokwi follow-up

Role 1, 20 December 2026. Firmware source at `56cfe12` matches `df7dfd6`.

Wokwi CLI 0.29.1 authenticated and ran the compiled ESP32-C3 in the cloud. I used a clean build with the public CA, port 28883 and the example placeholder password. The private local image stayed on this machine. Wokwi lint reported one informational warning that the board type is undocumented.

[Serial evidence for both runs](PHASE_4B_WOKWI_TRACE.txt). Both scenarios passed in the CLI. I verified the runner's clean build separately and checked its assertions against the saved serial logs.

The subsequent [private gateway test](PHASE_4B_LIVE.md) connected the actual simulated ESP32-C3 to the local broker and verified delivery. The cloud results here describe a separate run.

## What the simulator demonstrated

- Wi-Fi joined and NTP set UTC. The Wokwi serial monitor accepted normal, high and invalid while disconnected. It showed pending counts 1, 2 and 3. These counters establish enqueue behavior. They cannot establish payload contents or alert outcomes.
- The overflow command added 62 reports to those three. The firmware dropped IDs 000001 through 000005 in order, retained 60 and counted five discards. Serial reboot changed the boot ID from 56442067 to 33C2EAB3. The scenario also passed with the ELF included.
- With MQTT disconnected and no serial sample commands, boot 3882B881 sampled at 62,991 and 122,993 ms, an interval of 60,002 ms on the simulated board. UTC advanced from 07:00:05 to 07:01:05. A reconnect attempt failed. After ESP.restart, boot FEDE801E reported an empty queue and zero discards.
- The cloud connection to `host.wokwi.internal:28883` reset with errno 104 before MQTT authentication. The isolated local stack was running. There was no successful Wokwi MQTT session or stored ack. No broker ports were exposed beyond loopback.

## Repeat the offline checks

Use this prepared checkout with the Wokwi token set. The [runner](../tests/wokwi/run.py) builds in a temporary directory and omits the ELF to shorten upload time. The two scenarios consume Wokwi CI time. Use `--build-only` to skip cloud execution.

~~~powershell
$env:PLATFORMIO_CORE_DIR = "$HOME\p4b-pio"
$env:Path = "$PWD\.tools\venv\Scripts;$env:Path"
.tools/venv/Scripts/python.exe tests/wokwi/run.py
~~~

For direct MQTT acceptance, use an activated [Wokwi for VS Code private gateway](https://docs.wokwi.com/vscode/project-config) with the private local build and the [isolated stack instructions](PHASE_4B.md). Verify the route and both subscriptions before testing delivery. The host trace remains separate evidence for stored acknowledgements, duplicate handling, replay, malformed input, correlated status, database, API and dashboard.
