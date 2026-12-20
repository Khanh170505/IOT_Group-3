"""Run alone on iaq-test. Leave room-06 settings as found."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_resilience import device, login, session
from verify_integration import stamp
from verify_persistence import sql


def main():
    api = session()
    api("POST", "/api/login", data=login)
    root = "/api/devices/room-06/"
    settings = root + "settings"
    original = api("GET", settings)
    limits = dict(temperature_min=18, temperature_max=30, humidity_min=30,
                  humidity_max=70, eco2_max=1000, aqi_max=3)
    client = device("room-06")

    def check(expected=None, **values):
        report = client.report(**values)
        client.stored(report)
        latest = api("GET", root + "latest")
        assert latest["latest"]["report_id"] == report["report_id"]
        actual = {a["metric"] for a in latest["active_alerts"]}
        assert actual == ({expected} if expected else set()), (values, actual)
        return report

    try:
        api("PUT", settings, data=limits)
        client.stored(client.report())
        check()
        check(temperature_c=18, humidity_rh=30)
        check(temperature_c=30, humidity_rh=70, eco2_ppm=1000, aqi=3)
        for metric, breach in [
            ("temperature", dict(temperature_c=17)), ("temperature", dict(temperature_c=31)),
            ("humidity", dict(humidity_rh=29)), ("humidity", dict(humidity_rh=71)),
            ("eco2", dict(eco2_ppm=1100)), ("aqi", dict(aqi=4)),
        ]:
            check(**breach)
            check(metric, **breach)
            check(metric)
            check()
            print(stamp(), "PASS", breach)
        check(eco2_ppm=1200)
        api("PUT", settings, data=dict(limits, eco2_max=1100))
        check(eco2_ppm=1200)
        check("eco2", eco2_ppm=1200)
        check("eco2")
        check()
        print(stamp(), "PASS pending streak reset")
        start = stamp()
        ids = [check(measured_at=start)["report_id"]]
        for _ in range(3):
            report = client.report(measured_at=start)
            client.stored(report)
            ids.append(report["report_id"])
        ordered = sql(
            "SELECT report_id FROM measurements WHERE device_id='room-06' "
            f"AND measured_at='{start}' ORDER BY measured_at, id"
        ).splitlines()
        assert sorted(ordered) == sorted(ids)
        end = stamp()
        for _ in range(2):
            found = []
            for page in (1, 2):
                result = api("GET", root + f"history?from={start}&to={end}&page={page}&pageSize=2")
                found.extend(row["report_id"] for row in result["items"])
            assert found == ordered, (found, ordered)
        print(stamp(), "PASS equal-time pagination", ordered)
    finally:
        client.close()
        api("PUT", settings, data=original)
        assert api("GET", settings) == original
        api("POST", "/api/logout")


if __name__ == "__main__":
    main()
