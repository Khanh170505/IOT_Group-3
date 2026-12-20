"""Read-only trial summaries. Review service interruptions before accepting a run."""
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

folder = Path(__file__).resolve().parents[1] / "evidence/iaq-test/trials"


def lines(name):
    with (folder / name).open(encoding="utf-8") as stream:
        for line in stream:
            if line.endswith("\n"):
                yield line.strip()


def summarize(name, device):
    events = [json.loads(line) for line in lines(name + ".jsonl")]
    stored = {rid for line in lines("rows.psv") for identity, rid, *_ in [line.split("|")]
              if identity == device}
    sent, acked, queued = set(), set(), {}
    days = {}
    last = None
    gaps = []
    longest = 0
    segment = None
    starts = 0
    for e in events:
        kind = e["event_type"]
        if kind == "run":
            starts += 1
            segment = None
        ts = e.get("at") or e.get("received_at") or e.get("measured_at") or e.get("started_at")
        when = datetime.fromisoformat(ts) if ts else last
        daily = days.setdefault(when.date().isoformat(), Counter())
        daily[kind] += 1
        rid = e.get("report_id")
        if kind == "queued":
            if last and (when - last).total_seconds() > 65:
                gaps.append([last.isoformat(), when.isoformat()])
                segment = None
            segment = segment or when
            longest = max(longest, (when - segment).total_seconds())
            queued[rid] = when
            last = when
        if kind == "published":
            daily["retries"] += int(rid in sent or e["replayed"])
            sent.add(rid)
        if kind == "stored_ack":
            acked.add(rid)
    for rid, when in queued.items():
        daily = days[when.date().isoformat()]
        daily["confirmed_in_db"] += int(rid in stored)
        daily["never_published"] += int(rid not in sent)
    times = list(queued.values())
    return dict(trial=name, starts=starts, first=str(times[0]), last=str(times[-1]),
                sample_span_seconds=(times[-1] - times[0]).total_seconds(),
                gaps_over_65s=gaps, longest_sample_span_seconds=longest,
                days=days, unique_sent=len(sent),
                acked=len(acked), pending=len(queued.keys() - acked),
                discards=max(e.get("discard_count", 0) for e in events),
                db_confirmed=len(sent & stored),
                delivery=len(sent & stored) / len(sent) if sent else None,
                finished=events[-1]["event_type"] == "complete")


if __name__ == "__main__":
    observations = list(lines("observer.log"))
    checks = [datetime.fromisoformat(s.replace("Z", "+00:00")) for s in observations
              if s.endswith("Z") and not s.startswith("start")]
    print(json.dumps(dict(observer_starts=sum(s.startswith("start") for s in observations),
                          unavailable=observations.count("unavailable"),
                          last_check=str(checks[-1]),
                          gaps_over_90s=[(str(a), str(b)) for a, b in zip(checks, checks[1:])
                                         if (b - a).total_seconds() > 90])))
    for name, identity in [("day", "room-01"), ("week", "room-02")]:
        print(json.dumps(summarize(name, identity), indent=2))
