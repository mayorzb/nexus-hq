#!/usr/bin/env python3
"""Front B (eval-5 addendum 5) checkpoint: pass/kill conditions at 3 sessions and the B/allocation re-evaluation.

Read-only, offline, standard library only. Reads data_v15/{scans,sightings,deep_results,shadow_deep}.csv.
Writes data_v15/reports/front_b_check.txt and prints the same. Exit 0 = PASS or PENDING, 2 = KILL.

Window: scans whose rules column equals --rules (default: the addendum-5 hash), grouped by run_id (one session = one
workflow run). The first 3 sessions that are followed by a later session (i.e. finished) are judged.

Gate-passer: sighting with no cheap-gate fail (deep-checked, NOT_CHECKED, or UNVERIFIED without a deep check).
deep_a unverified: deep_results row with n_fails == 0 and at least one onchain_rpc / rugcheck / holders_unreadable
fragment. deep_b (sell_quote, pool_check) unknowns are excluded by the addendum.
"""
import argparse
import csv
import os
import statistics as st
import sys
from datetime import datetime

DATA = os.environ.get("NEXUS_DATA_DIR", "data_v15")
RULES = "1.5.3-ae6803"
PRE = {"cand_per100": 2.58, "mature_per100": 0.00, "scan_min": 7.52, "deep_a_unverified": 31.9}  # 7-15 Dec baseline
DEEP_A = ("on-chain check failed", "rugcheck failed", "holder concentration")


def load(name):
    with open(os.path.join(DATA, name), newline="") as fh:
        return list(csv.DictReader(fh, restval=""))


def band(a):
    try:
        a = float(a)
    except (TypeError, ValueError):
        return "unknown"
    return "young" if a < 3 else "mature" if a < 24 else "old"


def gate_passer(x):
    return x["deep_checked"] == "1" or x["decision"] == "NOT_CHECKED" or \
        (x["decision"] == "UNVERIFIED" and x["deep_checked"] == "0")


def per100(rows):
    return 100 * sum(x["decision"] == "CANDIDATE" for x in rows) / len(rows) if rows else None


