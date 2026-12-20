"""All service checks use the isolated Compose project, including fault recovery."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / ".secrets/test"
EVIDENCE = ROOT / "evidence/iaq-test"
URL = "https://localhost:18443"
MQTT_PORT = 18883
COMPOSE = [
    "docker", "compose", "-p", "iaq-test", "-f", "compose.yaml",
    "-f", "compose.test.yaml", "--env-file", str(SECRETS / "compose.env"),
]

if (EVIDENCE / "trials").exists():
    raise SystemExit("Trial logs exist. Stop the trial services and archive the trials directory before running disruptive checks.")
