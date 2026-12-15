#!/usr/bin/env python3
"""Front B phase 1, steps 2-3: UNVERIFIED taxonomy and pass rate by age band.

Read-only, offline, standard library only. Reads data_v15/deep_results.csv (and data_v15/sightings.csv for the age of
rows written before the age_band column existed). Writes data_v15/reports/unverified_taxonomy.txt and prints the same.

Definitions
  age band     young < 3h, mature 3-24h, old >= 24h; 'unknown' when the sighting has no age.
               Taken from deep_results.age_band when present, else from sightings.age_h (same thresholds).
  fragment     one ';'-separated entry of deep_results.unknowns. Every fragment is counted (a row can hold several).
  cause        onchain_rpc | rugcheck | sell_quote | holders_unreadable | pool_check | other
  count        fragments of that cause in the band
  share        count / all fragments in the band
  rows_with    deep_results rows in the band holding at least one fragment of that cause
  n            deep_results rows in the band
  pass         n_fails == 0 and n_unknown == 0
  unverified   n_unknown > 0 and n_fails == 0
"""
import csv
import os
import sys
from collections import Counter, defaultdict

DATA = os.environ.get("NEXUS_DATA_DIR", "data_v15")
OUT = os.path.join(DATA, "reports", "unverified_taxonomy.txt")
BANDS = ("young", "mature", "old", "unknown")
CAUSES = ("onchain_rpc", "rugcheck", "sell_quote", "holders_unreadable", "pool_check", "other")
SMALL_N = 30


def band_of(age_h):
    try:
        a = float(age_h)
    except (TypeError, ValueError):
        return "unknown"
    return "young" if a < 3.0 else "mature" if a < 24.0 else "old"


def cause_of(fragment):
    f = fragment.strip().lower()
    if f.startswith("on-chain check failed"):
        return "onchain_rpc"
    if f.startswith("rugcheck failed"):
        return "rugcheck"
    if f.startswith(("sell quote", "no sell quote")):
        return "sell_quote"
    if f.startswith("holder concentration"):
        return "holders_unreadable"
    if f.startswith("pool check failed"):
        return "pool_check"
    return "other"


def load(name):
    p = os.path.join(DATA, name)
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh, restval=""))


def main():
    rows = load("deep_results.csv")
    ages = {s["sighting_id"]: s.get("age_h", "") for s in load("sightings.csv")}
    frag = defaultdict(Counter)          # band -> cause -> fragments
    rows_with = defaultdict(Counter)     # band -> cause -> rows
    n_band = Counter()
    passes, unver = Counter(), Counter()
    other_examples = Counter()
    total_frag = 0
    for r in rows:
        b = r.get("age_band") or band_of(ages.get(r["sighting_id"]))
        n_band[b] += 1
        frs = [f.strip() for f in (r.get("unknowns") or "").split(";") if f.strip()]
        total_frag += len(frs)
        seen = set()
        for f in frs:
            c = cause_of(f)
            frag[b][c] += 1
            seen.add(c)
            if c == "other":
                other_examples[f[:80]] += 1
        for c in seen:
            rows_with[b][c] += 1
        nf, nu = int(r["n_fails"] or 0), int(r["n_unknown"] or 0)
        passes[b] += nf == 0 and nu == 0
        unver[b] += nu > 0 and nf == 0

    sum_nu = sum(int(r["n_unknown"] or 0) for r in rows)
    out = []
    w = out.append
    w("Front B phase 1 - UNVERIFIED taxonomy and pass rate by age band (read-only, offline)")
    w(f"source: {DATA}/deep_results.csv  rows={len(rows)}  fragments={total_frag}  sum(n_unknown)={sum_nu}")
    w("definitions: see scripts/unverified_taxonomy.py docstring. share = count / fragments in band.")
    w("")
    w("RECONCILIATION")
    w(f"  rows by band: " + "  ".join(f"{b}={n_band[b]}" for b in BANDS) + f"  total={sum(n_band.values())}"
      f"  deep_results rows={len(rows)}  {'OK' if sum(n_band.values()) == len(rows) else 'MISMATCH'}")
    fsum = sum(sum(c.values()) for c in frag.values())
    w(f"  fragments by cause x band total={fsum}  parsed={total_frag}  sum(n_unknown)={sum_nu}  "
      f"{'OK' if fsum == total_frag == sum_nu else 'MISMATCH'}")
    w("")
    w("STEP 2 - fragments by cause x age band   cell = count (share of band fragments) [rows_with] n=rows in band")
    w(f"  {'cause':<19}" + "".join(f"{b:>30}" for b in BANDS) + f"{'all':>30}")
    allf = Counter()
    allr = Counter()
    for b in BANDS:
        allf.update(frag[b])
        allr.update(rows_with[b])
    for c in CAUSES:
        cells = []
        for b in BANDS + ("all",):
            fb, rb = (allf, allr) if b == "all" else (frag[b], rows_with[b])
            tot = sum(fb.values())
            nb = len(rows) if b == "all" else n_band[b]
            sh = f"{100 * fb[c] / tot:.1f}%" if tot else "-"
            cells.append(f"{fb[c]} ({sh}) [{rb[c]}] n={nb}")
        w(f"  {c:<19}" + "".join(f"{x:>30}" for x in cells))
    top = max(CAUSES, key=lambda c: allf[c])
    w("")
    w(f"  top cause: {top}  {allf[top]}/{sum(allf.values())} fragments "
      f"({100 * allf[top] / max(1, sum(allf.values())):.1f}%), in {allr[top]}/{len(rows)} rows")
    if other_examples:
        w("  'other' fragments: " + "; ".join(f"{k} x{v}" for k, v in other_examples.most_common(5)))
    w("")
    w(f"STEP 3 - pass and unverified rate by age band (flag: n < {SMALL_N})")
    w(f"  {'band':<9}{'n':>6}{'pass':>7}{'pass rate':>11}{'unverified':>12}{'unverified rate':>17}  flag")
    for b in BANDS + ("all",):
        n = len(rows) if b == "all" else n_band[b]
        p = sum(passes.values()) if b == "all" else passes[b]
        u = sum(unver.values()) if b == "all" else unver[b]
        pr = f"{100 * p / n:.1f}%" if n else "-"
        ur = f"{100 * u / n:.1f}%" if n else "-"
        w(f"  {b:<9}{n:>6}{p:>7}{pr:>11}{u:>12}{ur:>17}  {'n<30' if n < SMALL_N else ''}")
    text = "\n".join(out) + "\n"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        fh.write(text)
    sys.stdout.write(text)
    return 0 if sum(n_band.values()) == len(rows) and fsum == sum_nu else 1


if __name__ == "__main__":
    sys.exit(main())
