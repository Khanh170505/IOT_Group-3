"""Wall-clock 180-second stale/alert-preservation check on real local services."""

import json
from datetime import datetime, timezone
from pathlib import Path
import time

import requests
from verify_integration import Device

ROOT = Path(__file__).resolve().parents[1]


def main():
    secret = json.loads(
        (ROOT / ".secrets/credentials.json").read_text(encoding="utf-8-sig")
    )
    passwords = {d["Username"]: d["Password"] for d in secret["Devices"]}
    session = requests.Session()
    session.trust_env = False
    session.verify = str(ROOT / ".secrets/ca.crt")
    base = "https://localhost:8443"
    prefix = "/api/devices/room-08"

    def get(path):
        response = session.get(base + path, timeout=10)
        response.raise_for_status()
        return response.json()

    token = get("/api/session")["csrf_token"]
    response = session.post(
        base + "/api/login",
        json={
            "username": secret["OperatorUsername"],
            "password": secret["OperatorPassword"],
        },
        headers={"X-CSRF-TOKEN": token},
        timeout=10,
    )
    response.raise_for_status()
    device = Device(
        "room-08", passwords["room-08"], ROOT / ".secrets/ca.crt", "localhost", 8883
    )
    time.sleep(0.2)
    for _ in range(2):
        device.stored(device.report())
    for _ in range(2):
        device.stored(device.report(eco2_ppm=1800))
    initial = get(prefix + "/latest")
    assert not initial["offline"] and any(
        a["metric"] == "eco2" for a in initial["active_alerts"]
    )
    device.close()
    started = time.monotonic()
    samples = []
    while True:
        elapsed = time.monotonic() - started
        data = get(prefix + "/latest")
        samples.append(
            {
                "elapsed_seconds": round(elapsed, 3),
                "offline": data["offline"],
                "stale": data["stale"],
            }
        )
        if data["offline"]:
            assert elapsed >= 175 and elapsed <= 185
            assert data["stale"] and any(
                a["metric"] == "eco2" for a in data["active_alerts"]
            )
            break
        assert elapsed <= 185, (
            "Expected offline by 180 seconds plus measurement tolerance"
        )
        if int(elapsed) % 30 == 0:
            print(f"Wall clock check running: {elapsed:.1f}s", flush=True)
        time.sleep(1)
    directory = (
        ROOT / "evidence" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "timing.json").write_text(
        json.dumps(
            {
                "source": "local-publisher",
                "method": "real wall clock; no fixture time or acceleration",
                "offline_after_seconds": elapsed,
                "active_alert_preserved": True,
                "samples": samples,
                "scope": "backend stale/offline only, not firmware trial",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"PASS 180s offline/stale with active alert preserved; evidence={directory}",
        flush=True,
    )


if __name__ == "__main__":
    main()
