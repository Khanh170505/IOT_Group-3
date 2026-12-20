"""D1 AT6. Check online but stale readings, then 180 seconds of silence."""

import json
from datetime import datetime, timezone
import time

import requests
from verify_integration import Device, eventually

from test_stack import EVIDENCE, MQTT_PORT, SECRETS, URL


def main():
    secret = json.loads(
        (SECRETS / "credentials.json").read_text(encoding="utf-8-sig")
    )
    passwords = {d["Username"]: d["Password"] for d in secret["Devices"]}
    session = requests.Session()
    session.trust_env = False
    session.verify = str(SECRETS / "ca.crt")
    base = URL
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
        "room-08", passwords["room-08"], SECRETS / "ca.crt", "localhost", MQTT_PORT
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

    def request_status(expected):
        token = get("/api/session")["csrf_token"]
        sent = time.monotonic()
        response = session.post(base + prefix + "/status",
            headers={"X-CSRF-TOKEN": token}, timeout=10)
        response.raise_for_status()
        uid = response.json()["command_id"]
        result = eventually(lambda: get(prefix + "/status/" + uid),
                            lambda r: r["state"] == expected, timeout=20)
        delay = time.monotonic() - sent
        if expected == "replied":
            assert result["reply"]["command_id"] == uid
            assert result["reply"]["device_id"] == "room-08"
            assert delay < 15
        else:
            assert 15 <= delay < 20
        return {"command_id": uid, "state": expected, "seconds": round(delay, 3)}

    last_sample = time.monotonic()
    replies = []
    for offset in (60, 120, 181):
        time.sleep(max(0, last_sample + offset - time.monotonic()))
        replies.append(request_status("replied"))
        current = get(prefix + "/latest")
        assert not current["offline"] and current["stale"] == (offset == 181)
        assert current["latest"]["report_id"] == initial["latest"]["report_id"]
        assert any(a["metric"] == "eco2" for a in current["active_alerts"])
        print(f"Status at {offset}s, stale={current['stale']}, online", flush=True)
    device.close()
    started = time.monotonic()
    replies.append(request_status("timeout"))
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
        EVIDENCE / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "timing.json").write_text(
        json.dumps(
            {
                "source": "local-publisher",
                "method": "real wall clock; no fixture time or acceleration",
                "offline_after_seconds": elapsed,
                "status_checks": replies,
                "stale_while_online": True,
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
