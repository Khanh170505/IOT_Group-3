"""All service checks use the isolated Compose project, including fault recovery."""

import os
from pathlib import Path

if sum(os.getenv(key) == "1" for key in ("IAQ_PHASE4A", "IAQ_PHASE5", "IAQ_PHASE7")) > 1:
    raise SystemExit("Choose only one test deployment.")

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / ".secrets/test"
PROJECT = "iaq-p4a" if os.getenv("IAQ_PHASE4A") == "1" else "iaq-test"
if os.getenv("IAQ_PHASE7") == "1":
    PROJECT = "iaq-p7"
EVIDENCE = ROOT / "evidence" / PROJECT
URL = "https://localhost:18443"
MQTT_PORT = 18883
COMPOSE = [
    "docker", "compose", "-p", PROJECT, "-f", "compose.yaml",
    "-f", "compose.test.yaml", "--env-file", str(SECRETS / "compose.env"),
]

# Explicit opt-in for the reserved Phase 5 worktree only.
if os.environ.get("IAQ_PHASE5") == "1":
    PROJECT = "iaq-p5"
    SECRETS = ROOT / ".secrets/p5"
    EVIDENCE = ROOT / "evidence/iaq-p5"
    if (EVIDENCE / "trials").exists():
        raise SystemExit("Phase 5 trial logs exist. Keep disruptive tests off this deployment.")
    URL = "https://localhost:25443"
    MQTT_PORT = 25883
    COMPOSE = [
        "docker", "compose", "-p", "iaq-p5", "-f", "compose.yaml",
        "-f", "compose.p5.yaml", "--env-file", str(SECRETS / "compose.env"),
    ]
