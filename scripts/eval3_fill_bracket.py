"""Kill-list test: bracket the fill conventions. Pessimistic (protocol): entry at candle HIGH, stops at candle LOW.
Optimistic bound: entry at the entry candle's OPEN, stop/trail fills at the stop line (no gap-through).
Mature arm, one row per mint (first labelled sighting). Exploratory: not an eval-3 result."""
import sys
sys.path.insert(0, ".")
import exit_lab as X, nexus_eval3 as e3, nexus_v15 as nx

def replay_opt(candles, t0, h, tp, stop, trail, atr_k, cost, cost_mult=1.0):
    start = t0 + nx.ENTRY_DELAY_MIN * 60; end = start + h * 60
    cs = [c for c in candles if start <= c[0] < end + 60]
    if not cs or cs[0][0] - start > 300 or cs[0][1] <= 0:
        return {"status": "unknown"}
    if nx.price_problem([c for c in cs if c[0] < end])[0]:
        return {"status": "unreliable"}
    entry = cs[0][1]
    tp_px = entry * (1 + tp / 100) if tp is not None else None
    st_px = entry * (1 + stop / 100) if stop is not None else None
    peak, px = entry, None
    for c in cs[1:]:
        if c[0] >= end: break
        if c[3] <= entry * (1 - nx.RUG_DROP): return {"status": "labelled", "net": -100.0}
        if st_px is not None and c[3] <= st_px: px = min(st_px, c[1]); break
        if trail is not None and c[3] <= peak * (1 - trail): px = min(peak * (1 - trail), c[1]); break
        if tp_px is not None and c[2] >= tp_px: px = tp_px; break
        peak = max(peak, c[2])
    if px is None:
        inside = [c for c in cs if c[0] < end]
        if len(inside) < 2 or end - inside[-1][0] > (min(15, max(2, h // 3)) + 1) * 60: return {"status": "unknown"}
        px = inside[-1][4]
    return {"status": "labelled", "net": max(-100.0, 100 * (px - entry) / entry - cost_mult * cost)}

S, first = e3.load("data_v15")
seen, rows = set(), []
for s in sorted(first, key=lambda s: s["seen_at"]):
    if s["_group"] == "mature" and s["mint"] not in seen and s["_status"] == "labelled":
        seen.add(s["mint"]); rows.append(s)
C, T0 = X.load_candles("data_v15", {s["sighting_id"] for s in rows})
for pol in (X.POLICIES[0], X.POLICIES[3], X.POLICIES[1]):
    for label, fn in (("pessimistic (protocol)", X.replay), ("optimistic bound", replay_opt)):
        X_replay = X.replay; X.replay = fn
        out = [(s["scan_id"], o["net"]) for s in rows for o in [X.outcome(s, pol, C, T0, 1.0)] if o["status"] == "labelled"]
        X.replay = X_replay
        a = X.arm_stats(out)
        print(f"{pol[0]:24s} | {label:22s} | n {a['n']} | mean {a['mean']:6.2f} {a['ci95']} | hit {a['hit_pct']}")
