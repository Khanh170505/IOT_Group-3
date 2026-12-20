"""Isolated live checks. Run only before starting the duration trial."""
import json
import ssl
import subprocess
import threading
import time
import socket
from pathlib import Path
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor

import paho.mqtt.client as mqtt
import requests

from test_stack import COMPOSE, EVIDENCE, MQTT_PORT, ROOT, SECRETS, URL
from verify_integration import Device, eventually, stamp
from verify_persistence import compose, sql

if not __debug__ or COMPOSE[3] != "iaq-test":
    raise SystemExit("Run with assertions enabled on the isolated test stack.")

# Refuse to restart or disconnect containers owned by another checkout.
for service in ("backend", "mosquitto", "postgres"):
    container = compose("ps", "-q", service).strip()
    if not container:
        raise SystemExit(f"Start the isolated test stack first. Missing {service}.")
    owner = subprocess.check_output(
        ["docker", "inspect", "--format",
         '{{index .Config.Labels "com.docker.compose.project.working_dir"}}', container],
        text=True,
    ).strip()
    if not owner or Path(owner).resolve() != ROOT:
        raise SystemExit(f"Another checkout owns the test {service} container.")

ca = str(SECRETS / "ca.crt")
secret = json.loads((SECRETS / "credentials.json").read_text(encoding="utf-8-sig"))
passwords = {d["Username"]: d["Password"] for d in secret["Devices"]}
login = dict(username=secret["OperatorUsername"], password=secret["OperatorPassword"])
prefix = "/api/devices/room-01/"


def device(identity):
    return Device(identity, passwords[identity], ca, "localhost", MQTT_PORT)


def session():
    s = requests.Session()
    s.verify = ca
    s.trust_env = False

    def call(method, path, expected=200, data=None, csrf=True):
        headers = {}
        if method != "GET" and csrf:
            headers["X-CSRF-TOKEN"] = call("GET", "/api/session")["csrf_token"]
        r = s.request(method, URL + path, json=data, headers=headers, timeout=10)
        assert r.status_code == expected, (method, path, expected, r.status_code)
        if expected == 200:
            return r.json()
    return call


def auth():
    call = session()
    call("GET", "/api/devices", 401)
    call("POST", prefix + "status", 401)
    call("POST", "/api/login", 403, login, False)
    bad = dict(login, password="invalid-test-value")
    call("POST", "/api/login", 401, bad)
    assert call("POST", "/api/login", data=login)["authenticated"]
    path = prefix + "settings"
    original = call("GET", path)
    changed = dict(original, eco2_max=1111 if original["eco2_max"] != 1111 else 1112)
    call("PUT", path, 403, changed, False)
    assert call("GET", path) == original
    call("POST", "/api/logout", 403, csrf=False)
    assert not call("POST", "/api/logout")["authenticated"]
    call("GET", path, 401)
    print(stamp(), "PASS anonymous, bad login, CSRF, unchanged settings, logout")
    # Start a fresh fixed window so previous logins cannot mask the boundary.
    compose("restart", "backend")
    wait_ready()
    call = session()
    for expected in [401] * 5 + [429]:
        call("POST", "/api/login", expected, bad)
        print(stamp(), "localhost login", expected)
    for anonymous in (True, False):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, reconnect_on_failure=False)
        if not anonymous:
            client.username_pw_set("room-01", "invalid-test-value")
        client.tls_set_context(ssl.create_default_context(cafile=ca))
        replies = []
        client.on_connect = lambda c, u, f, reason, p: replies.append(reason.value)
        client.connect("127.0.0.1", MQTT_PORT, bind_address="127.0.0.1")
        client.loop_start()
        try:
            assert eventually(lambda: replies) in ([134], [135])
        finally:
            client.disconnect()
            client.loop_stop()
        print(stamp(), "MQTT anonymous" if anonymous else "MQTT invalid password", replies)


def wait_ready():
    eventually(lambda: requests.get(URL + "/healthz", verify=ca, timeout=3).ok, timeout=90)


