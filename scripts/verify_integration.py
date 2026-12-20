"""Author verification over real HTTPS/MQTT services; never Wokwi acceptance.

Requires requests and paho-mqtt. Run from project root after Start-Local.ps1 -TestStack.
Secrets stay local. Results contain only inputs without credentials and observations.
"""

from __future__ import annotations

import argparse
import copy
import json
import ssl
import subprocess
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt
import requests

from test_stack import COMPOSE, EVIDENCE, MQTT_PORT, SECRETS, URL, ROOT
UTC = timezone.utc


def stamp(value=None):
    return (value or datetime.now(UTC)).isoformat().replace("+00:00", "Z")


def eventually(action, predicate=lambda value: bool(value), timeout=15):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        try:
            last = action()
        except (requests.ConnectionError, requests.Timeout) as error:
            last = str(error)
            time.sleep(0.15)
            continue
        if predicate(last):
            return last
        time.sleep(0.15)
    raise AssertionError(f"Timed out waiting for result; last={last!r}")


class Device:
    def __init__(self, identity, password, ca, host, port):
        self.identity = identity
        self.acks = []
        self.commands = []
        self.reply_enabled = True
        self.ready = threading.Event()
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"verify-{identity}-{uuid.uuid4().hex[:8]}",
        )
        self.client.username_pw_set(identity, password)
        self.client.tls_set_context(ssl.create_default_context(cafile=str(ca)))
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        # Compose binds the test broker to IPv4 loopback only.
        loopback = "127.0.0.1" if host == "localhost" else ""
        self.client.connect(loopback or host, port, 30, bind_address=loopback)
        self.client.loop_start()
        if not self.ready.wait(10):
            raise AssertionError(f"MQTT connect timed out: {identity}")

    def on_connect(self, client, userdata, flags, reason, properties):
        if not reason.is_failure:
            client.subscribe(
                [
                    (f"iaq/v1/{self.identity}/ack", 1),
                    (f"iaq/v1/{self.identity}/command", 1),
                ]
            )
            self.ready.set()

    def on_message(self, client, userdata, message):
        body = json.loads(message.payload)
        if message.topic.endswith("/ack"):
            self.acks.append(body)
        else:
            self.commands.append(body)
            if self.reply_enabled:
                self.send(
                    {
                        "device_id": self.identity,
                        "command_id": body["command_id"],
                        "state": "online",
                        "buffer_size": 0,
                        "discard_count": 0,
                        "source": "local-publisher",
                    },
                    "status",
                )

    def report(self, **changes):
        value = {
            "device_id": self.identity,
            "report_id": f"verify-{uuid.uuid4().hex}",
            "measured_at": stamp(),
            "temperature_c": 25,
            "humidity_rh": 50,
            "eco2_ppm": 600,
            "aqi": 2,
            "valid": True,
            "source": "local-publisher",
            "replayed": False,
        }
        value.update(changes)
        return value

    def send(self, value, suffix="telemetry", retained=False, topic_device=None):
        payload = (
            value if isinstance(value, str) else json.dumps(value, allow_nan=False)
        )
        info = self.client.publish(
            f"iaq/v1/{topic_device or self.identity}/{suffix}",
            payload,
            qos=1,
            retain=retained,
        )
        info.wait_for_publish(timeout=5)

    def stored(self, value):
        before = len(self.acks)
        self.send(value)
        return eventually(
            lambda: next(
                (
                    a
                    for a in self.acks[before:]
                    if a.get("report_id") == value["report_id"]
                ),
                None,
            )
        )

    def no_ack(self, value):
        before = len(self.acks)
        self.send(value)
        time.sleep(1.2)
        assert not any(
            a.get("report_id") == value.get("report_id") for a in self.acks[before:]
        ), "Rejected input received stored ack"

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=URL)
    parser.add_argument("--mqtt-host", default="localhost")
    parser.add_argument("--mqtt-port", type=int, default=MQTT_PORT)
    parser.add_argument(
        "--faults",
        action="store_true",
        help="Stop/restart project backend; dedicated demo environment only",
    )
    args = parser.parse_args()
    if args.faults and (args.url, args.mqtt_host, args.mqtt_port) != (URL, "localhost", MQTT_PORT):
        parser.error("--faults requires the isolated iaq-test endpoints")
    secret = json.loads(
        (SECRETS / "credentials.json").read_text(encoding="utf-8-sig")
    )
    ca = SECRETS / "ca.crt"
    session = requests.Session()
    session.verify = str(ca)
    session.trust_env = False
    results = []
    devices = []
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    directory = EVIDENCE / run_id
    directory.mkdir(parents=True, exist_ok=True)

    def check(name, action):
        started = time.monotonic()
        try:
            detail = action()
            results.append(
                {
                    "name": name,
                    "status": "passed",
                    "seconds": round(time.monotonic() - started, 3),
                    "detail": detail,
                }
            )
            print(f"PASS {name}", flush=True)
        except Exception as error:
            results.append(
                {
                    "name": name,
                    "status": "failed",
                    "seconds": round(time.monotonic() - started, 3),
                    "detail": str(error),
                }
            )
            print(f"FAIL {name}: {error}", flush=True)
            raise

    def get(path):
        response = session.get(args.url + path, timeout=10)
        response.raise_for_status()
        return response.json()

    def mutate(method, path, data=None, expected=200):
        token = get("/api/session")["csrf_token"]
        response = session.request(
            method,
            args.url + path,
            json=data,
            headers={"X-CSRF-TOKEN": token},
            timeout=10,
        )
        assert response.status_code == expected, (
            f"{method} {path}: {response.status_code} {response.text[:300]}"
        )
        return response.json() if response.content else None

    prefix = "/api/devices/room-09"
    original_settings = None
    try:

        def security():
            denied = session.get(args.url + "/api/devices", timeout=10)
            assert denied.status_code == 401
            mutate(
                "POST",
                "/api/login",
                {
                    "username": secret["OperatorUsername"],
                    "password": secret["OperatorPassword"],
                },
            )
            assert get("/api/session")["authenticated"]
            previous = get(prefix + "/settings")
            valid_change = dict(
                previous, eco2_max=1500 if previous["eco2_max"] != 1500 else 1600
            )
            denied = session.put(
                args.url + prefix + "/settings", json=valid_change, timeout=10
            )
            assert denied.status_code == 403 and "error" in denied.json()
            assert get(prefix + "/settings") == previous
            assert len(get("/api/devices")) == 10
            return "Anonymous API denied; cookie login; CSRF missing denied; 10 identities configured"

        check("https_auth_csrf_devices", security)
        original_settings = get(prefix + "/settings")
        defaults = {
            "temperature_min": 18,
            "temperature_max": 30,
            "humidity_min": 30,
            "humidity_max": 70,
            "eco2_max": 1000,
            "aqi_max": 3,
        }
        mutate("PUT", prefix + "/settings", defaults)
        credentials = {d["Username"]: d["Password"] for d in secret["Devices"]}
        device = Device(
            "room-09", credentials["room-09"], ca, args.mqtt_host, args.mqtt_port
        )
        devices.append(device)
        time.sleep(0.3)

        def dedupe():
            report = device.report()
            first = device.stored(report)
            assert first["duplicate"] is False
            duplicate = dict(report, replayed=True)
            second = device.stored(duplicate)
            assert second["duplicate"] is True
            assert second["stored_at"] == first["stored_at"]
            measured = datetime.fromisoformat(
                report["measured_at"].replace("Z", "+00:00")
            )
            params = requests.compat.urlencode(
                {
                    "from": stamp(measured - timedelta(seconds=1)),
                    "to": stamp(measured + timedelta(seconds=1)),
                    "pageSize": 500,
                }
            )
            history = get(prefix + "/history?" + params)["items"]
            assert sum(x["report_id"] == report["report_id"] for x in history) == 1
            device.no_ack(dict(report, eco2_ppm=1200))
            latest = get(prefix + "/latest")["latest"]
            assert latest["report_id"] == report["report_id"]
            assert latest["source"] == "local-publisher"
            return {
                "report_id": report["report_id"],
                "acks": [first, second],
                "rows": 1,
            }

        check("stored_ack_duplicate_and_conflict", dedupe)

        def alerts():
            for _ in range(2):
                device.stored(device.report())
            assert not get(prefix + "/latest")["active_alerts"]
            device.stored(device.report(eco2_ppm=1500, aqi=4))
            assert not get(prefix + "/latest")["active_alerts"]
            device.stored(device.report(eco2_ppm=1500, aqi=4))
            active = get(prefix + "/latest")["active_alerts"]
            assert {a["metric"] for a in active} == {"eco2", "aqi"}
            saved = mutate("PUT", prefix + "/settings", dict(defaults, eco2_max=2000))
            assert saved["eco2_max"] == 2000
            assert len(get(prefix + "/latest")["active_alerts"]) == 2
            device.stored(device.report())
            assert len(get(prefix + "/latest")["active_alerts"]) == 2
            device.stored(device.report())
            assert not get(prefix + "/latest")["active_alerts"]
            mutate("PUT", prefix + "/settings", defaults)
            return "Two fresh breaches activate; settings preserve active; two fresh normal clear"

        check("alert_activation_settings_recovery", alerts)

        def replay_invalid():
            current = device.report()
            device.stored(current)
            old = device.report(
                measured_at=stamp(datetime.now(UTC) - timedelta(minutes=10)),
                eco2_ppm=2000,
                aqi=5,
                replayed=True,
            )
            device.stored(old)
            assert (
                get(prefix + "/latest")["latest"]["report_id"] == current["report_id"]
            )
            invalid = device.report(valid=False, eco2_ppm=2000)
            device.stored(invalid)
            assert (
                get(prefix + "/latest")["latest"]["report_id"] == current["report_id"]
            )
            assert not get(prefix + "/latest")["active_alerts"]
            device.no_ack(device.report(aqi=6))
            device.no_ack(
                device.report(
                    measured_at=stamp(datetime.now(UTC) + timedelta(minutes=1))
                )
            )
            return {
                "current_report": current["report_id"],
                "replay_report": old["report_id"],
                "invalid_report": invalid["report_id"],
            }

        check("replay_invalid_future_validation", replay_invalid)

        def history_bounds():
            invalid_paths = [
                "/history?pageSize=501",
                "/history?page=0",
                "/history?from=2026-01-01T00:00:00Z&to=2026-01-10T00:00:00Z",
            ]
            for path in invalid_paths:
                assert (
                    session.get(args.url + prefix + path, timeout=10).status_code == 400
                )
            result = get(prefix + "/history?pageSize=2")
            assert len(result["items"]) <= 2 and result["page_size"] == 2
            assert (
                session.get(
                    args.url + "/api/devices/unknown/latest", timeout=10
                ).status_code
                == 404
            )
            return "History bounded/paginated; invalid parameters and unknown device rejected"

        check("history_bounds_and_unknown_device", history_bounds)

        def status_reply():
            command = mutate("POST", prefix + "/status", expected=202)
            result = eventually(
                lambda: get(prefix + "/status/" + command["command_id"]),
                lambda x: x["state"] == "replied",
            )
            assert result["reply"]["device_id"] == "room-09"
            assert result["reply"]["buffer_size"] == 0
            return {"command_id": command["command_id"], "state": result["state"]}

        check("mqtt_status_correlation", status_reply)

        def ten_identities():
            report_ids = []
            for index in range(1, 11):
                identity = f"room-{index:02}"
                if identity == "room-09":
                    node = device
                else:
                    node = Device(
                        identity,
                        credentials[identity],
                        ca,
                        args.mqtt_host,
                        args.mqtt_port,
                    )
                    devices.append(node)
                    time.sleep(0.15)
                report = node.report()
                node.stored(report)
                latest = get(f"/api/devices/{identity}/latest")["latest"]
                assert latest["report_id"] == report["report_id"]
                report_ids.append(
                    {"device_id": identity, "report_id": report["report_id"]}
                )
            return report_ids

        check("ten_device_mqtt_persistence", ten_identities)

        if args.faults:

            def restart_backend():
                command = COMPOSE
                subprocess.run(
                    command + ["stop", "backend"],
                    cwd=ROOT,
                    check=True,
                    capture_output=True,
                )
                report = device.report()
                before = len(device.acks)
                try:
                    device.send(report)
                    time.sleep(1)
                    assert not any(
                        a.get("report_id") == report["report_id"]
                        for a in device.acks[before:]
                    )
                finally:
                    subprocess.run(
                        command + ["start", "backend"],
                        cwd=ROOT,
                        check=True,
                        capture_output=True,
                    )
                eventually(
                    lambda: session.get(args.url + "/healthz", timeout=10).status_code,
                    lambda code: code == 200,
                    timeout=45,
                )
                ack = device.stored(dict(report, replayed=True))
                assert ack["status"] == "stored"
                return {
                    "report_id": report["report_id"],
                    "result": "No ack while backend stopped; same report stored after restart",
                }

            check("backend_stop_restart_retry", restart_backend)
        mutate("POST", "/api/logout")
        assert session.get(args.url + "/api/devices", timeout=10).status_code == 401
    finally:
        if original_settings:
            try:
                if not get("/api/session")["authenticated"]:
                    mutate(
                        "POST",
                        "/api/login",
                        {
                            "username": secret["OperatorUsername"],
                            "password": secret["OperatorPassword"],
                        },
                    )
                mutate("PUT", prefix + "/settings", original_settings)
                mutate("POST", "/api/logout")
            except Exception:
                pass
        for node in devices:
            node.close()
        report = {
            "run_id": run_id,
            "source": "local-publisher",
            "verification": "author integration; not Wokwi or independent acceptance",
            "started_at": run_id,
            "finished_at": stamp(),
            "tests": results,
            "passed": sum(x["status"] == "passed" for x in results),
            "failed": sum(x["status"] == "failed" for x in results),
        }
        path = directory / "integration.json"
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Evidence: {path}", flush=True)


if __name__ == "__main__":
    main()
