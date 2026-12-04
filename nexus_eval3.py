"""eval-3 research instrument. Read only. Does NOT change eval-2: nexus_eval.py and PROTOCOL_EVAL2.md are untouched,
and this module only imports eval-2's read-only helpers.

    python3 nexus_eval3.py --data data_v15 [--cap scan|global] [--ratio 0.5,2] [--json]

What eval-3 adds over the eval-2 report (Phase 0 of the Dec 2026 brief):
  - all four section-7 conditions are computed: effect size + CI, share of pairs young worse, leave-one-scan-out,
    per-regime direction (floor 10 pairs; smaller regimes are reported as underpowered, never merged);
  - the review string is printed only when the sample milestone is met AND all four conditions pass;
  - drop-rate sensitivity: unknown/unreliable outcomes imputed as -100 and as 0, both shown next to the headline;
  - group_of matches the age rule with a regex, not a hardcoded prefix;
  - exactly one label row per (sighting_id, horizon) is asserted on load (duplicates raise, no last-write-wins);
  - the matching funnel (young -> matched -> complete) is a tracked metric against a fixed baseline;
  - optional global reuse cap keyed by MINT (Phase 2) and a seeded random-mature control arm (Phase 2).
Same input files -> byte-identical output (seeded bootstrap, sorted iteration).
"""
import argparse, collections, csv, json, math, os, random, re, statistics as st, sys

import nexus_eval as E2   # read-only reuse: read(), own_fails(), boot_ci(); eval-2 code path is not modified

YOUNG_RULE = re.compile(r"^younger than \d+(?:\.\d+)?h\b")      # matches nexus_v15: f"younger than {MIN_AGE_H:g}h ..."
AGE_SPLIT_H = 3.0
FINAL = ("labelled", "unknown", "unreliable")                     # statuses that will not change any more
DROPPED = ("unknown", "unreliable")
REGIME_FLOOR = 10
FUNNEL_BASELINE = {"young": 1711, "matched": 266, "match_rate_pct": 15.5, "complete": 161}
BIG_LOSS = E2.BIG_LOSS
CONTROL_SEED = 11
PROTOCOL3_FILE = "PROTOCOL_EVAL3.md"
PROTOCOL3_SHA256 = "96219197b671b92105f5a2b8f1bc8dda42d85bf3cb883d3429c3333058623f7b"   # test_eval3 fails if one byte of the protocol changes
PROTOCOL4_FILE = "PROTOCOL_EVAL4.md"
PROTOCOL4_SHA256 = "4153a5f52dfe4d21de57eaec682a47b694487b3fa48ccb69d1926059db8488db"   # test_eval3 fails if one byte of the eval-4 protocol changes
PROTOCOL5_FILE = "PROTOCOL_EVAL5.md"
PROTOCOL5_SHA256 = "007f559f290c4485fe732f579a029b48003698d2bfb4da5031f4119cd575e9c0"   # pinned before any eval-5 collection


class DuplicateLabelError(ValueError):
    pass


def group_of(s):
    try:
        age = float(s.get("age_h") or "nan")
    except ValueError:
        return "other"
    if math.isnan(age):
        return "other"
    f = E2.own_fails(s)
    if age < AGE_SPLIT_H and len(f) == 1 and YOUNG_RULE.match(f[0]):
        return "young"
    if age >= AGE_SPLIT_H and not f:
        return "mature"
    return "other"


def load_labels(data, protocol, horizon="60"):
    rows = [r for r in E2.read(os.path.join(data, "labels.csv")) if r.get("protocol") == protocol]
    seen = collections.Counter((r["sighting_id"], r["horizon_min"]) for r in rows)
    dups = sorted(k for k, v in seen.items() if v > 1)
    if dups:
        raise DuplicateLabelError(f"{len(dups)} duplicate (sighting_id, horizon) label rows, first: {dups[:3]}")
    return {r["sighting_id"]: r for r in rows if r["horizon_min"] == horizon}


def load(data, protocol="eval-2", horizon="60"):
    S = [r for r in E2.read(os.path.join(data, "sightings.csv")) if r.get("protocol") == protocol]
    L = load_labels(data, protocol, horizon)
    first = [s for s in S if s["label_this"] == "1"]
    for s in first:
        s["_group"] = group_of(s)
        lab = L.get(s["sighting_id"]) or {}
        s["_label"] = lab
        s["_status"] = lab.get("status", "no label row")
        s["_net"] = float(lab["net_pct"]) if s["_status"] == "labelled" and lab.get("net_pct") else None
        s["_liq"] = float(s["liq_usd"])
    return S, first


