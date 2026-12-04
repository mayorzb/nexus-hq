# Paper evaluation eval-4: protocol (DRAFT for owner sign-off)

PAPER ONLY. SHA-256 pinned in `nexus_eval3.PROTOCOL4_SHA256`; `test_eval3` fails if one byte changes.
eval-2 and eval-3 records are immutable. eval-4 counts only sightings made after the owner signs this file and the
collection changes (24h candle queue, deep_results.csv, score_inputs.csv) are live. Exactly four arms; nothing else
is computed on eval-4 records.

## 0. Settled, not re-tested
- Age rule 3h (kept). ATR stops (dropped). Concept score: CUT (PREREG_EVAL4.md Phase 1); not used in any arm.
- Exit rule frozen: trailing stop, 15% give-back from the running peak, stop filled at the candle LOW, a 90% fall
  = -100, no take-profit. Entry: HIGH of the first 1-minute candle at or after t0 + 2 min (within 5 min).
- Costs: `rt_cost_pct` (fees + $50 impact + 1.0% buffer), floor -100%. Every result also at 2x cost.

## 1. Outcome
- **Primary: trailing-15% exit over a 24h window** (t0 + 2 min to t0 + 1,442 min), from candles24 files.
  The window end needs a candle within 16 min, else `unknown`.
- Continuity: the same exit over 4h, from the same files, reported beside it.
- Unit of analysis = one MINT (its first eligible sighting in eval-4). Scan-level means, 2,000 bootstrap draws over
  scans, seed 7. Dropped outcomes (unknown, partial before the exit, empty, untestable) counted per arm and imputed
  as -100 and as 0 in a sensitivity line.

## 2. Candidate tiers (fixed before collection)
- **Tier A:** decision = CANDIDATE (every cheap rule and every deep check passed, nothing unknown).
- **Tier B:** deep-checked; no own cheap fail (the age rule and the regime abstain are not counted here); exactly ONE
  deep fail or unknown in deep_results.csv. ("Passed every deep check but one.")
- Note: in RED and DEEP_RED the regime abstain blocks CANDIDATE, so Tier A exists only in GREEN and NEUTRAL scans.
  Tier B in RED/DEEP_RED is read from deep_results.csv.

## 3. The four arms
1. **Candidates vs random aged liquid (primary).** Each Tier A/B mint vs 2 controls drawn from rows in the same scan
   with label_this = 1, age >= 3h, liquidity 0.5-2x, any decision, without replacement, each control mint used at most
   2 times overall, `random.Random(13)`, every draw logged. Reported for Tier A, Tier B and A+B.
2. **GREEN vs all regimes.** Aged liquid mints first seen in GREEN scans vs all aged liquid mints.
3. **Full-population baseline.** All aged liquid mints, 24h vs 4h window, so the horizon change is measured alone.
4. **DEEP_RED exclusion (sub-analysis only).** Arm 3 with DEEP_RED scans removed vs included. Not a live rule this cycle.

## 4. Milestone and funnel
- **Milestone:** 300 complete candidate-control sets (A+B), of which at least 100 are Tier A. Not lowered.
- **Primary funnel metric:** new Tier A and Tier B mints per scan. If A+B stays under 3.0 per scan, the report says the
  arm is too thin. Baseline from eval-2 records: 0.035 (A) + 0.084 (B) = 0.12 per scan, 0 in RED/DEEP_RED.
  At that rate the Tier A floor takes about 118 days.

## 5. Verdict (arm 1, A+B), defined before any eval-4 data
"WORKS" requires all of:
1. net expectancy > 0, 95% CI excluding 0;
2. >= 300 complete sets, >= 100 Tier A;
3. 24h window;
4. > 0 in >= 2 regimes with >= 10 sets each (in practice GREEN and NEUTRAL, see section 2);
5. every leave-one-scan-out mean > 0;
6. > 0 at 2x cost.
"MARGINAL": point estimate > 0 but any of 1, 4, 5, 6 fails (stated which). "NO EDGE": point estimate <= 0.
