"""eval-5 addendum 6: entry-trigger arms on the 24h candle archive. Read only, offline, deterministic.

    python3 entry_trigger.py --data data_v15 --blobs <dir with extracted candles24 *.json.gz> [--out report.md]

Population: eval5_score primary population (aged_first, eval-5 period, GREEN+NEUTRAL, blob present, entry exists).
A sighting puts the mint on a watchlist; a paper buy happens only if the arm's trigger fires inside the watch window.
Archive limits (stated in the addendum): candles are [ts, o, h, l, c] with NO volume, and start 15 min before t0.
GeckoTerminal writes a 1-minute candle only for minutes with trades, so "active minutes" (candles present) is the
activity proxy used by arm AS. Every baseline trails from t0 - 15 min; no fixed pre-sighting lookback exists.

Arms (fixed before any trigger result was computed):
  BO  breakout: first minute m in the watch window whose close > the highest high of all candles in [t0-15min, m-1min]
  AS  activity surge (volume PROXY): first minute m in the watch window with >= 12 active minutes in (m-15, m], at least
      2x the trailing average active minutes per 15 min over [t0-15min, m-15min], and close(m) > the close of the last
      candle at or before m-15min (price up over the surge)
Watch window: t0 + 60 min to t0 + 20 h (so a 240-min hold fits inside the 24h12m archive).
Entry: HIGH of the first candle at >= trigger minute + 2 min, within 5 min; else no trade.
Exit: trailing 15% from the running high (candle LOW), rug rule (LOW <= 10% of entry -> -100), time exit at the close of
entry + 240 min (end tolerance 16 min, else unscored). Cost: the sighting's rt_cost_pct; net = max(-100, gross - cost).
Comparators (not variants): the same exit from the sighting entry (t0 + 2 min) on (a) every mint, (b) the triggered
mints only (timing vs selection).
Decision per arm: EDGE CANDIDATE only if triggered n >= 60, scan-weighted mean net > 0 AND 95% scan-clustered CI lower
bound > 0; otherwise NO EDGE. An edge candidate goes to a forward paper test (new addendum) - never to capital.
"""
import argparse, json, os, sys

import eval5_score as E5

WATCH_START_MIN, WATCH_END_MIN = 60, 20 * 60
HOLD_MIN = 240
TRAIL = 0.15
AS_MIN_ACTIVE, AS_MULT, AS_BLOCK_MIN = 12, 2.0, 15
MIN_TRIGGERED = 60


def _cs(d):
    return [tuple(float(x) for x in c[:5]) for c in d["candles"]]


def trigger_bo(cs, t0):
    lo, hi = t0 + WATCH_START_MIN * 60, t0 + WATCH_END_MIN * 60
    run_hi = None
    for c in cs:
        if c[0] < t0 - 15 * 60:
            continue
        if lo <= c[0] <= hi and run_hi is not None and c[4] > run_hi:
            return c[0]
        if c[0] > hi:
            return None
        run_hi = c[2] if run_hi is None else max(run_hi, c[2])
    return None


def trigger_as(cs, t0):
    lo, hi = t0 + WATCH_START_MIN * 60, t0 + WATCH_END_MIN * 60
    start = t0 - 15 * 60
    ts = [c[0] for c in cs if c[0] >= start]
    byts = {c[0]: c for c in cs}
    import bisect
    for c in cs:
        m = c[0]
        if m < lo:
            continue
        if m > hi:
            return None
        recent = bisect.bisect_right(ts, m) - bisect.bisect_right(ts, m - AS_BLOCK_MIN * 60)
        base_end = m - AS_BLOCK_MIN * 60
        span_min = (base_end - start) / 60
        if recent < AS_MIN_ACTIVE or span_min < AS_BLOCK_MIN:
            continue
        base = bisect.bisect_right(ts, base_end) - bisect.bisect_left(ts, start)
        avg = base / (span_min / AS_BLOCK_MIN)
        if recent < AS_MULT * avg:
            continue
        i = bisect.bisect_right(ts, base_end) - 1
        if i < 0:
            continue
        if c[4] > byts[ts[i]][4]:
            return m
    return None


