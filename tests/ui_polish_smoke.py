"""Verify static illustrations and chart inspection against the real local dashboard."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from test_stack import EVIDENCE, MQTT_PORT, SECRETS, URL
from verify_integration import Device, stamp


def main():
    credentials = json.loads(
        (SECRETS / "credentials.json").read_text(encoding="utf-8-sig")
    )
    password = next(
        d["Password"] for d in credentials["Devices"] if d["Username"] == "room-03"
    )
    device = Device("room-03", password, SECRETS / "ca.crt", "localhost", MQTT_PORT)
    time.sleep(0.2)
    device.stored(device.report())
    run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = EVIDENCE / run
    output.mkdir(parents=True, exist_ok=True)
    checks = []
    errors = []
    failure = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(
                ignore_https_errors=True,
                locale="en-GB",
                reduced_motion="no-preference",
                viewport={"width": 1440, "height": 1000},
            )
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(URL, wait_until="networkidle")
            page.locator("#username").fill(credentials["OperatorUsername"])
            page.locator("#password").fill(credentials["OperatorPassword"])
            page.locator("#login-button").click()
            expect(page.locator("#dashboard-view")).to_be_visible()
            page.locator("#device-select").select_option("room-03")
            expect(page.locator("#motion-toggle")).to_have_count(0)
            expect(page.locator(".metric-illustration")).to_have_count(4)
            expect(page.locator("#card-temperature")).to_have_attribute(
                "data-fresh", "true"
            )
            assert (
                page.evaluate(
                    "document.getAnimations().filter(animation => animation.playState === 'running').length"
                )
                == 0
            )
            page.reload(wait_until="networkidle")
            expect(page.locator("#motion-toggle")).to_have_count(0)
            page.locator("#device-select").select_option("room-03")
            checks.append(
                {
                    "name": "static_illustrations_without_motion_control",
                    "status": "passed",
                }
            )

            now = datetime.now(timezone.utc)
            values = [
                24.2,
                24.5,
                24.1,
                24.8,
                25.3,
                25.0,
                25.7,
                25.2,
                25.8,
                26.1,
                25.6,
                26.2,
            ]
            for index, value in enumerate(values):
                device.stored(
                    device.report(
                        measured_at=stamp(now - timedelta(minutes=13 - index)),
                        temperature_c=value,
                        humidity_rh=48 + index % 4,
                        eco2_ppm=580 + index * 12,
                        replayed=True,
                    )
                )
            device.stored(device.report(temperature_c=26.7))
            page.locator("#history-range").select_option("1")
            page.locator("#history-refresh").click()
            graph = page.locator("#chart svg")
            expect(graph).to_have_attribute("tabindex", "0")
            graph.focus()
            graph.press("End")
            tooltip = page.locator("#chart-tooltip")
            expect(tooltip).to_be_visible()
            expect(tooltip).to_contain_text("26.7")
            graph.press("ArrowLeft")
            expect(tooltip).to_contain_text("Temperature: 25 °C")
            graph.press("Escape")
            expect(tooltip).to_be_hidden()
            box = graph.bounding_box()
            page.mouse.move(
                box["x"] + box["width"] - 4, box["y"] + box["height"] * 0.45
            )
            expect(tooltip).to_contain_text("26.7")
            checks.append(
                {
                    "name": "actual_history_pointer_keyboard_inspection",
                    "status": "passed",
                }
            )

            page.emulate_media(reduced_motion="reduce")
            assert (
                page.evaluate(
                    "document.getAnimations().filter(animation => animation.playState === 'running').length"
                )
                == 0
            )
            page.emulate_media(reduced_motion="no-preference")
            assert (
                page.evaluate(
                    "document.getAnimations().filter(animation => animation.playState === 'running').length"
                )
                == 0
            )
            checks.append(
                {"name": "static_with_either_os_motion_preference", "status": "passed"}
            )
            page.mouse.move(5, 120)
            graph.press("Escape")
            page.locator("#main").click(position={"x": 3, "y": 3})
            page.screenshot(path=str(output / "dashboard-desktop.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 844})
            expect(page.locator("#chart svg")).to_be_visible()
            assert not page.evaluate(
                "document.documentElement.scrollWidth > innerWidth"
            )
            page.screenshot(path=str(output / "dashboard-mobile.png"), full_page=True)
            page.set_viewport_size({"width": 320, "height": 800})
            assert not page.evaluate(
                "document.documentElement.scrollWidth > innerWidth"
            )
            assert not errors, errors
            checks.append(
                {"name": "responsive_static_dashboard_no_js_errors", "status": "passed"}
            )
            page.locator("#logout-button").click()
            expect(page.locator("#login-view")).to_be_visible()
            expect(page.locator("#value-temperature")).to_have_text("—")
            expect(page.locator("#chart svg")).to_have_count(0)
            page.route(
                "**/api/devices",
                lambda route: route.fulfill(
                    status=503, json={"error": "Device list temporarily unavailable"}
                ),
            )
            expect(page.locator("#login-button")).to_be_enabled()
            page.locator("#username").fill(credentials["OperatorUsername"])
            page.locator("#password").fill(credentials["OperatorPassword"])
            page.locator("#login-button").click()
            expect(page.locator("#dashboard-view")).to_be_visible()
            expect(page.locator("#global-message")).to_contain_text(
                "temporarily unavailable"
            )
            expect(page.locator("#value-temperature")).to_have_text("—")
            expect(page.locator("#chart svg")).to_have_count(0)
            expect(page.locator('#settings-form input[name="eco2_max"]')).to_have_value(
                ""
            )
            expect(page.locator("#card-temperature")).to_have_attribute(
                "data-fresh", "false"
            )
            checks.append(
                {
                    "name": "logout_and_failed_reload_clear_previous_room",
                    "status": "passed",
                    "fault": "device list503 simulated at browser network boundary after actual re-login",
                }
            )
            context.close()
            browser.close()
    except Exception as error:
        failure = str(error)
        raise
    finally:
        device.close()
        (output / "browser.json").write_text(
            json.dumps(
                {
                    "ui_language": "en",
                    "ui_mode": "static",
                    "locale": "en-GB",
                    "source": "local-publisher",
                    "tests": checks,
                    "page_errors": errors,
                    "failure": failure,
                    "scope": "real-browser static UI/chart author verification; fixture readings explicitly simulated",
                    "browser_tls": "private CA exception in ephemeral browser context only; application TLS unchanged",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"UI polish checks: {len(checks)}; evidence={output}", flush=True)


if __name__ == "__main__":
    main()
