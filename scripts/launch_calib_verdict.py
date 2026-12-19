#!/usr/bin/env python3
"""Read the launch calibration (data_v15/launch_calib_v3.csv) under its pre-set stops. Read-only, offline.

    python3 scripts/launch_calib_verdict.py [--data data_v15]

Always prints counts. Prints values for a job ONLY when that job has reached its stop (launch_calib.STOP_N):
no medians are shown earlier, by design (owner rule, 19 Dec 2026: no peeking, no mid-run harness changes).
Also re-applies launch_calib.classify() to every row and fails (exit 2) if a stored `jobs` tag disagrees.

At the haircut stop it reports, as pinned on 19 Dec before any v3 value existed (FIRST_MINUTES_DRAFT.md):
  real median actual impact next to the model median; entry haircut = 75th percentile of the haircut-eligible
  actual impact (the real figure plus a margin), which replaces the blind 2x-model rule; the share of rows whose
  slippage tax exceeds 1.0 point.
"""
import argparse, csv, os, statistics as st, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import launch_calib as LC  # noqa: E402


def num(rows, k):
    return [float(r[k]) for r in rows if r.get(k) not in ("", None)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    a = ap.parse_args(argv)
    path = os.path.join(a.data, LC.OUT)
    if not os.path.exists(path):
        print(f"no {LC.OUT} yet")
        return 0
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    bad = [r["pool"] for r in rows if r.get("status") not in ("error", "no_route")
           and LC.classify(r)["jobs"] != r.get("jobs", "")]
    status = {}
    for r in rows:
        status[r["status"]] = status.get(r["status"], 0) + 1
    print(f"rows {len(rows)} by status {status}")
    elig = {j: [r for r in rows if j in (r.get("jobs") or "").split(";")] for j in LC.STOP_N}
    for j, stop in LC.STOP_N.items():
        print(f"{j}: {len(elig[j])} / {stop} eligible" + ("  -> STOP REACHED" if len(elig[j]) >= stop else "  (locked)"))
    if bad:
        print(f"INTEGRITY FAIL: stored jobs tag disagrees with the rules on {len(bad)} row(s): {bad[:5]}")
        return 2
    h = elig["haircut"]
    if len(h) >= LC.STOP_N["haircut"]:
        act, mod = num(h, "actual_impact_pct"), num(h, "model_impact_pct")
        q = st.quantiles(act, n=4, method="inclusive")
        mat = [int(r["tax_material"]) for r in h if r.get("tax_material") not in ("", None)]
        print(f"HAIRCUT (n={len(h)}): real median {st.median(act):.3f}% vs model median "
              f"{(st.median(mod) if mod else float('nan')):.3f}% | entry haircut = p75 real = {q[2]:.3f}% | "
              f"slippage tax > {LC.TAX_MATERIAL_PTS} pt in {sum(mat)}/{len(mat)} rows")
    fo = elig["formula"]
    if len(fo) >= LC.STOP_N["formula"]:
        tax = num(fo, "slippage_tax_pct")
        print(f"FORMULA (n={len(fo)}): slippage tax (actual - model) median {st.median(tax):.3f} pt, "
              f"IQR {st.quantiles(tax, n=4, method='inclusive')[0]:.3f} to {st.quantiles(tax, n=4, method='inclusive')[2]:.3f}")
    ex = elig["exit"]
    if len(ex) >= LC.STOP_N["exit"]:
        e = num(ex, "exit_cost_pct")
        print(f"EXIT (n={len(ex)}): exit cost median {st.median(e):.3f}% (calibration allowed: n >= {LC.STOP_N['exit']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
