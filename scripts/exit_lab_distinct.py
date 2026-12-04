import collections, exit_lab as X, nexus_eval3 as e3
S, first = e3.load("data_v15")
seen, rows = set(), []
for s in sorted(first, key=lambda s: s["seen_at"]):
    if s["_group"] == "mature" and s["mint"] not in seen and s["_status"] in ("labelled",):
        seen.add(s["mint"]); rows.append(s)
C, T0 = X.load_candles("data_v15", {s["sighting_id"] for s in rows})
print("distinct mature mints, first labelled sighting:", len(rows))
for cm in (1.0, 2.0):
    for pol in X.POLICIES[:9]:
        out = [(s["scan_id"], o["net"]) for s in rows for o in [X.outcome(s, pol, C, T0, cm)] if o["status"] == "labelled"]
        a = X.arm_stats(out)
        print(f"cost x{cm:g} | {pol[0]:26s} | n {a['n']:3d} | mean {a['mean']:7.2f} {a['ci95']} | hit {a['hit_pct']} | big-loss {a['big_loss_pct']}")