def burst():
    clients = []
    barrier = threading.Barrier(10, timeout=10)

    def send(d):
        report = d.report()
        barrier.wait()
        start = time.monotonic()
        ack = d.stored(report)
        assert ack["status"] == "stored" and not ack["duplicate"]
        assert ack["device_id"] == d.identity
        return start, d.identity, report["report_id"], ack["stored_at"]

    try:
        for identity in passwords:
            clients.append(device(identity))
        with ThreadPoolExecutor(10) as pool:
            rows = list(pool.map(send, clients))
        for start, identity, rid, stored in rows:
            assert sql(f"select count(*) from measurements where device_id='{identity}' and report_id='{rid}'") == "1"
            print(stamp(), identity, rid, start, stored)
        starts = [r[0] for r in rows]
        print("PASS concurrent sends, start spread seconds", max(starts) - min(starts))
    finally:
        for d in clients:
            d.close()


def precision():
    d = device("room-01")
    try:
        for _ in range(10):
            r = d.report()
            a = d.stored(r)
            b = d.stored(dict(r, replayed=True))
            print(r["report_id"], a["stored_at"], b["stored_at"])
            assert not a["duplicate"] and b["duplicate"]
            assert a["stored_at"] == b["stored_at"]
    finally:
        d.close()


def malformed():
    d = device("room-01")
    try:
        original = d.report()
        rid = original["report_id"]
        for value in [json.dumps(original)[:-1], dict(original, extra=True),
                      dict(original, aqi="2"), dict(original, measured_at="2026-01-01T00:00:00"),
                      {k: v for k, v in original.items() if k != "valid"}]:
            d.send(value)
        # A later valid report on this connection proves ingestion resumed.
        good = d.report()
        assert d.stored(good)["status"] == "stored"
        assert sql(f"select count(*) from measurements where report_id='{rid}'") == "0"
        assert not any(a["report_id"] == rid for a in d.acks)
        print(stamp(), "PASS five malformed inputs", rid, "recovery", good["report_id"])
    finally:
        d.close()
    for port in (MQTT_PORT, urlsplit(URL).port):
        with socket.create_connection(("localhost", port), timeout=5) as conn:
            try:
                ssl.create_default_context(cafile=ca).wrap_socket(conn, server_hostname="wrong.invalid")
            except ssl.SSLCertVerificationError as exc:
                assert exc.verify_code == 62
                print(stamp(), port, "PASS wrong TLS hostname rejected")
            else:
                raise AssertionError("wrong TLS hostname accepted")


def network():
    # Break only this project's broker link. The publisher retains one report.
    broker = compose("ps", "-q", "mosquitto").strip()
    d = device("room-01")
    try:
        subprocess.run(["docker", "network", "disconnect", f"{COMPOSE[3]}_iaq", broker], check=True)
        try:
            r = d.report()
            d.client.publish("iaq/v1/room-01/telemetry", json.dumps(r), qos=1)
            time.sleep(4)
            assert not d.acks
            print(stamp(), "no stored ack during partition", r["report_id"])
            assert sql(f"select count(*) from measurements where report_id='{r['report_id']}'") == "0"
            d.close()
        finally:
            subprocess.run(["docker", "network", "connect", "--alias", "mosquitto", f"{COMPOSE[3]}_iaq", broker], check=True)
        start = time.monotonic()
        d = device("room-01")
        r["replayed"] = True
        while time.monotonic() - start < 28 and not d.acks:
            d.send(r)
            time.sleep(1)
        assert any(a["report_id"] == r["report_id"] and a["status"] == "stored" for a in d.acks)
        assert time.monotonic() - start <= 30
        print(stamp(), "PASS broker link recovery", r["report_id"], time.monotonic() - start)
    finally:
        d.close()


if __name__ == "__main__":
    import sys
    for name in sys.argv[1:]:
        print(stamp(), name, flush=True)
        {"auth": auth, "burst": burst, "precision": precision, "network": network,
         "malformed": malformed}[name]()
