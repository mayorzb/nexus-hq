# eval-3 research: verdict and handoff (4 Dec 2026)

Branch `eval3-research`, local and unpushed. Paper only. eval-2 files, the live scanner (`nexus_v15.py`,
`concept_scorer_v1_4.py`) and the workflows are byte-for-byte unchanged (`git diff 23a3588 -- PROTOCOL_EVAL2.md
nexus_eval.py nexus_v15.py concept_scorer_v1_4.py .github` is empty).

## Verdict: NO EDGE (on all evidence available today)

The success bar (EVAL3_BAR.md) was committed before any exit result was computed. Nothing comes close to it:

| Mature arm, one row per mint (n = 175) | net per trade | 95% CI |
|---|---|---|
| current TP40/SL25 60m | -6.70 | (-10.14, -3.20) |
| best exit found: trailing 15%, 4h | -2.29 | (-8.79, 6.68) |
| same, 2x cost | -5.02 | (-11.48, 3.99) |
| same, 6 unresolved arms imputed -100 | -5.20 | (-12.17, 3.95) |
| same, optimistic fills (entry at open, stop at line) | +2.98 | (-4.05, 12.95) |

- The best of 9 tested exits still has a negative point estimate under the protocol's fills. Even the optimistic fill
  bound has an interval that includes 0, and it is the best of 9, so it is inflated by selection.
- Selection does nothing measurable: selected mature -7.77 vs all aged liquid tokens -7.79 vs tokens the rules removed
  -7.88 (60m, one row per mint). The rules remove only 29 of 755 aged liquid tokens.
- The score has no signal where it matters: Spearman rho = -0.04 among mature tokens. It does separate young tokens
  (rho 0.30), but every young decile loses money.
- eval-3 floor (300 pairs under PROTOCOL_EVAL3.md) is not met: 0 eval-3 pairs exist. So WORKS was not reachable
  today in any case. The retrospective numbers say what eval-3 should test, not whether it would pass.

What stands: the age rule result. Young is worse than mature under every exit tested (-25 to -72 points, every CI
excludes 0, every leave-one-scan-out holds), with the per-mint cap (-27.41 vs -27.44) and with a wider liquidity band.

### Two most promising restarts
1. **Deep-check passers only.** The 13 mature mints that reached CANDIDATE (passed the on-chain safety checks) averaged
   -0.12 at 60m (CI -5.2 to +6.6), the only subgroup near break-even. That is 13 tokens: a lead, not a result. Cheapest
   next step: collect eval-3 with the trailing exit and report CANDIDATE-only as a pre-registered subgroup.
2. **Measure the right tail you actually want.** The project goal is tokens that triple within 4h, but every arm here
   is capped or stopped early. Holding 4h with no stop had the highest mature hit rate of the uncapped exits (29.3%,
   one row per mint) and the widest interval (-13.1 to +10.1). The tail can only be measured with candles past 4.2h: extend `fetch_candles` to a second 24h fetch
   (needs Stephen's approval, since it changes collection) and test the trailing exit over 24h.

### Kill list: assumptions most likely to be wrong, cheapest test each
1. **Fills.** Entry at the candle HIGH and stops at the candle LOW are both worst case. The bracket test moves the best
   exit by 5.3 points (-2.29 to +2.98). Cheapest test: compare 20 paper fills against Jupiter quotes taken at the same
   minute. One evening of logging.
2. **Costs.** `rt_cost_pct` averages about 2.9% for $50. At 2x cost every exit loses about 3 points more. Cheapest test:
   the scanner already requests Jupiter sell quotes for deep checks; log the quote's loss next to `rt_cost_pct` for
   every candidate.
3. **Candles are tradeable prices on the pinned pool.** GeckoTerminal minute candles on thin pools can print trades
   you could not have joined. Cheapest test: for 20 labelled trades, check the candle high/low against on-chain swaps in
   the same minute (Helius RPC is already configured).

## What was found along the way
- **Repeat-row bug (eval-2 instrument):** the 17 long-lived CANDIDATE tokens get a new outcome row at every sighting.
  That is 512 extra rows (CATE x251, TROLL x92, swordcat x49). The eval-2 funnel calls 2,523 rows "unique tokens", but
  there are 2,011 mints. The per-scan cap cannot see this because each repeat has a new sighting_id. Fixed in eval-3
  (cap per mint, one outcome per mint). It barely moves the age-rule result.
- **24h exits cannot be computed:** `fetch_candles` asks for 300 minutes ending at t0 + 252 min.
- **The brief's low-liquidity hypothesis is reversed:** matched young tokens are MORE liquid than young overall (median
  $30k vs $26k), and costs differ by about 0.1 point. The funnel's real bottleneck is mature supply: 215 mints in 514 scans.
