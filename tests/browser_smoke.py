"""Real Chromium smoke test against local app; no synthetic API responses.

Browser TLS exception is restricted to this ephemeral test context because the
private CA is not installed system-wide. requests verifies that CA independently.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

import requests
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_stack import EVIDENCE, MQTT_PORT, SECRETS, URL
from verify_integration import Device

DEMO = sys.argv[1:] == ["--demo"]
if DEMO:
    SECRETS = ROOT / ".secrets/p6"
    EVIDENCE = ROOT / "evidence/iaq-p6"
    URL = "https://localhost:38443"
    MQTT_PORT = 38883
elif sys.argv[1:]:
    raise SystemExit("Usage: browser_smoke.py [--demo]")


def main():
    secret = json.loads(
        (SECRETS / "credentials.json").read_text(encoding="utf-8-sig")
    )
    ca = SECRETS / "ca.crt"
    session = requests.Session()
    session.trust_env = False
    health = session.get(URL + "/healthz", verify=str(ca), timeout=10)
    health.raise_for_status()
    credentials = {x["Username"]: x["Password"] for x in secret["Devices"]}
    device = Device("room-09", credentials["room-09"], ca, "localhost", MQTT_PORT)
    time.sleep(0.2)
    device.stored(device.report())
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = EVIDENCE / run
    directory.mkdir(parents=True, exist_ok=True)
    errors = []
    results = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(
                ignore_https_errors=True,
                locale="en-GB",
                viewport={"width": 1440, "height": 1000},
            )
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(URL, wait_until="networkidle")
            expect(page.locator("html")).to_have_attribute("lang", "en")
            expect(page).to_have_title("Airspace · IAQ simulation")
            expect(page.locator("#login-button")).to_be_enabled()
            page.locator("#username").fill(secret["OperatorUsername"])
            page.locator("#password").fill(secret["OperatorPassword"])
            page.locator("#login-button").click()
            expect(page.locator("#dashboard-view")).to_be_visible()
            page.locator("#device-select").select_option("room-09")
            expect(page.locator("#value-temperature")).to_have_text("25")
            expect(page.locator("#source-label")).to_have_text(
                "Simulation source: Local publisher · simulation"
            )
            results.append({"name": "login_real_api_current", "status": "passed"})

            report = device.report(temperature_c=26.7)
            ack = device.stored(report)
            assert ack["status"] == "stored" and not ack["duplicate"]
            expect(page.locator("#value-temperature")).to_have_text(
                "26.7", timeout=6000
            )
            displayed_at = datetime.now(timezone.utc)
            latest = page.evaluate(
                "async () => (await fetch('/api/devices/room-09/latest')).json()"
            )
            assert latest["latest"]["report_id"] == report["report_id"]
            received = datetime.fromisoformat(
                latest["latest"]["received_at"].replace("Z", "+00:00")
            )
            seconds = (displayed_at - received).total_seconds()
            assert 0 <= seconds <= 5, f"Ingress-to-display took {seconds}s"
            results.append(
                {
                    "name": "ingress_to_browser_display",
                    "status": "passed",
                    "seconds": seconds,
                    "report_id": report["report_id"],
                    "received_at": received.isoformat(),
                    "displayed_at": displayed_at.isoformat(),
                    "clock": "Docker server and browser test run on same host clock",
                }
            )

            if DEMO:
                device.close()
                device = Device("room-09", credentials["room-09"], ca, "localhost", MQTT_PORT)
                retry = device.stored(dict(report, replayed=True))
                assert retry["duplicate"] and retry["report_id"] == ack["report_id"]
                assert retry["stored_at"] == ack["stored_at"]
                history = page.evaluate(
                    "async () => (await fetch('/api/devices/room-09/history?pageSize=50')).json()"
                )
                assert sum(row["report_id"] == ack["report_id"] for row in history["items"]) == 1
                results.append({"name": "reconnect_duplicate", "status": "passed",
                                "report_id": ack["report_id"], "stored_at": ack["stored_at"]})
                for index, (temperature, count) in enumerate([(35, 0), (36, 1), (24, 1), (25, 0)]):
                    device.stored(device.report(temperature_c=temperature))
                    expect(page.locator("#value-temperature")).to_have_text(str(temperature), timeout=8000)
                    expect(page.locator("#alert-count")).to_have_text(str(count))
                    if index == 1:
                        page.screenshot(path=str(directory / "active-alert.png"), full_page=True)
                results.append({"name": "two_breaches_two_normal", "status": "passed",
                                "active_counts": [0, 1, 1, 0]})

            page.locator("#history-refresh").click()
            page.locator("details summary").click()
            expect(page.locator("#history-table tr").first).to_be_visible()
            expect(page.locator("#chart svg")).to_be_visible()
            results.append({"name": "history_chart_real_records", "status": "passed"})
            input_box = page.locator('#settings-form input[name="eco2_max"]')
            original = input_box.input_value()
            input_box.fill("1600")
            page.locator("#settings-save").click()
            expect(page.locator("#settings-message")).to_contain_text("Saved")
            expect(input_box).to_have_value("1600")
            saved = page.evaluate(
                "async () => (await fetch('/api/devices/room-09/settings')).json()"
            )
            assert saved["eco2_max"] == 1600
            input_box.fill(original)
            page.locator("#settings-save").click()
            expect(page.locator("#settings-message")).to_contain_text("Saved")
            results.append(
                {"name": "settings_csrf_saved_and_restored", "status": "passed"}
            )

            with page.expect_response(lambda r: r.url.endswith("/room-09/status")
                                      and r.request.method == "POST") as response:
                page.locator("#status-button").click()
            command_id = response.value.json()["command_id"]
            expect(page.locator("#status-detail")).to_be_visible(timeout=15000)
            expect(page.locator("#buffer-size")).to_have_text("0 / 60 reports")
            expect(page.locator("#discard-count")).to_contain_text("0")
            assert any(c["command_id"] == command_id for c in device.commands)
            results.append({"name": "status_mqtt_reply_visible", "status": "passed",
                            "command_id": command_id})
            page.screenshot(
                path=str(directory / "dashboard-desktop.png"), full_page=True
            )
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(
                path=str(directory / "dashboard-mobile.png"), full_page=True
            )
            overflow = page.evaluate(
                "document.documentElement.scrollWidth > window.innerWidth"
            )
            assert not overflow, "Dashboard overflows mobile viewport"
            results.append(
                {"name": "mobile_no_horizontal_overflow", "status": "passed"}
            )
            page.locator("#logout-button").click()
            expect(page.locator("#login-view")).to_be_visible()
            assert not errors, f"Browser errors: {errors}"
            results.append({"name": "logout_and_no_js_errors", "status": "passed"})
            context.close()
            browser.close()
    finally:
        device.close()
        (directory / "browser.json").write_text(
            json.dumps(
                {
                    "source": "local-publisher",
                    "ui_language": "en",
                    "ui_mode": "static",
                    "locale": "en-GB",
                    "tests": results,
                    "page_errors": errors,
                    "browser_tls": "ephemeral test context ignores private CA; requests independently verifies strict CA",
                    "scope": "author real-browser verification, not Wokwi or independent Role5 acceptance",
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        print(f"Browser checks: {len(results)}; evidence={directory}", flush=True)


if __name__ == "__main__":
    main()
