"""Phase 1 exit lab: replay the recorded eval-2 pairs under alternative exit policies. Offline, read only, no new data.

    python3 exit_lab.py --data data_v15 [--cost-mult 2] [--cap scan|global] [--json]

Replay rules are the protocol's, applied to the archived 1-minute candles (data_v15/candles, all fetches merged per
sighting, the later fetch wins on a duplicate minute):
  entry  = HIGH of the first candle starting at or after t0 + 2 min, if it starts within 5 min (else unknown);
  checks = nexus_v15.price_problem over the window (flagged -> unreliable, not scored);
  rug    = a candle low 90%+ below entry -> -100 (all policies, including "no stop");
  stops  = filled at the candle LOW; a candle touching stop and target counts as the stop (pessimistic);
  time   = close of the last candle inside the window, which must trade within min(15, max(2, h//3)) + 1 min of the
           window end (else unknown);
  costs  = net = max(-100, gross - cost_mult x rt_cost_pct of that sighting's label row).
Labels that eval-2 settled as rug_confirmed (pool dead inside the 60m window, no candles) score -100 under every policy.
Archive limit: GeckoTerminal was asked for 300 minutes ending at t0 + 252 min, so NO candle exists past ~t0 + 4.2 h.
Policies that need 24 h of candles are reported as not computable, never estimated.
"""
import argparse, collections, glob, gzip, json, math, os, statistics as st, sys
from datetime import datetime

import nexus_eval as E2
import nexus_eval3 as e3
import nexus_v15 as nx

ATR_N, ATR_MIN_CANDLES = 14, 10
FLAT_STOP = -25.0

# (name, horizon_min, take_profit_pct, stop_pct, trail_giveback, atr_mult); horizon None = not computable from archive
POLICIES = [
    ("current TP40/SL25 60m", 60, 40, -25, None, None),
    ("trail 15% 60m", 60, None, None, 0.15, None),
    ("trail 25% 60m", 60, None, None, 0.25, None),
    ("trail 15% 4h", 240, None, None, 0.15, None),
    ("trail 25% 4h", 240, None, None, 0.25, None),
    ("time exit 4h, no stop", 240, None, None, None, None),
    ("TP40/SL25 4h", 240, 40, -25, None, None),
    ("ATR 2.0x stop, TP40 60m", 60, 40, None, None, 2.0),
    ("ATR 3.0x stop, TP40 60m", 60, 40, None, None, 3.0),
    ("time exit 24h, no stop", None, None, None, None, None),
    ("TP40/SL25 24h", None, 40, -25, None, None),
    ("no exit, hold to 24h close", None, None, None, None, None),
]


def load_candles(data, sids):
    out = collections.defaultdict(dict)       # sid -> {ts: candle}
    meta = {}
    for f in sorted(glob.glob(os.path.join(data, "candles", "*.jsonl.gz"))):
        with gzip.open(f, "rt") as fh:
            for line in fh:
                d = json.loads(line)
                if d["sighting_id"] not in sids:
                    continue
                meta[d["sighting_id"]] = datetime.fromisoformat(d["t0"]).timestamp()
                for c in d["candles"]:
                    out[d["sighting_id"]][int(c[0])] = tuple(float(x) for x in c)
    return {k: sorted(v.values()) for k, v in out.items()}, meta


def atr_pct(candles, before_ts, entry):
    pre = [c for c in candles if c[0] < before_ts][-(ATR_N + 1):]
    if len(pre) < ATR_MIN_CANDLES:
        return None
    trs = [max(c[2] - c[3], abs(c[2] - p[4]), abs(c[3] - p[4])) for p, c in zip(pre, pre[1:])]
    return 100 * st.mean(trs) / entry if trs and entry > 0 else None


