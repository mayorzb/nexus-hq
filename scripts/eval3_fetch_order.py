"""Riskiest-assumption check: does the candle merge order (later fetch wins vs first fetch wins) change exit results?"""
import collections, glob, gzip, json, os, sys
from datetime import datetime
sys.path.insert(0, ".")
import exit_lab as X, nexus_eval3 as e3

def load_first_wins(data, sids):
    out, meta = collections.defaultdict(dict), {}
    for f in sorted(glob.glob(os.path.join(data, "candles", "*.jsonl.gz"))):
        for line in gzip.open(f, "rt"):
            d = json.loads(line)
            if d["sighting_id"] in sids:
                meta[d["sighting_id"]] = datetime.fromisoformat(d["t0"]).timestamp()
                for c in d["candles"]:
                    out[d["sighting_id"]].setdefault(int(c[0]), tuple(float(x) for x in c))
    return {k: sorted(v.values()) for k, v in out.items()}, meta

S, first = e3.load("data_v15")
seen, rows = set(), []
for s in sorted(first, key=lambda s: s["seen_at"]):
    if s["_group"] == "mature" and s["mint"] not in seen and s["_status"] == "labelled":
        seen.add(s["mint"]); rows.append(s)
sids = {s["sighting_id"] for s in rows}
for name, loader in (("later fetch wins (exit_lab)", X.load_candles), ("first fetch wins", load_first_wins)):
    C, T0 = loader("data_v15", sids)
    for pol in (X.POLICIES[0], X.POLICIES[3], X.POLICIES[1]):
        a = X.arm_stats([(s["scan_id"], o["net"]) for s in rows for o in [X.outcome(s, pol, C, T0, 1.0)] if o["status"] == "labelled"])
        print(f"{name:28s} | {pol[0]:22s} | n {a['n']} | mean {a['mean']:6.2f} {a['ci95']}")
orig = X.load_candles
X.load_candles = load_first_wins
r = X.run("data_v15", policies=X.POLICIES[:1])
X.load_candles = orig
print("first-fetch-wins replay vs recorded 60m labels:", r["replay_agrees_with_recorded_60m"])
