"""eval-5 interim scorer (PREREG_EVAL4.md, eval-5 addendum 3). Read only. Deterministic.

    python3 eval5_score.py --data data_v15 --blobs <dir with extracted candles24 *.json.gz> [--json]

Joins candles24/manifest.csv to the 24h candle blobs (release assets) and scores each MINT (first liquid aged sighting).
Path metrics, three exit arms (scalp TP40/SL25 60m; trail-15% 24h; multiple: thirds at +100/+200/+400%, stop -50%,
24h), views (regime, feed, chase filter, price-problem flag), power, and the fill test (fill_log x candles).
price_problem codes (jump_up etc.) are FLAGS here, never a reject. All results are interim and descriptive; the
eval-5 verdict rule is unchanged.
"""
import argparse, collections, csv, glob, gzip, json, math, os, random, statistics as st, sys
from datetime import datetime

import candles24 as c24
import nexus_eval as E2
import nexus_v15 as nx

EVAL5_START = "2026-12-04T23:00"
GN, RR = ("GREEN", "NEUTRAL"), ("RED", "DEEP_RED")
CHASE_CH_H1 = 100.0
ARMS = ("S", "T", "M", "F80", "F90")


def ts(s):
    return datetime.fromisoformat(s).timestamp()


def load(data, blobs):
    S = list(csv.DictReader(open(os.path.join(data, "sightings.csv"))))
    man = {}
    for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(data)), "candles24", "manifest.csv"))):
        man[r["sighting_id"]] = r
    W = {}
    for f in sorted(glob.glob(os.path.join(blobs, "**", "*.json.gz"), recursive=True)):
        with gzip.open(f, "rt") as fh:
            d = json.load(fh)
        W[d["sighting_id"]] = d
    return S, man, W


def path(d):
    """-> dict of path metrics or None (no entry)."""
    t0 = ts(d["t0"])
    start, end = t0 + 120, t0 + 120 + 1440 * 60
    cs = [tuple(float(x) for x in c[:5]) for c in d["candles"] if start <= c[0] < end + 60]
    if not cs or cs[0][0] - start > 300 or cs[0][2] <= 0:
        return None
    e = cs[0][2]
    inside = [c for c in cs if c[0] < end]
    rest = inside[1:]
    out = {"entry": e, "t_entry": cs[0][0], "candles": inside, "end": end,
           "flag": nx.price_problem(inside)[0] or "", "covered_to_h": (inside[-1][0] - t0) / 3600}
    hi = max((c[2] for c in rest), default=e)
    out["peak_x"] = hi / e
    for k in (2, 3, 5, 10):
        c = next((c for c in rest if c[2] >= k * e), None)
        out[f"t{k}x_h"] = round((c[0] - cs[0][0]) / 3600, 2) if c else None
    c = next((c for c in rest if c[4] >= 2 * e), None)
    out["t2x_close_h"] = round((c[0] - cs[0][0]) / 3600, 2) if c else None
    out["mae"] = min((c[3] for c in rest), default=e) / e - 1
    peak, mdd = e, 0.0
    for c in rest:
        mdd = min(mdd, c[3] / peak - 1)
        peak = max(peak, c[2])
    out["mdd_from_peak"] = mdd
    return out