def match(first, ratio=(0.5, 2.0), cap=2, cap_scope="scan"):
    """eval-2 matching (cap_scope='scan', key = sighting) or the Phase 2 fix (cap_scope='global', key = mint, uses
       counted across the whole window in scan order)."""
    by_scan = collections.defaultdict(lambda: {"young": [], "mature": []})
    for s in first:
        if s["_group"] in ("young", "mature"):
            by_scan[s["scan_id"]][s["_group"]].append(s)
    uses = collections.Counter()
    out = []
    for sid in sorted(by_scan):
        if cap_scope == "scan":
            uses = collections.Counter()
        key = (lambda m: m["sighting_id"]) if cap_scope == "scan" else (lambda m: m["mint"])
        for y in sorted(by_scan[sid]["young"], key=lambda r: (-r["_liq"], r["sighting_id"])):
            cands = [m for m in by_scan[sid]["mature"] if ratio[0] <= m["_liq"] / y["_liq"] <= ratio[1]]
            free = [m for m in cands if uses[key(m)] < cap]
            if not free:
                out.append((y, None, "no eligible comparator" if not cands else f"comparators used {cap}x"))
                continue
            m = min(free, key=lambda m: (abs(math.log(m["_liq"] / y["_liq"])), uses[key(m)], m["sighting_id"]))
            uses[key(m)] += 1
            out.append((y, m, ""))
    return out


def control_arm(first, pairs, ratio=(0.5, 2.0), seed=CONTROL_SEED):
    """Phase 2: for every young token, one random token aged >= 3h from the same scan and liquidity band, chosen from
       ALL labelled-candidate sightings of that age (any decision), seeded. Logged as (young sid -> control sid)."""
    rnd = random.Random(seed)
    pool = collections.defaultdict(list)
    for s in first:
        try:
            if float(s["age_h"]) >= AGE_SPLIT_H:
                pool[s["scan_id"]].append(s)
        except ValueError:
            pass
    log = []
    for y, _, _ in sorted(pairs, key=lambda p: p[0]["sighting_id"]):
        c = sorted((m for m in pool[y["scan_id"]] if ratio[0] <= m["_liq"] / y["_liq"] <= ratio[1]),
                   key=lambda m: m["sighting_id"])
        log.append((y, rnd.choice(c) if c else None))
    return log


CONTROL2_SEED = 13


def control_arm2(first, raw, ratio=(0.5, 2.0), k=2, cap=2, seed=CONTROL2_SEED):
    """eval-4 control (PREREG_EVAL4.md Phase 2): k random aged (>= 3h) labelled rows per young token from the same scan
       and liquidity band, ANY decision, without replacement; each control mint used at most `cap` times overall."""
    rnd = random.Random(seed)
    pool = collections.defaultdict(list)
    for s in first:
        try:
            if float(s["age_h"]) >= AGE_SPLIT_H:
                pool[s["scan_id"]].append(s)
        except ValueError:
            pass
    uses, log = collections.Counter(), []
    for y, m, _ in sorted(raw, key=lambda p: (p[0]["scan_id"], p[0]["sighting_id"])):
        c = sorted((x for x in pool[y["scan_id"]] if ratio[0] <= x["_liq"] / y["_liq"] <= ratio[1]
                    and uses[x["mint"]] < cap), key=lambda x: x["sighting_id"])
        pick = rnd.sample(c, min(k, len(c)))
        for x in pick:
            uses[x["mint"]] += 1
        log.append((y, m, pick))
    return log


