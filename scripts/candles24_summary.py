"""Prints the 24h archive manifest as counts: final status per sighting, and every failure detail."""
import collections, csv, os, sys
p = sys.argv[1] if len(sys.argv) > 1 else "candles24/manifest.csv"
if not os.path.exists(p):
    print("no manifest yet"); sys.exit(0)
rows = list(csv.DictReader(open(p)))
last = {}
for r in rows:
    last[r["sighting_id"]] = r
c = collections.Counter(r["status"] for r in last.values())
print(f"sightings attempted: {len(last)}  ->  " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
d = collections.Counter(r["detail"] for r in last.values() if r["status"] in ("failed", "untestable", "empty"))
for k, v in d.most_common(10):
    print(f"   {v:4d} x {k}")
ok = [r for r in last.values() if r["status"] in ("ok", "partial")]
if ok:
    n = sorted(int(r["n_candles"]) for r in ok)
    print(f"candles per written window: median {n[len(n)//2]}, min {n[0]}, max {n[-1]}")
