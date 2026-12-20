"""Exercise a running ESP32-C3 on the isolated iaq-p4b stack via RFC2217."""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import serial
from playwright.sync_api import sync_playwright

origin = "https://localhost:28443"
prefix = "/api/devices/room-01"
secret: dict
ser: serial.Serial
ca = ".secrets/ca.crt"
http = requests.Session()
http.verify = ca


def get(path):
    response = http.get(origin + path, timeout=10)
    response.raise_for_status()
    return response.json()


def post(path, data=None):
    headers = {"X-CSRF-TOKEN": get("/api/session")["csrf_token"]}
    response = http.post(origin + path, json=data, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()


def sql():
    query = (
        "select row_to_json(m) from (select device_id, report_id, measured_at, "
        "temperature_c, humidity_rh, eco2_ppm, aqi, valid, source, replayed, stored_at "
        "from measurements where device_id='room-01' and source='wokwi' order by report_id) m"
    )
    rows = subprocess.check_output(
        ["docker", "exec", "iaq-p4b-postgres-1", "psql", "-U", "iaq", "-Atc", query],
        text=True,
    )
    return [json.loads(row) for row in rows.splitlines()]


def dashboard(report):
    with sync_playwright() as pw:
        public_key = subprocess.check_output(
            ["openssl", "x509", "-in", ".secrets/server.crt", "-pubkey", "-noout"]
        )
        der = subprocess.check_output(
            ["openssl", "pkey", "-pubin", "-outform", "DER"], input=public_key
        )
        pin = base64.b64encode(hashlib.sha256(der).digest()).decode()
        browser = pw.chromium.launch(
            channel=os.getenv("WOKWI_BROWSER", "msedge"), args=["--ignore-certificate-errors-spki-list=" + pin]
        )
        page = browser.new_page()
        page.goto(origin)
        page.fill("#username", secret["OperatorUsername"])
        page.fill("#password", secret["OperatorPassword"])
        with page.expect_response(lambda r: prefix + "/history" in r.url) as response:
            page.click("#login-button")
        assert any(
            item["report_id"] == report["report_id"]
            for item in response.value.json()["items"]
        )
        page.click("details:has(#history-table) summary")
        local = datetime.fromisoformat(report["measured_at"]).astimezone(
            timezone(timedelta(hours=7))
        )
        stamp = local.strftime("%d/%m/%Y, %H:%M:%S")
        row = (
            page.locator("#history-table tr")
            .filter(has_text=stamp)
            .first.inner_text(timeout=5000)
        )
        print("dashboard", row)
        assert "25" in row and "Wokwi" in row and "Valid" in row
        browser.close()


def cmd(line):
    print(">", line)
    ser.write((line + "\n").encode())


def wait(pattern, timeout=18):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        line = ser.readline().decode(errors="replace").strip()
        if not line:
            continue
        print(line)
        m = re.search(pattern, line)
        if m:
            return m
    raise TimeoutError(pattern)


def status(size=0, drops=0):
    start = time.monotonic()
    uid = post(prefix + "/status")["command_id"]
    wait("status_reply cmd=" + uid)
    while time.monotonic() - start < 15:
        r = get(prefix + "/status/" + uid)
        if r["state"] == "replied":
            print("status", uid, r["reply"], round(time.monotonic() - start, 3))
            assert r["reply"]["source"] == "wokwi" and r["reply"]["command_id"] == uid
            assert (
                r["reply"]["buffer_size"] == size
                and r["reply"]["discard_count"] == drops
            )
            return
        time.sleep(0.2)
    raise TimeoutError(uid)


def sample(name):
    time.sleep(1.2)
    cmd(name)
    rid = wait("scen=" + name + r" .*sampled id=(room-01-[A-F0-9]+-\d+)")[1]
    wait("stored_ack id=" + rid)
    return rid


def row(rid):
    (r,) = [r for r in sql() if r["report_id"] == rid]
    print("SQL", r)
    return r


def trace():
    status()
    cmd("lose_ack")
    time.sleep(0.2)
    cmd("normal")
    rid = wait(r"test_ack_loss id=(room-01-[A-F0-9]+-\d+)")[1]
    wait("stored_ack id=" + rid + " dup=true")
    r = row(rid)
    (a,) = [
        x
        for x in get(prefix + "/history?pageSize=500")["items"]
        if x["report_id"] == rid
    ]
    print("API", a)
    for k, v in r.items():
        if k.endswith("_at"):
            assert datetime.fromisoformat(a[k]) == datetime.fromisoformat(v)
        else:
            assert a[k] == v
    assert r["source"] == "wokwi" and not r["replayed"] and r["valid"]
    assert (r["temperature_c"], r["humidity_rh"], r["eco2_ppm"], r["aqi"]) == (
        25,
        50,
        600,
        2,
    )
    dashboard(a)


def fault():
    def alerts(n):
        latest = get(prefix + "/latest")
        print(
            "active",
            len(latest["active_alerts"]),
            "latest",
            latest["latest"]["report_id"],
        )
        assert len(latest["active_alerts"]) == n
        return latest["latest"]["report_id"]

    sample("normal")
    sample("normal")
    sample("high")
    alerts(0)
    high = sample("high")
    assert alerts(4) == high
    r = row(sample("invalid"))
    assert not r["valid"] and alerts(4) == high
    n = len(sql())
    cmd("malformed")
    wait("test_malformed")
    time.sleep(1.2)
    assert len(sql()) == n
    print("malformed: unchanged Wokwi row count", n)
    assert alerts(4) == high
    sample("normal")
    alerts(4)
    sample("normal")
    alerts(0)
    cmd("disconnect")
    wait("forced_disconnect")
    time.sleep(1.1)
    cmd("high")
    m = wait(r"sampled id=(room-01-[A-F0-9]+-\d+) ts=(\S+)")
    time.sleep(2)
    start = time.monotonic()
    cmd("reconnect")
    wait("sub_ack=1 sub_cmd=1")
    wait("stored_ack id=" + m[1], 30)
    delay = time.monotonic() - start
    print("resume seconds", round(delay, 3))
    r = row(m[1])
    assert (
        delay < 30
        and r["replayed"]
        and datetime.fromisoformat(r["measured_at"]) == datetime.fromisoformat(m[2])
    )
    alerts(0)
    sample("normal")
    status()


def drain():
    status()
    cmd("disconnect")
    wait("forced_disconnect")
    cmd("overflow")
    batch = wait(r"q=1 disc=0 sampled id=(room-01-[A-F0-9]+-)(\d+)")
    first = batch[1]
    wait("q=60 disc=2 test_overflow_done")
    start = time.monotonic()
    cmd("reconnect")
    wait("sub_ack=1 sub_cmd=1")
    m = wait(r"q=59 disc=2 stored_ack id=(\S+)", 30)
    resume = time.monotonic() - start
    print("First recovery ack", resume, m[1])
    assert resume < 30
    status(59, 2)
    wait("q=0 disc=2 stored_ack", 360)
    print("drained in", time.monotonic() - start)
    status(0, 2)
    rows = [r for r in sql() if r["report_id"].startswith(first) and r["replayed"]]
    ids = [int(r["report_id"][-6:]) for r in rows if r["report_id"] >= m[1]]
    print("stored replay sequences", ids)
    begin = int(batch[2])
    assert ids == list(range(begin + 2, begin + 62))
    assert not {first + f"{n:06d}" for n in (begin, begin + 1)}.intersection(
        r["report_id"] for r in sql()
    )
    assert not get(prefix + "/latest")["active_alerts"]
    cmd("disconnect")
    wait("forced_disconnect")
    cmd("normal")
    wait("q=1 disc=2 sampled")
    cmd("reboot")
    boot = wait(r"Boot ID: ([A-F0-9]+)")[1]
    assert boot not in first
    wait("q=0 disc=0 reconnect sub_ack=1 sub_cmd=1", 45)
    wait("q=0 disc=0 stored_ack")
    status()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["trace", "fault", "drain"])
    args = parser.parse_args()
    for service, port in (("backend", 28443), ("mosquitto", 28883)):
        ports = subprocess.check_output(
            ["docker", "port", f"iaq-p4b-{service}-1"], text=True
        )
        assert ports.strip().endswith(f"127.0.0.1:{port}")
    secret = json.loads(Path(".secrets/credentials.json").read_text())
    post(
        "/api/login",
        {
            "username": secret["OperatorUsername"],
            "password": secret["OperatorPassword"],
        },
    )
    with serial.serial_for_url(
        "rfc2217://127.0.0.1:29417", baudrate=115200, timeout=0.4
    ) as ser:
        {"trace": trace, "fault": fault, "drain": drain}[args.stage]()