def selection_decomposition(first):
    """Standing metric: selected (mature) vs removed (aged, failed an own rule) vs whole aged pool, one row per mint."""
    seen, rows = set(), []
    for s in sorted(first, key=lambda s: (s["seen_at"], s["sighting_id"])):
        try:
            aged = float(s["age_h"]) >= AGE_SPLIT_H
        except ValueError:
            aged = False
        if aged and s["mint"] not in seen and s["_net"] is not None:
            seen.add(s["mint"])
            rows.append(s)

    def summ(xs):
        v = [s["_net"] for s in xs]
        bs = collections.defaultdict(list)
        for s in xs:
            bs[s["scan_id"]].append(s["_net"])
        sm = [st.mean(x) for _, x in sorted(bs.items())]
        return {"n": len(v), "mean": round(st.mean(v), 2), "median": round(st.median(v), 2),
                "hit_pct": round(100 * sum(x > 0 for x in v) / len(v), 1),
                "big_loss_pct": round(100 * sum(x <= BIG_LOSS for x in v) / len(v), 1),
                "scan_ci95": E2.boot_ci(sm)} if len(v) > 1 else {"n": len(v)}
    sel = [s for s in rows if s["_group"] == "mature"]
    rem = [s for s in rows if s["_group"] != "mature"]
    rnd = random.Random(E2.BOOT_SEED)
    a, b = [s["_net"] for s in sel], [s["_net"] for s in rem]
    d = sorted(st.mean(rnd.choice(a) for _ in a) - st.mean(rnd.choice(b) for _ in b) for _ in range(E2.BOOT_N))
    return {"pool": summ(rows), "selected": summ(sel), "removed": summ(rem),
            "selected_minus_removed": round(st.mean(a) - st.mean(b), 2),
            "ci95": (round(d[int(0.025 * E2.BOOT_N)], 2), round(d[int(0.975 * E2.BOOT_N) - 1], 2))}


def scan_effect(diffs_by_scan):
    """diffs_by_scan: {scan_id: [pair differences]} -> scan-level mean, seeded CI, scan means."""
    sm = {k: st.mean(v) for k, v in sorted(diffs_by_scan.items()) if v}
    if not sm:
        return None
    vals = list(sm.values())
    return {"mean": round(st.mean(vals), 2), "ci95": E2.boot_ci(vals), "n_scans": len(vals),
            "n_pairs": sum(len(v) for v in diffs_by_scan.values()),
            "scans_negative": sum(v < 0 for v in vals), "_scan_means": sm}


def loso(scan_means):
    keys = sorted(scan_means)
    if len(keys) < 2:
        return None
    full = st.mean(scan_means.values())
    drops = {k: st.mean(scan_means[j] for j in keys if j != k) for k in keys}
    lo, hi = min(drops.values()), max(drops.values())
    sign = -1 if full < 0 else 1
    return {"min": round(lo, 2), "max": round(hi, 2), "holds": all((v < 0) if sign < 0 else (v > 0) for v in drops.values()),
            "argmin": min(drops, key=drops.get), "argmax": max(drops, key=drops.get)}


def by_scan(pairs, value):
    d = collections.defaultdict(list)
    for y, m in pairs:
        v = value(y, m)
        if v is not None:
            d[y["scan_id"]].append(v)
    return d


def regimes(pairs, value):
    out = collections.OrderedDict()
    for g in ("GREEN", "NEUTRAL", "RED", "DEEP_RED"):
        sub = [(y, m) for y, m in pairs if y["weather"] == g]
        n = sum(1 for y, m in sub if value(y, m) is not None)
        if n >= REGIME_FLOOR:
            e = scan_effect(by_scan(sub, value))
            out[g] = {"n_pairs": n, "mean": e["mean"], "ci95": e["ci95"], "n_scans": e["n_scans"], "powered": True}
        else:
            out[g] = {"n_pairs": n, "powered": False}
    return out


def diff(y, m):
    return None if y["_net"] is None or m["_net"] is None else y["_net"] - m["_net"]


def imputed(fill):
    def f(y, m):
        vals = []
        for s in (y, m):
            if s["_status"] == "labelled" and s["_net"] is not None:
                vals.append(s["_net"])
            elif s["_status"] in DROPPED:
                vals.append(fill)
            else:
                return None
        return vals[0] - vals[1]
    return f


def section7(eff, share_worse, lo, reg):
    c = collections.OrderedDict()
    c["1 scan mean <= -10 and CI excludes 0"] = bool(eff and eff["mean"] <= -10 and eff["ci95"] and eff["ci95"][1] < 0)
    c["2 young worse in >= 66% of pairs"] = share_worse is not None and share_worse >= 66.0
    c["3 direction holds leaving out any one scan"] = bool(lo and lo["holds"] and lo["max"] < 0)
    powered = {g: r for g, r in reg.items() if r["powered"]}
    c["4 direction holds in every regime with >= 10 pairs"] = bool(powered) and all(r["mean"] < 0 for r in powered.values())
    return c