- **Cadence is hourly by design** (5 hourly scans per session, daily cap). It was left alone. The 27 Nov to 4 Dec gap
  matches the review pause. The heartbeat check (proposed workflow, inactive) has a PAUSED switch. Run at 19:50 today,
  it reports 5.4h since the last scan (14:27).
- **Silent excepts:** `concept_scorer_v1_4.market_weather` swallows Binance/CoinGecko errors with `except Exception:
  pass` (3 places). Total failure already becomes regime UNKNOWN, never a fake NEUTRAL. A partial failure averages fewer
  coins without saying so. The file is the frozen baseline, so it was not edited. Proposed fix: return the errors with
  the regime and write them to `scans.csv:errors`.
- **Candles in git:** 32 MB, 531 files, pack 35 MB. Proposed retention: keep the files behind eval-2/eval-3 labels,
  gzip-tar each finished month into a GitHub Release asset, and stop adding them to the default branch. Nothing was
  deleted.

## Files touched (all new unless marked)
- `nexus_eval3.py`: eval-3 instrument (LOSO, regimes with floor 10, drop sensitivity, milestone gating, regex
  group_of, duplicate-label assert, funnel metric, per-mint cap, control arm, protocol SHA pin)
- `exit_lab.py`: exit replay. Current policy reproduces 322/322 recorded arms exactly.
- `test_eval3.py`: 13 tests (protocol pins, reproduction of eval-2, determinism of all three reports, duplicate
  labels, section-7 gating, per-mint cap, heartbeat)
- `PROTOCOL_EVAL3.md` (draft for sign-off; SHA pinned), `EVAL3_BAR.md`, `EVAL3_HANDOFF.md`
- `scripts/`: heartbeat_check.py, eval3_band.py, eval3_score_deciles.py, eval3_selection_check.py,
  eval3_regime_coverage.py, eval3_fill_bracket.py, exit_lab_distinct.py
- `docs/proposed/nexus-heartbeat.yml` (inactive: outside .github/workflows)
- `data_v15/reports/`: eval3_*, exit_lab_*, funnel_metric.json
- `.gitignore` (modified: `__pycache__/`)

## Tests
`python3 -m unittest test_nexus_v15 test_eval2 test_eval3` -> 111 tests, OK.

## Known limitations
- Retrospective and exploratory: the exit was chosen on the same records it is reported on (9 variants, plus 2 band
  widths). Treat the trailing-exit number as a hypothesis for eval-3.
- The per-mint stats use each mint's first LABELLED mature sighting. A mint whose first sighting was unknown
  contributes a later one.
- Only the score total is stored, not its components, so narrative/meme cannot be tested one by one. Proposed: log the
  five components per sighting.
- Control arm: 96% of the random population is the selected population, so selected-vs-random is nearly empty
  (5-6 pairs). The selection check (what the rules remove) replaces it.

## Riskiest thing to check first
**The fill convention, because it alone decides the sign of the best exit.** With protocol fills (entry at the candle
high, stop at the low) trailing-15%-4h is -2.29. With fills at the open and the stop line it is +2.98. Every other
assumption tested moves it by less: 2x cost -2.7, imputing unresolved arms -2.9, candle merge order 0.00. Check that
20 real fills land nearer the open than the high before anyone reads the optimistic number as a reason to go live.

Already checked: GeckoTerminal revises candles between fetches (500 of 78,969 overlapping minutes differ, one by 91%).
Replaying with first-fetch-wins instead of later-fetch-wins changes no result by more than 0.01, and still reproduces
322/322 recorded labels (`scripts/eval3_fetch_order.py`).
