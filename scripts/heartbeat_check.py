"""Heartbeat / missed-window check (Phase 5). Read only on the scan log; writes data_v15/heartbeat.json.
Exit 0 = fresh or deliberately paused (data_v15/PAUSED exists); exit 2 = last scan older than --max-gap-min.
Meant to run on its OWN schedule (see docs/proposed/nexus-heartbeat.yml), so a dead scanner cannot hide its own silence."""
import argparse, csv, json, os, sys
from datetime import datetime, timezone

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--max-gap-min", type=float, default=90)
    ap.add_argument("--now", default=None, help="ISO time, for tests")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    with open(os.path.join(a.data, "scans.csv"), newline="") as f:
        starts = [r["started_at"] for r in csv.DictReader(f) if r.get("started_at")]
    last = max(datetime.fromisoformat(s) for s in starts) if starts else None
    gap = (now - last).total_seconds() / 60 if last else float("inf")
    paused = os.path.exists(os.path.join(a.data, "PAUSED"))
    state = "paused" if paused else ("ok" if gap <= a.max_gap_min else "missed")
    out = {"checked_at": now.isoformat(), "last_scan": last.isoformat() if last else None,
           "gap_min": round(gap, 1), "max_gap_min": a.max_gap_min, "state": state}
    with open(os.path.join(a.data, "heartbeat.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(out, sort_keys=True))
    return 2 if state == "missed" else 0

if __name__ == "__main__":
    sys.exit(main())
