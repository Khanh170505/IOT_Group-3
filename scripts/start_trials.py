"""Start once on the reserved, healthy test stack with a published simulator."""
import json
import subprocess

from verify_resilience import COMPOSE, EVIDENCE, ROOT, SECRETS, passwords, stamp, wait_ready

manifest = ROOT / "source-manifest.json"
revision = (json.loads(manifest.read_text())["revision"] if manifest.exists()
            else subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
wait_ready()
folder = EVIDENCE / "trials"
folder.mkdir(parents=True, exist_ok=False)
devices = [{"Username": name, "Password": passwords[name]} for name in ("room-01", "room-02")]
(SECRETS / "trial.json").write_text(json.dumps({"Devices": devices}), encoding="utf-8")
(folder / "revision.txt").write_text(f"{stamp()}\n{revision}\n")
command = [*COMPOSE, "-f", "compose.trials.yaml"]
subprocess.run([*command, "up", "-d", "--wait", "mosquitto"], cwd=ROOT, check=True)
wait_ready()
subprocess.run([*command, "up", "-d", "observer", "day", "week"], cwd=ROOT, check=True)