def build(data, protocol="eval-2", cap_scope="scan", ratio=(0.5, 2.0), control=False):
    S, first = load(data, protocol)
    raw = match(first, ratio=ratio, cap_scope=cap_scope)
    matched = [(y, m) for y, m, _ in raw if m]
    comp = [(y, m) for y, m in matched if diff(y, m) is not None]
    young = [s for s in first if s["_group"] == "young"]
    mature = [s for s in first if s["_group"] == "mature"]
    eff = scan_effect(by_scan(comp, diff))
    diffs = [diff(y, m) for y, m in comp]
    share = round(100 * sum(d < 0 for d in diffs) / len(diffs), 1) if diffs else None
    lo = loso(eff["_scan_means"]) if eff else None
    reg = regimes(comp, diff)
    s7 = section7(eff, share, lo, reg)
    sample_ok = len(comp) >= E2.MILESTONE_PAIRS and (eff or {}).get("n_scans", 0) >= E2.MILESTONE_SCANS
    drop = {}
    for g, grp in (("young", young), ("mature", mature)):
        c = collections.Counter(s["_status"] for s in grp)
        drop[g] = {"unknown": c.get("unknown", 0), "unreliable": c.get("unreliable", 0), "n": len(grp),
                   "rate_pct": round(100 * (c.get("unknown", 0) + c.get("unreliable", 0)) / max(1, len(grp)), 1)}
    sens = {}
    for name, fill in (("dropped = -100", -100.0), ("dropped = 0", 0.0)):
        e = scan_effect(by_scan(matched, imputed(fill)))
        sens[name] = {k: v for k, v in e.items() if not k.startswith("_")} if e else None
    funnel = {"young": len(young), "matched": len(matched),
              "match_rate_pct": round(100 * len(matched) / max(1, len(young)), 1), "complete": len(comp),
              "baseline": FUNNEL_BASELINE}
    mints = collections.Counter(m["mint"] for _, m in matched)
    res = {"protocol": protocol, "cap_scope": cap_scope, "ratio": list(ratio), "funnel": funnel,
           "distinct_mints": {"young": len({s['mint'] for s in young}), "mature": len({s['mint'] for s in mature}),
                              "mature_rows": len(mature)},
           "top_comparator_mints": [(m, k) for m, k in sorted(mints.items(), key=lambda x: (-x[1], x[0]))[:5]],
           "effect": {k: v for k, v in (eff or {}).items() if not k.startswith("_")},
           "pairs_young_worse_pct": share, "loso": lo, "regimes": reg, "section7": s7, "sample_milestone": sample_ok,
           "drop_rates": drop, "drop_sensitivity": sens, "selection": selection_decomposition(first)}
    if sample_ok and all(s7.values()):
        res["status"] = "REVIEW MILESTONE REACHED: all four section-7 conditions pass"
    elif sample_ok:
        res["status"] = ("SAMPLE MILESTONE MET, section 7 NOT fully met: " +
                         ", ".join(k for k, v in s7.items() if not v))
    else:
        res["status"] = f"collecting: {len(comp)}/{E2.MILESTONE_PAIRS} pairs"
    if control:
        log = control_arm(first, raw, ratio=ratio)
        res["control"] = control_report(log, comp)
    return res, first, raw, comp


def control_report(log, comp):
    ctl = {y["sighting_id"]: c for y, c in log}
    yr = [(y, ctl[y["sighting_id"]]) for y, _ in log if ctl.get(y["sighting_id"])]
    yc = [(y, c) for y, c in yr if diff(y, c) is not None]
    mc = [(m, ctl[y["sighting_id"]]) for y, m in comp if ctl.get(y["sighting_id"])]
    mc = [(m, c) for m, c in mc if diff(m, c) is not None and m["sighting_id"] != c["sighting_id"]]
    out = {"young_with_control": len(yr), "draws": [[y["sighting_id"], c["sighting_id"] if c else ""] for y, c in log]}
    for name, ps in (("young - random_mature", yc), ("selected_mature - random_mature", mc)):
        # group by the young token's scan (pairs share one scan by construction)
        e = scan_effect(by_scan(ps, diff))
        out[name] = {k: v for k, v in (e or {}).items() if not k.startswith("_")}
    return out


