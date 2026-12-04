# Paper evaluation eval-5 (supersedes eval-4). PAPER ONLY.

SHA-256 pinned in `nexus_eval3.PROTOCOL5_SHA256`; `test_eval3` fails if one byte changes. Pinned before any eval-5
collection. eval-2/3/4 records are immutable. **eval-5 records** = sightings from scans whose `code_commit` contains
this file. Selection rules (v1.5.3) do not change during eval-5.

## 1. Primary arm: all aged liquid, 24h
- **Unit:** one mint = its first sighting with known liquidity >= $15,000, a pinned pool and age >= 3h
  (`candles24.aged_first`), whatever its decision or label_this.
- **Regimes:** GREEN and NEUTRAL scans only. RED and DEEP_RED are excluded by observation: in eval-2 records, 0 Tier A
  or Tier B candidates appeared in 183 RED/DEEP_RED scans (136 + 47), because the regime abstain blocks them. Their
  aged mints are still archived and reported, never scored in the primary arm.
- **Exit (frozen):** entry = HIGH of the first 1-minute candle at or after t0 + 2 min (within 5 min). Trailing stop with
  15% give-back from the running peak, filled at the candle LOW. A 90% fall = -100. No take-profit. 24h window
  (t0 + 2 min to t0 + 1,442 min) from `candles24/`; the end needs a candle within 16 min, else `unknown`.
- **Costs:** net = max(-100, gross - rt_cost_pct) (fees + $50 impact + 1.0% buffer); also reported at 2x cost.

## 2. Secondary arm: Tier A+B (no floor)
Tier A = CANDIDATE. Tier B = deep-checked, no own cheap fail, exactly one deep fail or unknown (`deep_results.csv`).
Same unit, regimes, exit and costs. Reported beside the primary arm, never a gate.

## 3. Fill log (per signal)
For every primary-arm signal, `fill_log.py` records Jupiter $50 buy and sell quotes no earlier than t0 + 2 min
(`fill_log.csv`). Report: median and IQR of (paper fill - quote) / quote, the same-minute version, and quoted vs
modelled round-trip cost. If the median |divergence| exceeds 2 points, the quote fill becomes the primary convention
and the candle-high fill the sensitivity line (PREREG_EVAL4.md, eval-5 section).

## 4. Milestone
**300 complete outcomes** (mints with a scored 24h outcome) in the primary arm. Revised once, after 7 days of eval-5
collection, from the measured count of new distinct aged mints per day. The revision sets the expected review date and
reports any shortfall; it cannot take the floor below 300, because section 5 requires 300.

## 5. Verdict (section 7, unchanged)
"WORKS" requires all of: net expectancy > 0 with the 95% CI (2,000 scan-bootstrap draws, seed 7) excluding 0;
>= 300 complete outcomes; 24h window; > 0 in >= 2 regimes with >= 10 outcomes each (here GREEN and NEUTRAL); every
leave-one-scan-out mean > 0; > 0 at 2x cost. "MARGINAL": point estimate > 0, but at least one of the CI, regime,
leave-one-out or 2x-cost conditions fails (named). "NO EDGE": point estimate <= 0.

## 6. Stop rules (operations)
Collection pauses (`data_v15/PAUSED`) and is reported if: a burst of non-200 responses from any API (5 or more in one
session); or the 24h queue (due, not final) grows across two sessions in a row.
