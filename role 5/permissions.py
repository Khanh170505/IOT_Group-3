"""D6 access checks for the isolated iaq-test deployment."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_resilience import login, session
from verify_integration import stamp


def main():
    api = session()
    root = "/api/devices/room-05/"
    for method, path in [
        ("GET", "/api/devices"),
        ("GET", root + "latest"),
        ("GET", root + "history"),
        ("GET", root + "alerts"),
        ("GET", root + "settings"),
        ("PUT", root + "settings"),
        ("POST", root + "status"),
        ("GET", root + "status/00000000-0000-0000-0000-000000000001"),
        ("POST", "/api/logout"),
    ]:
        api(method, path, 401)
        print(stamp(), "PASS anonymous 401", method, path)
    api("POST", "/api/login", 400, dict(username="", password=""))
    api("POST", "/api/login", data=login)
    try:
        api("POST", root + "status", 403, csrf=False)
        api("GET", root + "status/00000000-0000-0000-0000-000000000001", 404)
        print(stamp(), "PASS empty login 400, missing status CSRF 403, unknown UUID 404")
    finally:
        api("POST", "/api/logout")


if __name__ == "__main__":
    main()