def replay(candles, t0, h, tp, stop, trail, atr_k, cost, cost_mult=1.0):
    """-> dict(status, net, reason, atr_fallback) ; status in labelled | unknown | unreliable."""
    start = t0 + nx.ENTRY_DELAY_MIN * 60
    end = start + h * 60
    cs = [c for c in candles if start <= c[0] < end + 60]
    if not cs or cs[0][0] - start > 300 or cs[0][2] <= 0:
        return {"status": "unknown", "why": "no entry"}
    entry_c, entry = cs[0], cs[0][2]
    code, _ = nx.price_problem([c for c in cs if c[0] < end])
    if code:
        return {"status": "unreliable", "why": code}
    fallback = False
    if atr_k is not None:
        a = atr_pct(candles, entry_c[0], entry)
        if a is None:
            stop, fallback = FLAT_STOP, True
        else:
            stop = max(-(nx.RUG_DROP * 100) + 0.01, -atr_k * a)
    tp_px = entry * (1 + tp / 100) if tp is not None else None
    st_px = entry * (1 + stop / 100) if stop is not None else None
    peak, exit_px, reason = entry, None, None
    for c in cs[1:]:
        if c[0] >= end:
            break
        lo, hi = c[3], c[2]
        if lo <= entry * (1 - nx.RUG_DROP):
            return {"status": "labelled", "net": -100.0, "reason": "rug", "atr_fallback": fallback}
        if st_px is not None and lo <= st_px:
            exit_px, reason = lo, "stop"
            break
        if trail is not None and lo <= peak * (1 - trail):
            exit_px, reason = lo, "trail"
            break
        if tp_px is not None and hi >= tp_px:
            exit_px, reason = tp_px, "take_profit"
            break
        peak = max(peak, hi)                   # updated AFTER the checks: a candle cannot raise its own trail
    if exit_px is None:
        inside = [c for c in cs if c[0] < end]
        tol = min(15, max(2, h // 3))
        if len(inside) < 2 or end - inside[-1][0] > (tol + 1) * 60:
            return {"status": "unknown", "why": "thin window end"}
        exit_px, reason = inside[-1][4], "time"
    gross = 100 * (exit_px - entry) / entry
    return {"status": "labelled", "net": max(-100.0, gross - cost_mult * cost), "reason": reason, "atr_fallback": fallback}


def outcome(s, pol, C, T0, cost_mult):
    name, h, tp, stop, trail, atr_k = pol
    lab = s["_label"]
    if lab.get("exit_reason") == "rug_confirmed":
        return {"status": "labelled", "net": -100.0, "reason": "rug_confirmed", "atr_fallback": False}
    if s["sighting_id"] not in C:
        return {"status": "unknown", "why": "no candles"}
    return replay(C[s["sighting_id"]], T0[s["sighting_id"]], h, tp, stop, trail, atr_k, float(lab["cost_pct"]), cost_mult)


def arm_stats(rows):
    """rows: [(scan_id, net)] -> scan-level mean with seeded CI, hit rate, big-loss rate."""
    if not rows:
        return None
    bs = collections.defaultdict(list)
    for sc, v in rows:
        bs[sc].append(v)
    sm = [st.mean(v) for _, v in sorted(bs.items())]
    nets = [v for _, v in rows]
    return {"n": len(rows), "scans": len(sm), "mean": round(st.mean(sm), 2), "ci95": E2.boot_ci(sm),
            "token_mean": round(st.mean(nets), 2), "hit_pct": round(100 * sum(v > 0 for v in nets) / len(nets), 1),
            "big_loss_pct": round(100 * sum(v <= E2.BIG_LOSS for v in nets) / len(nets), 1)}


def run(data, cost_mult=1.0, cap_scope="scan", policies=POLICIES):
    res, first, raw, comp = e3.build(data, cap_scope=cap_scope)
    pairs = comp                                  # complete pairs under the recorded 60m labels (the 161)
    sids = {s["sighting_id"] for p in pairs for s in p}
    C, T0 = load_candles(data, sids)
    # validation: the replayed current policy must reproduce the recorded label
    agree = sum(1 for p in pairs for s in p
                if abs(outcome(s, POLICIES[0], C, T0, 1.0).get("net", 1e9) - s["_net"]) < 0.011)
    table = []
    for pol in policies:
        row = {"policy": pol[0], "computable": pol[1] is not None}
        if not row["computable"]:
            table.append(row)
            continue
        ys, ms, ds, unk, fb = [], [], collections.defaultdict(list), collections.Counter(), 0
        sens = {-100.0: collections.defaultdict(list), 0.0: collections.defaultdict(list)}
        for y, m in pairs:
            oy, om = outcome(y, pol, C, T0, cost_mult), outcome(m, pol, C, T0, cost_mult)
            fb += oy.get("atr_fallback", False) + om.get("atr_fallback", False)
            for g, o in (("young", oy), ("mature", om)):
                if o["status"] != "labelled":
                    unk[f"{g} {o['status']}"] += 1
            if oy["status"] == "labelled":
                ys.append((y["scan_id"], oy["net"]))
            if om["status"] == "labelled":
                ms.append((y["scan_id"], om["net"]))
            if oy["status"] == om["status"] == "labelled":
                ds[y["scan_id"]].append(oy["net"] - om["net"])
            for fill, d in sens.items():
                vy = oy["net"] if oy["status"] == "labelled" else fill
                vm = om["net"] if om["status"] == "labelled" else fill
                d[y["scan_id"]].append(vy - vm)
        eff = e3.scan_effect(ds)
        lo = e3.loso(eff["_scan_means"]) if eff else None
        row.update(young=arm_stats(ys), mature=arm_stats(ms), dropped=dict(sorted(unk.items())), atr_fallbacks=fb,
                   effect={k: v for k, v in (eff or {}).items() if not k.startswith("_")},
                   loso=lo, sens={str(k): e3.scan_effect(v)["mean"] for k, v in sens.items()})
        table.append(row)
    ranked = sorted((r for r in table if r["computable"]), key=lambda r: -r["mature"]["mean"])
    return {"pairs": len(pairs), "replay_agrees_with_recorded_60m": f"{agree}/{2 * len(pairs)}", "cost_mult": cost_mult,
            "cap_scope": cap_scope, "variants_tested": sum(r["computable"] for r in table), "table": table,
            "ranking_by_mature": [r["policy"] for r in ranked]}


def render(r):
    L = [f"# Exit lab (pairs = {r['pairs']}, cost x{r['cost_mult']}, cap = {r['cap_scope']})", "",
         f"- replay of the current policy reproduces the recorded 60m net (to 0.01) for {r['replay_agrees_with_recorded_60m']} arms",
         f"- variants tested this run: {r['variants_tested']}", "",
         "| policy | mature mean [CI] | mature hit% | mature big-loss% | young mean | young hit% | young-mature [CI] | young worse scans | n pairs | dropped |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    by = {x["policy"]: x for x in r["table"]}
    for name in r["ranking_by_mature"] + [x["policy"] for x in r["table"] if not x["computable"]]:
        x = by[name]
        if not x["computable"]:
            L.append(f"| {name} | not computable: archive ends ~4.2h after t0 | | | | | | | | |")
            continue
        m, y, e = x["mature"], x["young"], x["effect"]
        L.append(f"| {name} | {m['mean']} {m['ci95']} | {m['hit_pct']} | {m['big_loss_pct']} | {y['mean']} | {y['hit_pct']} | "
                 f"{e.get('mean')} {e.get('ci95')} | {e.get('scans_negative')}/{e.get('n_scans')} | {e.get('n_pairs')} | "
                 f"{', '.join(f'{k} {v}' for k, v in x['dropped'].items()) or '-'}"
                 f"{'; ATR fallback ' + str(x['atr_fallbacks']) if x['atr_fallbacks'] else ''} |")
    L += ["", "Sensitivity (young-mature with every dropped arm imputed):", ""]
    for name in r["ranking_by_mature"]:
        x = by[name]
        L.append(f"- {name}: dropped=-100 -> {x['sens']['-100.0']}; dropped=0 -> {x['sens']['0.0']}; "
                 f"LOSO [{x['loso']['min']}, {x['loso']['max']}] holds={x['loso']['holds']}")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--cost-mult", type=float, default=1.0)
    ap.add_argument("--cap", choices=("scan", "global"), default="scan")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = run(a.data, a.cost_mult, a.cap)
    sys.stdout.write(json.dumps(r, indent=1, sort_keys=True, default=str) + "\n" if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
