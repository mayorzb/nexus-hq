#!/usr/bin/env python3
"""Front B forensic (eval-5 addendum 7): why candidate trades got worse under the addendum-5 allocation.

Read-only, offline, standard library. Exploratory: the groups below were split AFTER seeing the Front B results.
    python3 scripts/front_b_forensic.py [--data data_v15] [--until 2026-12-19T20:00]

Trades: CANDIDATE labels, one per mint per 24h (the live label rule applied to all history), 60-min horizon,
status labelled. Front B era: t0 >= 2026-12-16T00:18 (first scan on rules 1.5.3-ae6803) and < --until.
"""
import argparse, csv, os, statistics as st, sys
from collections import defaultdict
from datetime import datetime, timedelta

FB_START = "2026-12-16T00:18"


def load(d, n):
    with open(os.path.join(d, n), newline="") as fh:
        return list(csv.DictReader(fh, restval=""))


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--until", default="2026-12-19T20:00")
    a = ap.parse_args(argv)
    si = {x["sighting_id"]: x for x in load(a.data, "sightings.csv")}
    by = defaultdict(dict)
    for r in load(a.data, "labels.csv"):
        if r["decision"] == "CANDIDATE":
            by[r["sighting_id"]][r["horizon_min"]] = r
    t0 = lambda s: next(iter(by[s].values()))["t0"]
    last, keep = {}, []
    for s in sorted(by, key=t0):
        t, m = datetime.fromisoformat(t0(s)), next(iter(by[s].values()))["mint"]
        if m in last and t - last[m] < timedelta(hours=24):
            continue
        last[m] = t
        keep.append(s)
    keep = [s for s in keep if t0(s) < a.until and s in si]
    ok = lambda s: (by[s].get("60") or {}).get("status") == "labelled" and by[s]["60"]["net_pct"] != ""
    age = lambda s: f(si[s]["age_h"]) if f(si[s]["age_h"]) is not None else 1e9
    ch = lambda s: f(si[s]["ch_h1"])
    pre = [s for s in keep if t0(s) < FB_START and ok(s)]
    fb = [s for s in keep if t0(s) >= FB_START and ok(s)]
    groups = [
        ("pre-Front B, all (all 24h+)", pre),
        ("Front B, 24h+", [s for s in fb if age(s) >= 24]),
        ("Front B, 3-24h", [s for s in fb if age(s) < 24]),
        ("Front B, 3-24h, ch_h1 > +20%", [s for s in fb if age(s) < 24 and (ch(s) or 0) > 20]),
        ("Front B, 3-24h, ch_h1 <= +20%", [s for s in fb if age(s) < 24 and (ch(s) or 0) <= 20]),
        ("Front B, all", fb),
    ]
    out = [f"Front B forensic (exploratory, split after the fact), labels/sightings in {a.data}, until {a.until}",
           "60-min horizon, one trade per mint per 24h. Medians unless stated. ch_h1 = price change in the hour "
           "before the signal (from the feed).", "",
           "| Group | n | gross median % | net median % | net mean % | stops | TPs | ch_h1 median % | "
           "cost median pts | liquidity median $ | mcap median $ |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, ss in groups:
        if not ss:
            out.append(f"| {name} | 0 | | | | | | | | | |")
            continue
        r = [by[s]["60"] for s in ss]
        g = [float(x["gross_pct"]) for x in r]
        n_ = [float(x["net_pct"]) for x in r]
        c = [float(x["cost_pct"]) for x in r]
        chs = [ch(s) for s in ss if ch(s) is not None]
        liq = [f(si[s]["liq_usd"]) for s in ss if f(si[s]["liq_usd"]) is not None]
        mc = [f(si[s]["mcap_usd"]) for s in ss if f(si[s]["mcap_usd"])]
        out.append(f"| {name} | {len(ss)} | {st.median(g):.1f} | {st.median(n_):.1f} | {st.mean(n_):.1f} | "
                   f"{sum(x['exit_reason'] == 'stop' for x in r)} | {sum(x['exit_reason'] == 'take_profit' for x in r)} | "
                   f"{st.median(chs):.1f} | {st.median(c):.1f} | {st.median(liq):,.0f} | "
                   f"{(st.median(mc) if mc else 0):,.0f} |")
    text = "\n".join(out) + "\n"
    sys.stdout.write(text)
    return text


if __name__ == "__main__":
    main()