def exit_sim(p, arm, cost, cost_mult=1.0):
    """arm in S (TP40/SL25 60m), T (trail 15% 24h), M (thirds at 2x/3x/5x, stop -50%, 24h), F80/F90 (fixed stop -80% /
       -90%, no take-profit, 24h; addendum 4, exploratory). The rug rule (LOW <= 10% of entry -> -100) runs first, so
       F90 coincides with it. -> net % or None."""
    e, cs = p["entry"], p["candles"]
    if arm == "S":
        horizon_end = p["t_entry"] + 60 * 60
    else:
        horizon_end = p["end"]
    win = [c for c in cs if c[0] < horizon_end]
    gross, left, peak = 0.0, 1.0, e
    barriers = [(2.0, 1 / 3), (3.0, 1 / 3), (5.0, 1 / 3)] if arm == "M" else []
    for c in win[1:]:
        lo, hi = c[3], c[2]
        if lo <= e * (1 - nx.RUG_DROP):
            return -100.0
        if arm == "S" and lo <= e * 0.75:
            gross += left * (lo / e - 1); left = 0; break
        if arm == "T" and lo <= peak * 0.85:
            gross += left * (lo / e - 1); left = 0; break
        if arm in ("F80", "F90") and lo <= e * (0.2 if arm == "F80" else 0.1):
            gross += left * (lo / e - 1); left = 0; break
        if arm == "M" and lo <= e * 0.5:
            gross += left * (lo / e - 1); left = 0; break
        if arm == "S" and hi >= e * 1.4:
            gross += left * 0.4; left = 0; break
        if arm == "M":
            while barriers and hi >= barriers[0][0] * e:
                k, w = barriers.pop(0)
                gross += w * (k - 1); left -= w
            if left <= 1e-9:
                left = 0; break
        peak = max(peak, hi)
    if left > 0:
        h = 60 if arm == "S" else 1440
        if len(win) < 2 or horizon_end - win[-1][0] > (min(15, max(2, h // 3)) + 1) * 60:   # protocol end tolerance
            return None
        gross += left * (win[-1][4] / e - 1)
    return max(-100.0, 100 * gross - cost_mult * cost)


def stats(rows):
    """rows: [(scan_id, value)] -> scan-clustered mean + CI, median, quantiles, n."""
    rows = [(a, b) for a, b in rows if b is not None]
    if len(rows) < 2:
        return {"n": len(rows)}
    bs = collections.defaultdict(list)
    for sc, v in rows:
        bs[sc].append(v)
    sm = [st.mean(v) for _, v in sorted(bs.items())]
    v = sorted(b for _, b in rows)
    q = lambda f: round(v[min(len(v) - 1, int(f * len(v)))], 1)
    return {"n": len(v), "scans": len(sm), "mean": round(st.mean(sm), 2), "mean_n": round(st.mean(v), 2),
            "ci95": E2.boot_ci(sm),
            "median": round(st.median(v), 2), "p10": q(.1), "p25": q(.25), "p75": q(.75), "p90": q(.9), "p99": q(.99),
            "max": round(v[-1], 1),
            "hit_pct": round(100 * sum(x > 0 for x in v) / len(v), 1),
            "big_loss_pct": round(100 * sum(x <= -20 for x in v) / len(v), 1), "sd": round(st.pstdev(v), 1)}


def build(data, blobs):
    S, man, W = load(data, blobs)
    pop = [s for s in c24.aged_first(S) if s["sighting_id"] in W]
    mints = []
    for s in pop:
        p = path(W[s["sighting_id"]])
        if p is None:
            continue
        cost = float(s["rt_cost_pct"] or 3.0)
        try:
            ch = float(s["ch_h1"])
        except ValueError:
            ch = None
        src = s["source"]
        m = {"s": s, "p": p, "scan": s["scan_id"], "eval5": s["seen_at"] >= EVAL5_START, "weather": s["weather"],
             "feed": "jupiter" if src.startswith("jup_") else "existing", "chase": ch is not None and ch > CHASE_CH_H1,
             "flag": p["flag"]}
        for arm in ARMS:
            m[arm] = exit_sim(p, arm, cost)
            m[arm + "2x"] = exit_sim(p, arm, cost, 2.0)
        mints.append(m)
    return S, man, W, mints


def multiples(ms):
    ms = [m for m in ms if m["p"]["covered_to_h"] >= 23.5 or m["p"]["peak_x"] >= 2]   # full window or already 2x
    n = len(ms)
    if not n:
        return {"n": 0}
    px = sorted(m["p"]["peak_x"] for m in ms)
    q = lambda f: round(px[min(n - 1, int(f * n))], 2)
    t2 = sorted(m["p"]["t2x_h"] for m in ms if m["p"]["t2x_h"] is not None)
    nf = [m["p"]["peak_x"] for m in ms if not m["flag"]]
    return {"n": n, "peak_x_median": q(.5), "p75": q(.75), "p90": q(.9), "p99": q(.99), "max": round(px[-1], 1),
            "max_excl_flag": round(max(nf), 1) if nf else None,
            **{f"reach_{k}x_pct": round(100 * sum(x >= k for x in px) / n, 1) for k in (2, 3, 5, 10)},
            "t2x_h_median": round(st.median(t2), 1) if t2 else None,
            "t2x_close_pct": round(100 * sum(1 for m in ms if m["p"]["t2x_close_h"] is not None) / n, 1),
            "mae_median_pct": round(100 * st.median(m["p"]["mae"] for m in ms), 1),
            "mdd_median_pct": round(100 * st.median(m["p"]["mdd_from_peak"] for m in ms), 1)}


def view(ms, name):
    out = {"view": name, "multiples": multiples(ms),
           **{arm: stats([(m["scan"], m[arm]) for m in ms]) for arm in ARMS},
            **{a + "_2xcost": stats([(m["scan"], m[a + "2x"]) for m in ms]) for a in ARMS if a != "S"}}
    for arm in ARMS:                                     # flags-excluded max beside every arm's p99 and max
        v = [m[arm] for m in ms if m[arm] is not None and not m["flag"]]
        if out[arm].get("n", 0) >= 2:
            out[arm]["max_excl_flag"] = round(max(v), 1) if v else None
    return out


def power(ms):
    v = [m["T"] for m in ms if m["T"] is not None]
    if len(v) < 10:
        return {}
    sd = st.pstdev(v)
    return {"sd_T": round(sd, 1), "n_for_plus5_80pct": math.ceil(((1.96 + 0.84) * sd / 5) ** 2),
            "n_for_plus10_80pct": math.ceil(((1.96 + 0.84) * sd / 10) ** 2), "n_now": len(v)}


def paired(S, mints, seed=13):
    """Tier A (CANDIDATE) eval-5 mints vs mean of 2 matched same-scan aged controls (0.5-2x liquidity), arm T."""
    by_scan = collections.defaultdict(list)
    for m in mints:
        by_scan[m["scan"]].append(m)
    cand_ids = {s["sighting_id"] for s in S if s["decision"] == "CANDIDATE"}
    rnd, diffs = random.Random(seed), []
    for m in sorted(mints, key=lambda m: m["s"]["sighting_id"]):
        if m["s"]["sighting_id"] not in cand_ids or m["T"] is None:
            continue
        liq = float(m["s"]["liq_usd"] or 0)
        pool = [x for x in by_scan[m["scan"]] if x is not m and x["T"] is not None and liq and
                0.5 <= float(x["s"]["liq_usd"] or 0) / liq <= 2]
        if not pool:
            continue
        ctl = rnd.sample(sorted(pool, key=lambda x: x["s"]["sighting_id"]), min(2, len(pool)))
        diffs.append((m["scan"], m["T"] - st.mean(x["T"] for x in ctl)))
    out = stats(diffs)
    if out.get("n", 0) >= 10:
        out["n_for_plus5_80pct"] = math.ceil(((1.96 + 0.84) * out["sd"] / 5) ** 2)
    return out


def fill_test(data, W):
    rows = [r for r in csv.DictReader(open(os.path.join(data, "fill_log.csv"))) if r["status"] == "ok"]
    res = collections.defaultdict(list)
    for r in rows:
        d = W.get(r["sighting_id"])
        if not d:
            continue
        q = float(r["jup_buy_px"]); qa = int(r["quote_at"]); t0 = ts(d["t0"])
        cs = [tuple(float(x) for x in c[:5]) for c in d["candles"]]
        qc = next((c for c in cs if c[0] <= qa < c[0] + 60), None)
        ec = next((c for c in cs if c[0] >= t0 + 120), None)
        if qc:
            for k, i in (("quote_min_high", 2), ("quote_min_open", 1), ("quote_min_close", 4)):
                res[k].append(100 * (qc[i] - q) / q)
            res["quote_min_typical"].append(100 * ((qc[2] + qc[3] + qc[4]) / 3 - q) / q)
        if ec and ec[0] - (t0 + 120) <= 300:
            res["entry_candle_high"].append(100 * (ec[2] - q) / q)
        if r["model_rt_cost_pct"]:
            res["quoted_minus_model_rt"].append(float(r["quoted_rt_loss_pct"]) - float(r["model_rt_cost_pct"]))
        res["quote_lag_min"].append(int(r["quote_lag_s"]) / 60)
    vp = os.path.join(data, "fill_vwap.csv")
    if os.path.exists(vp):
        for r in csv.DictReader(open(vp)):
            if r["status"] == "ok":
                res["vwap_minus_quote"].append(float(r["vwap_minus_quote_pct"]))
    out = {"fill_rows_ok": len(rows)}
    for k, v in res.items():
        v = sorted(v)
        out[k] = {"n": len(v), "median": round(st.median(v), 2), "p25": round(v[len(v) // 4], 2),
                  "p75": round(v[(3 * len(v)) // 4], 2)} if v else {"n": 0}
    return out


def run(data, blobs):
    S, man, W, mints = build(data, blobs)
    e5 = [m for m in mints if m["eval5"]]
    views = [view([m for m in e5 if m["weather"] in GN], "eval-5 GREEN+NEUTRAL (primary population)"),
             view([m for m in e5 if m["weather"] in GN and m["feed"] == "existing"], "  existing feeds only"),
             view([m for m in e5 if m["weather"] in GN and m["feed"] == "jupiter"], "  Jupiter feeds only"),
             view([m for m in e5 if m["weather"] in GN and not m["flag"]], "  price-problem flag excluded"),
             view([m for m in e5 if m["weather"] in GN and not m["chase"]], "  chase filter: kept (ch_h1 <= +100%)"),
             view([m for m in e5 if m["weather"] in GN and m["chase"]], "  chase filter: excluded (ch_h1 > +100%)"),
             view([m for m in e5 if m["weather"] in RR], "eval-5 RED+DEEP_RED (regime block test)"),
             view([m for m in mints if not m["eval5"]], "context: pre-eval-5 windows (all regimes)")]
    gn = [m for m in e5 if m["weather"] in GN]
    comp = {"multiples_n": sum(1 for m in gn if m["p"]["covered_to_h"] >= 23.5 or m["p"]["peak_x"] >= 2),
            "multiples_jupiter": sum(1 for m in gn if m["feed"] == "jupiter" and (m["p"]["covered_to_h"] >= 23.5 or m["p"]["peak_x"] >= 2)),
            "arms_n": sum(1 for m in gn if m["T"] is not None),
            "arms_jupiter": sum(1 for m in gn if m["feed"] == "jupiter" and m["T"] is not None)}
    cl = [s for s in S if s["decision"] == "CANDIDATE" and s["label_this"] == "1"]
    boundary = {"since": nx.CAND_PER_MINT_SINCE, "pre_fix_rows": sum(1 for s in cl if s["seen_at"] < nx.CAND_PER_MINT_SINCE),
                "post_fix_rows": sum(1 for s in cl if s["seen_at"] >= nx.CAND_PER_MINT_SINCE)}
    return {"composition": comp, "candidate_label_boundary": boundary, "mints_scored": len(mints), "eval5_mints": len(e5), "flagged_eval5": sum(1 for m in e5 if m["flag"]),
            "views": views, "power": power(gn), "paired": paired(S, gn), "fill_test": fill_test(data, W)}


def render(r):
    L = [f"# eval-5 interim scorer (descriptive; verdict rule unchanged)", "",
         f"mints scored {r['mints_scored']}, eval-5 {r['eval5_mints']} (price-problem flagged {r['flagged_eval5']})", "",
         f"**Pooled GREEN+NEUTRAL is mostly Jupiter-sourced:** {r['composition']['multiples_jupiter']}/{r['composition']['multiples_n']} "
         f"= {100*r['composition']['multiples_jupiter']/max(1,r['composition']['multiples_n']):.0f}% of the multiples rows and "
         f"{r['composition']['arms_jupiter']}/{r['composition']['arms_n']} = {100*r['composition']['arms_jupiter']/max(1,r['composition']['arms_n']):.0f}% "
         f"of the exit-arm rows. Read every arm by feed; pooled figures alone can invert a conclusion.", "",
         f"Candidate-label compliance boundary (CAND_PER_MINT_SINCE = {r['candidate_label_boundary']['since']}): "
         f"{r['candidate_label_boundary']['pre_fix_rows']} pre-fix rows, {r['candidate_label_boundary']['post_fix_rows']} post-fix rows. "
         f"The primary arm (aged_first) is not affected by this fix.", ""]
    L += ["## Multiples (24h, from entry)", "",
          "| view | n | median peak x | p75 | p90 | p99 \\| max \\| excl-flag max | reach 2x | 3x | 5x | 10x | median h to 2x | close>=2x | median MAE | median DD from peak |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in r["views"]:
        x = v["multiples"]
        if x.get("n"):
            L.append(f"| {v['view']} | {x['n']} | {x['peak_x_median']} | {x['p75']} | {x['p90']} | p99 {x['p99']} \\| max {x['max']} \\| excl-flag max {x['max_excl_flag']} | "
                     f"{x['reach_2x_pct']}% | {x['reach_3x_pct']}% | {x['reach_5x_pct']}% | {x['reach_10x_pct']}% | "
                     f"{x['t2x_h_median']} | {x['t2x_close_pct']}% | {x['mae_median_pct']}% | {x['mdd_median_pct']}% |")
    L += ["", "## Exit arms (net % per mint after costs; S scalp TP40/SL25 60m, T trail-15% 24h, M thirds at 2x/3x/5x stop -50% 24h, "
          "F80/F90 fixed stop -80%/-90% no take-profit 24h: EXPLORATORY, addendum 4)", "",
          "| view | arm | n | mean (scan-weighted) [scan CI] | mean (n-weighted) | median | p10 | p90 | p99 \\| max \\| excl-flag max | hit % | big-loss % | 2x cost mean (scan-weighted) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in r["views"]:
        for arm in ARMS:
            x = v[arm]
            if x.get("n", 0) >= 2:
                c2 = v.get(arm + "_2xcost", {}).get("mean", "") if arm != "S" else ""
                L.append(f"| {v['view']} | {arm} | {x['n']} | {x['mean']} {x['ci95']} | {x['mean_n']} | {x['median']} | {x['p10']} | {x['p90']} | "
                         f"p99 {x['p99']} \\| max {x['max']} \\| excl-flag max {x.get('max_excl_flag')} | {x['hit_pct']} | {x['big_loss_pct']} | {c2} |")
    L += ["", "## Power", "", f"- unpaired (arm T, eval-5 G+N): {r['power']}", f"- paired (Tier A vs 2 matched same-scan controls, arm T): {r['paired']}",
          "", "## Fill test (positive = candle price ABOVE the Jupiter quote)", ""]
    for k, x in r["fill_test"].items():
        L.append(f"- {k}: {x}")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--blobs", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = run(a.data, a.blobs)
    sys.stdout.write(json.dumps(r, indent=1, sort_keys=True, default=str) + "\n" if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
