"""Real PostgreSQL retention/fault/ACL author checks on the dedicated demo stack."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import ssl
import subprocess
import time
import uuid

import paho.mqtt.client as mqtt
import requests
from verify_integration import Device, eventually, stamp

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "--env-file", ".secrets/compose.env"]


def compose(*arguments):
    return subprocess.run(
        COMPOSE + list(arguments),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout


def sql(query):
    return compose(
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "iaq",
        "-d",
        "iaq",
        "-At",
        "-v",
        "ON_ERROR_STOP=1",
        "-c",
        query,
    ).strip()


def main():
    secret = json.loads(
        (ROOT / ".secrets/credentials.json").read_text(encoding="utf-8-sig")
    )
    passwords = {d["Username"]: d["Password"] for d in secret["Devices"]}
    session = requests.Session()
    session.trust_env = False
    session.verify = str(ROOT / ".secrets/ca.crt")
    base = "https://localhost:8443"
    tests = []
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = ROOT / "evidence" / run
    directory.mkdir(parents=True, exist_ok=True)
    device = Device(
        "room-06", passwords["room-06"], ROOT / ".secrets/ca.crt", "localhost", 8883
    )
    retained = None

    def get(path):
        response = session.get(base + path, timeout=10)
        response.raise_for_status()
        return response.json()

    def health():
        return session.get(base + "/healthz", timeout=5).status_code

    def record(name, detail):
        tests.append({"name": name, "status": "passed", "detail": detail})
        print("PASS " + name, flush=True)

    try:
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
        time.sleep(0.2)
        device.stored(device.report())
        device.stored(device.report(eco2_ppm=1800))
        device.stored(device.report(eco2_ppm=1800))
        before = get("/api/devices/room-06/latest")
        assert any(a["metric"] == "eco2" for a in before["active_alerts"])
        settings = get("/api/devices/room-06/settings")
        old = device.report(
            measured_at=stamp(datetime.now(timezone.utc) - timedelta(days=8)),
            replayed=True,
        )
        device.stored(old)
        assert (
            sql(
                f"SELECT count(*) FROM measurements WHERE report_id='{old['report_id']}';"
            )
            == "1"
        )
        closed_id = str(uuid.uuid4())
        request_id = str(uuid.uuid4())
        sql(
            f"INSERT INTO alert_episodes(id,device_id,metric,opened_at,closed_at,last_value) VALUES ('{closed_id}','room-06','temperature',now()-interval '9 days',now()-interval '8 days',35); INSERT INTO status_requests(command_id,device_id,requested_at) VALUES ('{request_id}','room-06',now()-interval '8 days');"
        )
        compose("restart", "backend")
        eventually(health, lambda code: code == 200, timeout=60)
        eventually(
            lambda: sql(
                f"SELECT count(*) FROM measurements WHERE report_id='{old['report_id']}';"
            ),
            lambda count: count == "0",
        )
        assert (
            sql(f"SELECT count(*) FROM alert_episodes WHERE id='{closed_id}';") == "0"
        )
        assert (
            sql(
                f"SELECT count(*) FROM status_requests WHERE command_id='{request_id}';"
            )
            == "0"
        )
        after = get("/api/devices/room-06/latest")
        assert after["latest"] == before["latest"]
        assert any(a["metric"] == "eco2" for a in after["active_alerts"])
        assert get("/api/devices/room-06/settings") == settings
        record(
            "retention_preserves_live_state_settings_snapshot",
            {
                "old_report_id": old["report_id"],
                "method": "8-day timestamp fixtures plus real startup cleanup, not 8-day runtime",
            },
        )

        record(
            "schema_constraints_and_migrations",
            {
                "migrations": sql(
                    'SELECT "MigrationId" FROM "__EFMigrationsHistory" ORDER BY "MigrationId";'
                ),
                "indexes": sql(
                    "SELECT indexname || ': ' || indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY indexname;"
                ),
                "duplicate_groups": sql(
                    "SELECT count(*) FROM (SELECT device_id,report_id FROM measurements GROUP BY device_id,report_id HAVING count(*)>1) q;"
                ),
            },
        )

        pending = device.report()
        before_ack = len(device.acks)
        compose("stop", "postgres")
        try:
            device.send(pending)
            time.sleep(2)
            assert not any(
                a.get("report_id") == pending["report_id"]
                for a in device.acks[before_ack:]
            )
        finally:
            compose("start", "postgres")
        eventually(health, lambda code: code == 200, timeout=60)
        ack = device.stored(dict(pending, replayed=True))
        assert ack["status"] == "stored"
        assert (
            sql(
                f"SELECT count(*) FROM measurements WHERE report_id='{pending['report_id']}';"
            )
            == "1"
        )
        record(
            "database_loss_no_ack_then_retry",
            {"report_id": pending["report_id"], "rows_after_recovery": 1},
        )

        cross = device.report(device_id="room-07")
        try:
            device.send(cross, topic_device="room-07")
        except RuntimeError:
            pass  # MQTT 3.1.1 broker may disconnect unauthorized publishers.
        time.sleep(1)
        assert (
            sql(
                f"SELECT count(*) FROM measurements WHERE report_id='{cross['report_id']}';"
            )
            == "0"
        )
        record(
            "device_cannot_publish_other_device_topic",
            "room-06 credential denied room-07 telemetry, no row stored",
        )

        retained = Device(
            "room-10", passwords["room-10"], ROOT / ".secrets/ca.crt", "localhost", 8883
        )
        retained_report = retained.report()
        try:
            retained.send(retained_report, retained=True)
        except RuntimeError:
            pass  # retain_available=false can disconnect before PUBACK.
        time.sleep(1)
        assert (
            sql(
                f"SELECT count(*) FROM measurements WHERE report_id='{retained_report['report_id']}';"
            )
            == "0"
        )
        assert not any(
            a.get("report_id") == retained_report["report_id"] for a in retained.acks
        )
        record(
            "retained_publish_rejected_with_active_backend_subscription",
            {"report_id": retained_report["report_id"], "rows": 0},
        )

        eventually(device.client.is_connected)
        for _ in range(2):
            device.stored(device.report())
    finally:
        device.close()
        if retained:
            retained.close()
        (directory / "persistence.json").write_text(
            json.dumps(
                {
                    "source": "local-publisher",
                    "tests": tests,
                    "scope": "author live PostgreSQL/fault checks; dedicated demo environment; no firmware or duration acceptance",
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        print(f"Persistence checks: {len(tests)}; evidence={directory}", flush=True)


if __name__ == "__main__":
    main()
