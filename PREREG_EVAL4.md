# eval-4 pre-registrations (committed BEFORE each computation; later sections are appended, never edited)

## Phase 1: score layer (legacy_score), registered before any quintile was computed
- Population: mature group (age >= 3h, no own failed rule), one row per mint = its first sighting with a labelled 60m
  outcome and a non-blank legacy_score. eval-2 records. Expected n ~ 174.
- Outcome: recorded 60m net % (labels.csv, TP40/SL25/60m, protocol costs). No other outcome, group or horizon is looked at.
- Buckets: quintiles of legacy_score; rows sorted by (score, sighting_id), split into 5 equal-count buckets.
- Monotonic = Q1 < Q2 < Q3 < Q4 < Q5 (strict, on bucket means).
- Separation = (mean Q5 - mean Q1) >= 5 points AND its 95% bootstrap CI lower bound > 0
  (2,000 draws, seed 7, tokens resampled within Q1 and within Q5 independently).
- Decision (as briefed): NOT monotonic AND NOT separation -> CUT. Otherwise -> RE-WEIGHT from the quintile means.
- What CUT means here: the score's five components are not stored per sighting (only the total), so the records cannot
  show which feature separates. CUT therefore = the score is removed from every eval-4 decision and report, the
  length proxies (narrative = description length, meme = name/symbol length) are deleted from the eval-4 path, and the
  five components are logged per sighting from eval-4 on so a feature-level test is possible later. Final for eval-4.

## Phase 2: rebuilt control arm, registered before any control draw was computed
- Matching for the selected arm: eval-3 matching with the GLOBAL per-mint cap (2 uses), ratio 0.5-2x.
- Control pool, per young token: every row in the SAME scan with label_this = 1, age >= 3h and liquidity 0.5-2x the young
  token's, ANY decision (selected tokens included). A control mint is used at most 2 times across the whole window.
- Draw: 2 controls per young token, without replacement, `random.Random(13)` over the sighting_id-sorted pool, young
  tokens processed in (scan_id, sighting_id) order. Every draw logged to data_v15/reports/eval4_control_draws.csv.
- Outcome: recorded 60m net (both sides labelled). Unit = scan; 2,000 bootstrap draws over scans, seed 7.
- P1 (paired, token level): young net - mean of its labelled controls.
- P2 (paired, token level): selected mature net - mean of the same young token's labelled controls, excluding any
  control that is the selected mint itself. If P2 has fewer than 30 pairs it is reported as underpowered and U1 leads.
- U1 (unpaired, one row per mint = first labelled aged sighting): selected (mature group) vs removed (aged, failed an own
  rule) vs whole aged pool: n, mean, median, hit %, big-loss %; selected - removed with a token bootstrap CI (seed 7).
- The removed-vs-selected decomposition (U1) becomes a standing section of the eval-3/eval-4 report.
- Not computed now: anything about CANDIDATE vs control (reserved as eval-4 arm 1, prospective, 24h).

## eval-5 (supersedes eval-4): supply first. Registered BEFORE any feed probe has run.
- Population definition (unchanged): Solana mint, best pair >= $15k liquidity, pair age >= 3h at first sighting.
- **Feed admission rule.** A feed enters the eval-5 protocol only if ALL hold on a measured 10-minute probe
  (feed_probe.py, all feeds polled together once a minute):
  1. HTTP 200 on at least 9 of 10 polls, with no paid key (or a key the project already holds);
  2. flow_per_hour >= 1.0 (eligible mints first seen AFTER the first poll, scaled to an hour);
  3. eligible_new_vs_current >= 1 (adds mints the three current feeds did not return).
  A feed that fails any one stays out. No feed enters on documentation, expectation or stock (first-poll backlog).
- **Milestone from supply, not wish.** Reachable days = 300 / (measured flow per day of the admitted union,
  de-duplicated across feeds). The eval-5 milestone is fixed from that number before eval-5 collection starts, and a
  10-minute probe is treated as a rough rate: the protocol re-probes at 3 different UTC times in its first week and
  reports the drift; the milestone is not lowered if the drift is unfavourable.
- **Fill test** (fill_test.py, prospective, quotes only): reported as measured; it decides which fill convention eval-5
  uses only if the median |entry divergence| exceeds 2 points, in which case the Jupiter-quote fill becomes the
  primary convention and the candle-high fill the sensitivity line.

## eval-5 addendum (7 Dec 2026), registered BEFORE pool_state.csv holds any data: LP-flow measure, REPORT-ONLY
- Measure: for constant-product pools (dex_id in pumpswap, raydium (AMM v4), raydium-cpmm, meteora DAMM v1/v2; the list
  is fixed from the first week's observed dex_ids before any outcome is joined), k = liq_base x liq_quote from
  pool_state.csv, using only rows whose pair_address equals the sighting's pinned pool. LP pull = dlog k <= -0.10 between
  a reading 20-90 min before the mint's first aged sighting and that sighting. Concentrated-liquidity pools are excluded
  and counted, never modelled.
- Rejected before use (Edge Hunter cycle 4b): USD-liquidity residuals with a fixed slope (0.795 flags 58.6% of >= +30%
  pumps as pulls; 0.5 flags 34.7% of >= -30% dumps).
- Outcome and comparison: big-loss rate (net <= -20, primary 24h trail-15% exit) for pull vs no-pull, ONLY among
  primary-arm mints that have a qualifying earlier reading. Reported with its coverage share. Never a gate, never a
  live rule in eval-5. Decision point: 600 primary-arm mints, not 300.

## eval-5 addendum 2 (7 Dec 2026, 20:05 UTC): feeds admitted, registered BEFORE any Jupiter-sourced sighting exists
- Admitted on the owner's 10-minute probe (7 Dec ~19:50 UTC) under the admission rule: Jupiter Top Traded 1h (8 eligible
  mints first seen after poll 1 -> ~53/h) and Jupiter Top Organic 1h (4 -> ~27/h); both Solana-only. Raydium Top Volume
  rejected (flow 0). The http criterion (200 on >= 9 of 10 polls) is checked from feed_status.csv over the first 10
  scans; a feed that fails it is removed and that removal reported.
