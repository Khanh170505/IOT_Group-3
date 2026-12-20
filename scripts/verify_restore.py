"""Round-trip a quiescent dump, then exercise the API against the copy."""
import subprocess
import uuid
from datetime import datetime

from verify_resilience import COMPOSE, ROOT, compose, device, login, prefix, session, stamp

target = "restore_" + uuid.uuid4().hex
override = ROOT / ".runtime" / (target + ".yaml")
pg = [*COMPOSE, "exec", "-T", "postgres"]


def run(*args, data=None):
    return subprocess.run(args, input=data, cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def snapshot(database):
    result = {}
    for table in ['"__EFMigrationsHistory"', "devices", "measurements", "threshold_settings",
                  "alert_states", "alert_episodes", "status_requests"]:
        query = f"""select count(*), md5(string_agg(row_to_json(t)::text, chr(10)
                    order by row_to_json(t)::text)) from {table} t"""
        result[table] = run(*pg, "psql", "-U", "iaq", "-d", database, "-Atc", query).decode().strip()
    print(stamp(), database, result)
    return result


def read():
    call = session()
    call("POST", "/api/login", data=login)
    alerts = call("GET", prefix + "alerts")
    # SQL orders episodes by opening time only. Check that order before
    # normalizing ties, which can change when PostgreSQL rebuilds a table.
    history = alerts["history"]
    times = [datetime.fromisoformat(row["opened_at"]) for row in history]
    assert times == sorted(times, reverse=True)
    history.sort(key=lambda row: (row["opened_at"], row["id"]))
    alerts["active"].sort(key=lambda row: row["metric"])
    return call, [call("GET", prefix + "latest")["latest"],
                  call("GET", prefix + "history")["items"],
                  call("GET", prefix + "settings"), alerts]


def main():
    _, before = read()
    assert before[0] and before[1]
    override.write_text("""services:
  backend:
    environment:
      ConnectionStrings__Iaq: Host=postgres;Port=5432;Database=""" + target +
                        ";Username=iaq;Password=${POSTGRES_PASSWORD:?required}\n")
    created = False
    try:
        compose("stop", "backend")
        original = snapshot("iaq")
        dump = run(*pg, "pg_dump", "-Fc", "-U", "iaq", "iaq")
        run(*pg, "createdb", "-U", "iaq", target)
        created = True
        run(*pg, "pg_restore", "-e", "-U", "iaq", "-d", target, data=dump)
        assert snapshot(target) == original
        run(*COMPOSE, "-f", str(override), "up", "-d", "--no-deps", "--wait", "backend")
        call, after = read()
        assert before == after
        d = device("room-01")
        try:
            report = d.report()
            assert d.stored(report)["status"] == "stored"
            assert call("GET", prefix + "latest")["latest"]["report_id"] == report["report_id"]
            query = f"select count(*) from measurements where report_id='{report['report_id']}'"
            for db, count in [(target, b"1"), ("iaq", b"0")]:
                assert run(*pg, "psql", "-U", "iaq", "-d", db, "-Atc", query).strip() == count
            print(stamp(), "PASS restored reads and isolated MQTT/API write", report["report_id"])
        finally:
            d.close()
    finally:
        compose("up", "-d", "--no-deps", "--force-recreate", "--wait", "backend")
        assert read()[1] == before
        if created:
            run(*pg, "dropdb", "-U", "iaq", target)
        override.unlink()
        print(stamp(), "PASS original restored to service and temporary copy removed")


if __name__ == "__main__":
    main()
