"""Start once on the reserved, healthy Phase 5 stack with a published simulator."""
import json
import subprocess

from phase5 import COMPOSE, EVIDENCE, ROOT, SECRETS, passwords, stamp, wait_ready

wait_ready()
folder = EVIDENCE / "trials"
folder.mkdir(parents=True, exist_ok=False)
devices = [{"Username": name, "Password": passwords[name]} for name in ("room-01", "room-02")]
(SECRETS / "trial.json").write_text(json.dumps({"Devices": devices}), encoding="utf-8")
(folder / "revision.txt").write_text(stamp() + "\n" + subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True))
command = [*COMPOSE, "-f", "compose.trials.yaml"]
subprocess.run([*command, "up", "-d", "--wait", "mosquitto"], cwd=ROOT, check=True)
wait_ready()
subprocess.run([*command, "up", "-d", "observer", "day", "week"], cwd=ROOT, check=True)