- Boundary: sightings whose source starts with "jup_" are the new feeds. Every eval-5 report shows the primary arm
  (a) existing feeds only, (b) all feeds, (c) Jupiter-sourced only, plus the code_commit boundary. The verdict is
  computed on (b); (a) is shown so the feed change cannot hide a change in results.
- Jupiter-sourced tokens get no short-horizon (5-240 min) labels (they are scored from the 24h archive) and take deep
  checks only after existing-feed tokens (so Tier A/B coverage of existing feeds is unchanged). Fill log capped at 20
  signals per scan by a seeded sample (seed = scan_id).
- Milestone: still revised once from measured supply; the extra supply is measured from feed_status.csv and sightings,
  not from the probe's per-hour figure (which is top-list churn).
- Ops for the one-off stock intake: 24h queue capacity raised from 60 to 90 sightings per session; heartbeat gap from 75
  to 90 min to match the longer queue step. The stop rule (queue grows across two sessions in a row -> pause and report)
  is NOT changed; if the intake trips it, collection pauses and the report says so.

## eval-5 addendum 3 (14 Dec 2026, ~09:00 UTC), registered BEFORE any of these numbers is computed
Owner brief of 14 Dec. All results below are INTERIM and DESCRIPTIVE on eval-5 records; the eval-5 verdict (protocol
section 5, 300 complete outcomes, trail-15% 24h) is unchanged and is not moved by anything here.
- Data: candles24 manifest joined to the release blobs (`eval5_score.py`). Unit = one MINT (first liquid aged sighting,
  `candles24.aged_first`); scan-clustered bootstrap (2,000 draws, seed 7). Split: eval-5 records (code containing
  PROTOCOL_EVAL5.md, first scan 2026-12-04 23:00) are the primary set; pre-eval-5 windows are context only.
  Feed views per addendum 2: existing feeds / all / Jupiter only.
- Path metrics per mint (24h from entry = HIGH of first candle >= t0+2 min): peak/entry (max HIGH), time to 2x/3x/5x
  (first candle HIGH >= k x entry; also first CLOSE >= 2x), max adverse excursion (min LOW/entry - 1), max drawdown from
  the running peak. Reported as distributions (quantiles, share reaching 2x/3x/5x/10x), not only means.
- Exit arms (3, fixed now): (S) scalp control TP40/SL25 60m; (T) trail-15% 24h (settled primary); (M) multiple arm:
  sell 1/3 at +100%, 1/3 at +200%, 1/3 at +400% (barriers hit by candle HIGH, filled at the barrier), stop -50% on the
  remaining position (candle LOW, filled at LOW), remainder closed at the 24h close; same rug and cost rules.
- jump_up and other price_problem codes: a FLAG, not a reject. Every arm reported on all mints and with flagged mints
  excluded.
- Chase filter (1 threshold, fixed now): exclude mints with ch_h1 > +100% at the sighting. Reported: excluded vs kept,
  per arm.
- Power: sigma of mint-level net (arm T) measured; required n for a +5-point mean at 80% power (two-sided 5%) published;
  and for the paired design (Tier A/B candidate minus mean of matched same-scan aged controls) from the measured sigma
  of differences.
- Regime block (population level): the same metrics and arms for RED+DEEP_RED aged mints vs GREEN+NEUTRAL. Candidate
  level needs shadow deep checks in RED/DEEP_RED (live change below): tokens whose ONLY cheap fail is the regime abstain
  get deep-checked (within the existing 8-per-scan budget, after non-regime tokens) and logged as would-be Tier A/B;
  their decision stays REJECT.
- Fill test (kill-list 1): from fill_log.csv x candles24, quote vs the quote-minute candle's open/high/close and vs the
  protocol entry candle (first >= t0+2 min); plus VWAP of the quote minute from GeckoTerminal trades for the next 20
  signals (live change). Primary statistic: median (candle HIGH - quote)/quote in the quote minute.
Variants added by this addendum: 1 (arm M) + 1 (chase) = 2. Running total 27.

## eval-5 addendum 4 (14 Dec 2026, ~12:30 UTC), registered BEFORE computing: wide fixed stop, EXPLORATORY
Owner brief of 14 Dec 12:24. The one untested cell of the exit grid: fixed stop -80% and -90%, no take-profit, hold to
the 24h window end (same entry, cost, rug and end-tolerance rules as arm T). Population: eval-5 GREEN+NEUTRAL,
EXISTING feeds only (n ~ 60-72), the same data snapshot as eval5_interim_2026-12-14.md. Reported with the scan CI and
labelled exploratory. Decision fixed now: if the -80% arm's scan-weighted mean does not beat arm T on that feed
(-10.93), the stop question is closed. Note: the protocol rug rule scores any LOW <= 10% of entry as -100, so the -90%
stop coincides with the rug rule. Variants: +2. Running total 29.
