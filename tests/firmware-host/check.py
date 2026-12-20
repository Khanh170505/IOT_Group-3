"""Run the firmware host fixture on one dedicated deployment."""

import argparse
import base64
import hashlib
import json
import queue
import re
import subprocess
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import paho.mqtt.client as mqtt
import requests
from playwright.sync_api import sync_playwright

profiles = {
    "iaq-p6": (38443, 38883, ".secrets/p6", None),
    "iaq-p4b": (28443, 28883, ".secrets", "msedge"),
    "iaq-test": (18443, 18883, ".secrets/test", None),
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--project", choices=profiles, default="iaq-p6")
project = parser.parse_args().project
https_port, mqtt_port, directory, channel = profiles[project]
origin = f"https://localhost:{https_port}"
prefix = "/api/devices/room-01"
secret = json.loads(Path(f"{directory}/credentials.json").read_text())
ca = f"{directory}/ca.crt"
http = requests.Session()
http.verify = ca
http.trust_env = False
incoming = queue.Queue()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set("room-01", secret["Devices"][0]["Password"])
client.tls_set(ca)
client.on_message = lambda c, u, msg: incoming.put((msg.topic, json.loads(msg.payload)))
ready = threading.Event()
client.on_subscribe = lambda *args: ready.set()


def connect():
    ready.clear()
    client.connect("localhost", mqtt_port)
    client.loop_start()
    client.subscribe([("iaq/v1/room-01/" + t, 1) for t in ("ack", "command")])
    assert ready.wait(5)


def get(path):
    response = http.get(origin + path, timeout=10)
    response.raise_for_status()
    return response.json()


def post(path, data=None):
    headers = {"X-CSRF-TOKEN": get("/api/session")["csrf_token"]}
    response = http.post(origin + path, json=data, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()


def sql(where):
    query = (
        "select row_to_json(m) from (select device_id, report_id, measured_at, "
        "temperature_c, humidity_rh, eco2_ppm, aqi, valid, source, replayed, stored_at "
        "from measurements where device_id='room-01' " + where + ") m"
    )
    rows = subprocess.check_output(
        ["docker", "exec", f"{project}-postgres-1", "psql", "-U", "iaq", "-Atc", query],
        text=True,
    )
    return [json.loads(row) for row in rows.splitlines()]


def boot():
    return subprocess.Popen(
        [str(Path(".tools/host.exe").resolve())],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )


def step(line, expected=(0, 0)):
    host.stdin.write(line + "\n")
    host.stdin.flush()
    packets, samples = [], []
    while True:
        row = host.stdout.readline().strip()
        assert row, "host terminated"
        if row.startswith("DONE "):
            assert tuple(map(int, row.split()[1:])) == expected, (line, row)
            return packets, samples
        if " sampled id=" in row:
            samples.append(row.split(" sampled id=")[1].split(" ts="))
        if row.startswith("TX "):
            _, topic, body = row.split(" ", 2)
            if line == "malformed":
                assert body == '{"bad":'
            else:
                data = json.loads(body)
                assert data["source"] == "wokwi"
                data["source"] = "local-publisher"
                packets.append(data)
                body = json.dumps(data)
            client.publish(topic, body, qos=1, retain=False).wait_for_publish(5)


def receive(kind, expected=(0, 0)):
    topic, data = incoming.get(timeout=8)
    assert topic == "iaq/v1/room-01/" + kind
    replies, _ = step("@" + topic + " " + json.dumps(data), expected)
    return data, replies


def send(cmd, pending=0):
    packets, _ = step(cmd, (1, 0))
    (report,) = packets
    ack, _ = receive("ack", (pending, 0))
    assert ack["status"] == "stored" and ack["report_id"] == report["report_id"]
    return report, ack


def status(expected=(0, 0)):
    start = time.monotonic()
    uid = post(prefix + "/status")["command_id"]
    command, replies = receive("command", expected)
    assert uid == command["command_id"] == replies[0]["command_id"]
    while time.monotonic() - start < 15:
        result = get(prefix + "/status/" + uid)
        if result["state"] == "replied":
            reply = result["reply"]
            assert (reply["buffer_size"], reply["discard_count"]) == expected
            print("status", uid, expected, round(time.monotonic() - start, 3))
            return
        time.sleep(0.1)
    raise AssertionError("status timeout")


def dashboard(report):
    with sync_playwright() as pw:
        public_key = subprocess.check_output(
            ["openssl", "x509", "-in", f"{directory}/server.crt", "-pubkey", "-noout"]
        )
        der = subprocess.check_output(
            ["openssl", "pkey", "-pubin", "-outform", "DER"], input=public_key
        )
        pin = base64.b64encode(hashlib.sha256(der).digest()).decode()
        browser = pw.chromium.launch(
            channel=channel,
            args=["--ignore-certificate-errors-spki-list=" + pin]
        )
        page = browser.new_page()
        page.goto(origin)
        page.fill("#username", secret["OperatorUsername"])
        page.fill("#password", secret["OperatorPassword"])
        with page.expect_response(lambda r: prefix + "/history" in r.url) as response:
            page.click("#login-button")
        assert response.value.json()["items"][-1]["report_id"] == report["report_id"]
        page.click("details:has(#history-table) summary")
        row = page.locator("#history-table tr").first.inner_text(timeout=5000)
        print("dashboard", row)
        local = datetime.fromisoformat(report["measured_at"]).astimezone(
            timezone(timedelta(hours=7))
        )
        assert local.strftime("%d/%m/%Y, %H:%M:%S") in row
        assert "25" in row and "Local publisher" in row and "Valid" in row
        browser.close()


def check():
    global host
    post(
        "/api/login",
        {
            "username": secret["OperatorUsername"],
            "password": secret["OperatorPassword"],
        },
    )
    connect()
    first, ack = send("+0")
    print(first, ack)
    assert not ack["duplicate"]
    status()
    time.sleep(
        1.1
    )  # Firmware emits whole seconds. Give the trace a distinct timestamp.
    step("lose_ack")
    report, ack = send("normal", pending=1)
    for bad in (
        dict(ack, device_id="room-02"),
        dict(ack, status="pending"),
        ack | {"report_id": "unknown"},
    ):
        step("@iaq/v1/room-01/ack " + json.dumps(bad), (1, 0))
    retry, duplicate = send("+5000")
    assert retry == dict(report, replayed=True)
    print("ack pair", ack, duplicate)
    assert duplicate == dict(ack, duplicate=True) and not ack["duplicate"]
    rid = report["report_id"]
    assert re.fullmatch("room-01-[A-F0-9]{8}-000002", rid)
    (db,) = sql("and report_id='" + rid + "'")
    (api,) = [r for r in get(prefix + "/history")["items"] if r["report_id"] == rid]
    for record in (db, api):
        for k, v in dict(report, stored_at=ack["stored_at"]).items():
            if k.endswith("_at"):
                assert datetime.fromisoformat(record[k]) == datetime.fromisoformat(v)
            else:
                assert record[k] == v
    print("trace", report, ack, duplicate, db, api)
    dashboard(report)
    for _ in range(2):
        time.sleep(1.1)
        high, _ = send("high")
    assert len(get(prefix + "/latest")["active_alerts"]) == 4
    time.sleep(1.1)
    invalid, _ = send("invalid")
    latest = get(prefix + "/latest")
    assert not invalid["valid"] and latest["latest"]["report_id"] == high["report_id"]
    assert len(latest["active_alerts"]) == 4
    count = len(sql(""))
    step("malformed")
    time.sleep(1)
    assert incoming.empty() and len(sql("")) == count
    for _ in range(2):
        time.sleep(1.1)
        send("normal")
    assert not get(prefix + "/latest")["active_alerts"]
    print("high x2, invalid, malformed, normal x2 passed")
    step("disconnect")
    client.disconnect()
    client.loop_stop()
    step("+54999")
    _, offline = step("+1", (1, 0))
    assert len(offline) == 1
    start = time.monotonic()
    connect()
    packets, _ = step("reconnect", (1, 0))
    (replay,) = packets
    assert replay["replayed"] and offline[0] == [
        replay["report_id"],
        replay["measured_at"],
    ]
    replay_ack, _ = receive("ack")
    assert replay_ack["report_id"] == replay["report_id"]
    assert not get(prefix + "/latest")["active_alerts"]
    print("replay", offline, round(time.monotonic() - start, 3))
    step("disconnect")
    _, batch = step("overflow", (60, 2))
    assert len(batch) == 62
    step("reconnect", (60, 2))
    status((60, 2))
    packets, _ = step("+5000", (60, 2))
    assert packets[0]["report_id"] == batch[2][0] and packets[0]["replayed"]
    print("overflow dropped", batch[:2], "first survivor", batch[2])
    receive("ack", (59, 2))
    host.stdin.write("reboot\n")
    host.stdin.flush()
    assert host.wait(5) == 0
    host = boot()
    new, _ = send("+0")
    assert new["report_id"] != first["report_id"]
    status()
    assert sql("and report_id='" + rid + "'") == [db]
    print("overflow and process restart passed", new["report_id"])


if not __debug__:
    raise RuntimeError("Assertions must be enabled")
for service, port in (("backend", https_port), ("mosquitto", mqtt_port)):
    published = subprocess.check_output(
        ["docker", "port", f"{project}-{service}-1"], text=True
    )
    assert published.strip().endswith(f"127.0.0.1:{port}")
subprocess.run(
    [str(Path(".tools/host.exe").resolve()), "--callback-test"],
    check=True,
    stdout=subprocess.DEVNULL,
)
print("inline ack passed")
host = boot()
try:
    check()
finally:
    host.terminate()
    client.disconnect()
    client.loop_stop()