def render(r):
    e, f = r["effect"], r["funnel"]
    L = [f"# eval-3 instrument report ({r['protocol']} records, cap={r['cap_scope']}, ratio={r['ratio']})", "",
         f"**Status:** {r['status']}", "", "## Funnel (tracked metric)", "",
         f"- young {f['young']} -> matched {f['matched']} ({f['match_rate_pct']}%) -> complete pairs {f['complete']}"
         f"  | baseline: {f['baseline']['young']} -> {f['baseline']['matched']} ({f['baseline']['match_rate_pct']}%)"
         f" -> {f['baseline']['complete']}",
         f"- distinct mints: young {r['distinct_mints']['young']}, mature {r['distinct_mints']['mature']} "
         f"(from {r['distinct_mints']['mature_rows']} mature outcome rows)",
         f"- most-used comparator mints: {r['top_comparator_mints']}", "", "## Headline (young - mature, after costs, unit = scan)", ""]
    if e:
        L.append(f"- {e['mean']} points, 95% CI {e['ci95']}, {e['n_pairs']} pairs in {e['n_scans']} scans; "
                 f"scans negative {e['scans_negative']}/{e['n_scans']}; pairs young worse {r['pairs_young_worse_pct']}%")
    lo = r["loso"]
    if lo:
        L.append(f"- leave-one-scan-out: min {lo['min']} (drop {lo['argmin']}), max {lo['max']} (drop {lo['argmax']}); "
                 f"direction holds in all: {lo['holds']}")
    L += ["", "## Per regime (floor 10 pairs)", "", "| regime | pairs | scans | mean | 95% CI |", "|---|---|---|---|---|"]
    for g, x in r["regimes"].items():
        L.append(f"| {g} | {x['n_pairs']} | {x.get('n_scans', '')} | {x['mean'] if x['powered'] else 'underpowered'} | "
                 f"{x.get('ci95', '') if x['powered'] else ''} |")
    L += ["", "## Drop-rate sensitivity", ""]
    for g, d in r["drop_rates"].items():
        L.append(f"- {g}: {d['unknown']} unknown + {d['unreliable']} unreliable of {d['n']} = {d['rate_pct']}%")
    for k, v in r["drop_sensitivity"].items():
        L.append(f"- headline with {k}: {v['mean']} points, CI {v['ci95']}, {v['n_pairs']} pairs / {v['n_scans']} scans")
    sd = r["selection"]
    L += ["", "## Selection decomposition (standing metric; aged tokens, one row per mint, 60m net)", "",
          "| set | n | mean | median | hit % | big-loss % | scan CI |", "|---|---|---|---|---|---|---|"]
    for k in ("pool", "selected", "removed"):
        x = sd[k]
        L.append(f"| {k} | {x['n']} | {x.get('mean')} | {x.get('median')} | {x.get('hit_pct')} | {x.get('big_loss_pct')} | {x.get('scan_ci95')} |")
    L.append(f"- selected - removed: {sd['selected_minus_removed']} points, 95% CI {sd['ci95']}")
    L += ["", "## Section 7 (all four required for the review string)", ""]
    L += [f"- [{'x' if v else ' '}] {k}" for k, v in r["section7"].items()]
    if "control" in r:
        c = r["control"]
        L += ["", "## Control arm (random token aged >= 3h, same scan and liquidity band, seed "
              f"{CONTROL_SEED})", "", f"- young tokens with a control draw: {c['young_with_control']}"]
        for k in ("young - random_mature", "selected_mature - random_mature"):
            x = c[k]
            L.append(f"- {k}: {x.get('mean')} points, CI {x.get('ci95')}, {x.get('n_pairs')} pairs / {x.get('n_scans')} scans")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--protocol", default="eval-2")
    ap.add_argument("--cap", choices=("scan", "global"), default="scan")
    ap.add_argument("--ratio", default="0.5,2")
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    ratio = tuple(float(x) for x in a.ratio.split(","))
    r = build(a.data, a.protocol, a.cap, ratio, a.control)[0]
    if a.control:                                   # the seeded draws are logged next to the report, not printed
        with open(os.path.join(a.data, "reports", "eval3_control_draws.csv"), "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["young_sighting_id", "control_sighting_id", "seed"])
            w.writerows([d + [CONTROL_SEED] for d in r["control"]["draws"]])
        r["control"]["draws"] = f"{len(r['control']['draws'])} draws logged to reports/eval3_control_draws.csv"
    sys.stdout.write(json.dumps(r, indent=1, sort_keys=True, default=str) + "\n" if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