def trade(cs, t_from, cost):
    """Entry = HIGH of first candle at >= t_from within 5 min. -> net % or None (no entry / unscorable end)."""
    ent = next((c for c in cs if c[0] >= t_from), None)
    if ent is None or ent[0] - t_from > 300 or ent[2] <= 0:
        return None
    e, end = ent[2], ent[0] + HOLD_MIN * 60
    win = [c for c in cs if ent[0] <= c[0] < end]
    peak, gross, closed = e, 0.0, False
    for c in win[1:]:
        if c[3] <= e * (1 - 0.90):
            return -100.0
        if c[3] <= peak * (1 - TRAIL):
            gross, closed = c[3] / e - 1, True
            break
        peak = max(peak, c[2])
    if not closed:
        if len(win) < 2 or end - win[-1][0] > 16 * 60:
            return None
        gross = win[-1][4] / e - 1
    return max(-100.0, 100 * gross - cost)


def score(pop):
    """pop: [(scan_id, t0, candles, cost)] -> dict of per-arm rows and comparators."""
    out = {"BO": [], "AS": [], "base_all": [], "base_BO": [], "base_AS": [], "fired": {"BO": 0, "AS": 0}, "n": len(pop)}
    for scan, t0, cs, cost in pop:
        b = trade(cs, t0 + 120, cost)
        out["base_all"].append((scan, b))
        for arm, fn in (("BO", trigger_bo), ("AS", trigger_as)):
            t = fn(cs, t0)
            if t is None:
                continue
            out["fired"][arm] += 1
            out[arm].append((scan, trade(cs, t + 120, cost)))
            out["base_" + arm].append((scan, b))
    return out


def verdict(s):
    if s.get("n", 0) < MIN_TRIGGERED:
        return f"NO EDGE (triggered n {s.get('n', 0)} < {MIN_TRIGGERED})"
    ok = s["mean"] > 0 and s["ci95"][0] > 0
    return "EDGE CANDIDATE -> forward paper test only" if ok else "NO EDGE"


def population(data, blobs):
    S, man, W, mints = E5.build(data, blobs)
    pop = []
    for m in mints:
        if not m["eval5"] or m["weather"] not in E5.GN:
            continue
        d = W[m["s"]["sighting_id"]]
        pop.append((m["scan"], E5.ts(d["t0"]), _cs(d), float(m["s"]["rt_cost_pct"] or 3.0)))
    return pop


def render(r):
    f = lambda s: (f"{s['mean']} ({s['ci95'][0]}, {s['ci95'][1]}) | {s['mean_n']} | {s['median']} | {s['hit_pct']}% | "
                   f"{s['big_loss_pct']}%") if s.get("n", 0) >= 2 else "-"
    L = ["# eval-5 addendum 6: entry-trigger arms (archive, offline)", "",
         f"Population: {r['n']} mints (eval-5 aged_first, GREEN+NEUTRAL, entry exists). Exit: trail 15%, 240 min.", "",
         "| Row | n | fired | mean net (scan-weighted) [95% CI] | mean (n-weighted) | median | hit | big loss |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, lab in (("base_all", "Sighting entry, all mints"), ("BO", "BO breakout"), ("base_BO", "  same mints, sighting entry"),
                   ("AS", "AS activity surge (proxy)"), ("base_AS", "  same mints, sighting entry")):
        s = r["stats"][k]
        fired = r["fired"].get(k, "")
        L.append(f"| {lab} | {s.get('n', 0)} | {fired} | {f(s)} |")
    L += ["", f"Verdict BO: {r['verdict']['BO']}", f"Verdict AS: {r['verdict']['AS']}", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--blobs", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    sc = score(population(a.data, a.blobs))
    r = {"n": sc["n"], "fired": sc["fired"],
         "stats": {k: E5.stats(sc[k]) for k in ("base_all", "BO", "base_BO", "AS", "base_AS")}}
    r["verdict"] = {k: verdict(r["stats"][k]) for k in ("BO", "AS")}
    text = render(r)
    if a.out:
        open(a.out, "w").write(text)
    print(text)
    print(json.dumps(r, default=str))


if __name__ == "__main__":
    sys.exit(main())
