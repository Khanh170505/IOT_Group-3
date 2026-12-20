"""All service checks use the isolated Compose project, including fault recovery."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / ".secrets/test"
PROJECT = "iaq-p4a" if os.getenv("IAQ_PHASE4A") == "1" else "iaq-test"
EVIDENCE = ROOT / "evidence" / PROJECT
URL = "https://localhost:18443"
MQTT_PORT = 18883
COMPOSE = [
    "docker", "compose", "-p", PROJECT, "-f", "compose.yaml",
    "-f", "compose.test.yaml", "--env-file", str(SECRETS / "compose.env"),
]