def rule_budget(times_ms, n_scans):
    """Addendum 5 budget rule with the corrected P (upper quartile x 1.2). Helius tier unknown -> treated as free."""
    if len(times_ms) < 4:
        return None, None
    p = st.quantiles(sorted(times_ms), n=4, method="inclusive")[2] * 1.2
    b = max(8, min(32, int(300_000 // p)))
    b = min(b, 20)                              # H unknown -> free-tier cap
    b = min(b, 12) if n_scans < 20 else b
    return round(p), b


def allocation(young_rows, mature_rows):
    ok = lambda r: r["n_fails"] == "0" and r["n_unknown"] == "0"
    yn, mn = len(young_rows), len(mature_rows)
    yp = sum(map(ok, young_rows)) / yn if yn else None
    mp = sum(map(ok, mature_rows)) / mn if mn else None
    if yn < 30:
        return "young n < 30 -> forced exploration young 25 / mature 50 / old 25", yn, yp, mp
    if yp < 0.01:
        return "young pass < 1% -> mature + old only, 50 / 50", yn, yp, mp
    if mp is not None and yp >= mp:
        return "young pass >= mature pass -> young 60 / mature 30 / old 10", yn, yp, mp
    return "otherwise -> even split", yn, yp, mp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", default=RULES)
    a = ap.parse_args()
    scans = [s for s in load("scans.csv") if s.get("rules") == a.rules]
    runs = []
    for s in scans:
        if not runs or runs[-1][0] != s.get("run_id"):
            runs.append((s.get("run_id"), []))
        runs[-1][1].append(s)
    done = runs[:-1]                         # the last run may still be going
    judged = done[:3]
    ids = {s["scan_id"] for _, ss in judged for s in ss}
    out = []
    w = out.append
    w(f"Front B checkpoint (eval-5 addendum 5)  rules={a.rules}  scans={len(scans)}  sessions={len(runs)} "
      f"(finished {len(done)})")
    timed = [s for s in scans if s.get("deep_a_s")]
    deep = [r for r in load("deep_results.csv") + load("shadow_deep.csv") if r.get("deep_a_s")]
    ms = [(float(r["deep_a_s"]) + float(r["deep_b_s"])) * 1000 for r in deep]
    p, b = rule_budget(ms, len(timed))
    w(f"N (scans with timing, all rules) = {len(timed)}; rule B = {b} (P = Q3 x 1.2 = {p} ms)"
      + ("  -> RE-EVALUATE B and allocation now (N >= 50)" if len(timed) >= 50 else "  (re-evaluate at N = 50)"))
    sh = load("shadow_deep.csv")
    young = [r for r in sh if r.get("age_band") == "young"]
    mature = [r for r in load("deep_results.csv") if r.get("age_band") == "mature"]
    rule, yn, yp, mp = allocation(young, mature)
    f = lambda v: "-" if v is None else f"{100 * v:.1f}%"
    w(f"allocation rule now: {rule}  (young n={yn} pass {f(yp)}; mature n={len(mature)} pass {f(mp)})")
    w("")
    if len(judged) < 3:
        w(f"VERDICT: PENDING - {len(judged)} of 3 finished sessions on these rules")
        code = 0
    else:
        si = [x for x in load("sightings.csv") if x["scan_id"] in ids]
        g = [x for x in si if gate_passer(x)]
        gm = [x for x in g if band(x["age_h"]) == "mature"]
        dur = [(datetime.fromisoformat(s["finished_at"]) - datetime.fromisoformat(s["started_at"])).total_seconds() / 60
               for _, ss in judged for s in ss if s["finished_at"]]
        dr = [r for r in load("deep_results.csv") if r["sighting_id"].split("-")[0] in ids]
        ua = [r for r in dr if r["n_fails"] == "0" and any(x.strip().lower().startswith(DEEP_A)
                                                            for x in r["unknowns"].split(";"))]
        c1, c2 = per100(g), per100(gm)
        c3 = st.median(dur) if dur else None
        c4 = 100 * len(ua) / len(dr) if dr else None
        conds = [("candidates per 100 gate-passers > 1.0", c1, c1 is not None and c1 > 1.0, len(g), PRE["cand_per100"]),
                 ("mature candidates per 100 mature gate-passers >= pre-change", c2,
                  c2 is not None and c2 >= PRE["mature_per100"], len(gm), PRE["mature_per100"]),
                 ("median scan duration < 18 min", c3, c3 is not None and c3 < 18, len(dur), PRE["scan_min"]),
                 ("deep_a unverified rate < 45%", c4, c4 is not None and c4 < 45, len(dr), PRE["deep_a_unverified"])]
        w("condition                                                  value      n   pre-change  result")
        for name, v, ok, n, pre in conds:
            res = "NO DATA" if v is None else ("PASS" if ok else "FAIL")
            w(f"{name:<58}{'-' if v is None else f'{v:.2f}':>6}{n:>7}{pre:>12}  {res}")
        nodata = [c for c in conds if c[1] is None]
        code = 2 if any(c[1] is not None and not c[2] for c in conds) else 0
        w("")
        if code:
            w("VERDICT: KILL - revert deep budget/allocation to pre-addendum and close Front B "
              "(needs a commit; owner approval)")
        elif nodata:
            w("VERDICT: NOT JUDGEABLE - a condition has no data in the 3 sessions (owner decides; no automatic kill)")
        else:
            w("VERDICT: PASS")
    text = "\n".join(out) + "\n"
    os.makedirs(os.path.join(DATA, "reports"), exist_ok=True)
    with open(os.path.join(DATA, "reports", "front_b_check.txt"), "w") as fh:
        fh.write(text)
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
