# Paper evaluation eval-3: protocol (DRAFT for owner sign-off)

PAPER ONLY. Its SHA-256 is pinned in `nexus_eval3.PROTOCOL3_SHA256`, and `test_eval3` fails if one byte changes.
eval-2 (PROTOCOL_EVAL2.md) is untouched and stays frozen. eval-3 starts only when the owner approves this file and the
collection changes below are deployed; records made before that date do not count toward any eval-3 threshold.

## 0. What eval-3 asks
- **Primary (does the strategy make money):** the net expectancy of the MATURE arm under the exit in section 2,
  after costs. Unit = scan.
- **Secondary (does the age rule still help):** young minus mature, as in eval-2, under the same exit.
- **Control (is selection doing anything):** selected mature minus a random token aged >= 3h (section 4).

## 1. Entry eligibility
- One outcome per MINT per evaluation: its first liquid sighting (known liquidity >= $15,000 and a pinned pool).
  Repeat CANDIDATE sightings of a mint keep their own label rows for monitoring, but are NOT used in any comparison.
  (eval-2 counted them: 726 mature rows came from 215 mints.)
- Groups as in eval-2, with the age rule matched by the regex `^younger than \d+(\.\d+)?h\b`.
- Selection rules (v1.5.3) do not change during eval-3.

## 2. Exit (chosen in exploratory Phase 1 on eval-2 records; 9 variants were tried before choosing it)
- **Entry:** unchanged from eval-2 (HIGH of the first 1-minute candle at or after sighting + 2 min, within 5 min).
- **Exit:** trailing stop with 15% give-back from the running peak (peak = highest candle high since entry, updated
  after each candle's checks; the initial stop is entry x 0.85). No take-profit. Window 240 minutes.
- Stop fills at the candle LOW. A fall of 90%+ below entry = rug, -100%. Otherwise: close of the last candle inside the
  window, which must trade within 16 minutes of the window end, else `unknown`.
- The ATR stop named in the brief is NOT used: in Phase 1 both ATR variants did worse than the flat stop
  (mature -7.7 and -8.9 vs -6.7 per pair) and 12% of arms had too few pre-entry candles to compute ATR.
- **Costs:** as eval-2 (`rt_cost_pct`: fees + $50 price impact + 1.0% buffer; floor -100%). Every result is also
  reported at 2x cost.
- **Candles:** the existing fetch already covers sighting + 252 min. Each 240-minute label must be attempted no
  earlier than its due time (t0 + 2 + 240 + 10 min).

## 3. Drops
- unknown / unreliable / pending / no-valid-entry counted per group. The headline is ALSO reported with every dropped
  outcome imputed as -100 and as 0.

## 4. Matching and control
- Same scan; liquidity ratio 0.5x-2x; nearest |log ratio|; order and ties as eval-2.
- **Reuse cap: a mature MINT is used at most 2 times across the whole evaluation window** (not per scan).
- **Control arm:** for every young token, one random token aged >= 3h from the same scan and band, drawn with
  `random.Random(11)` over the sighting_id-sorted candidates, every draw logged to `reports/eval3_control_draws.csv`.
  Note from eval-2 records: 96% of aged liquid tokens are in the mature group, so the control mostly measures what the
  rules REMOVE; this is reported as such.

## 5. Statistics
- Scan-level means, 2,000 bootstrap draws over scans, seed 7.
- Leave-one-scan-out min and max for every headline.
- Per regime with a hard floor of 10 complete pairs; smaller regimes are reported as underpowered, never merged.

## 6. Sample floor (fixed before collection; never lowered)
- **300 complete pairs** with both arms labelled under section 2. At the eval-2 rate after the per-mint cap
  (139 pairs in about 21 collection days), that is roughly 45 collection days.

## 7. Verdict rules (defined before any eval-3 data exists)
"WORKS" requires ALL of:
1. Mature net expectancy > 0 with the 95% interval excluding 0;
2. over >= 300 complete pairs;
3. direction (> 0) holding in >= 2 regimes with >= 10 pairs each;
4. every leave-one-scan-out mean > 0;
5. still > 0 at 2x cost.
"MARGINAL": point estimate > 0 but one or more of 1, 3, 4, 5 fails: the report states exactly which.
"NO EDGE": point estimate <= 0, or the interval excludes 0 on the negative side.
The review string is printed only when the floor is met and every condition is computed.
