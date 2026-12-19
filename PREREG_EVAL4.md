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

## eval-5 addendum 5 (16 Dec 2026, ~00:13 UTC; git time of merge 7e73b3d is authoritative), registered BEFORE the budget change ships
Secondary arm (Tier A/B) only. Primary arm aged_first and the section-5 verdict arithmetic are untouched.
DEEP_CHECKS_PER_RUN is in RULE_KEYS; rules_version changes with this commit and the new hash is recorded below.
Owner brief of 16 Dec 00:04 (Front B phase 2) with the 00:08 fixes. Written after the Front B phase 1 results were
reported (15 Dec 18:55); the inputs below were known when the rule was written.

Inputs at registration: T = holders_unreadable, S = 95.7% (1,462 / 1,527 unknown fragments). Pass / unverified by
band: old 27.7% / 31.9% (n = 1,608); young n = 0; mature n = 0. Per-coin deep time: 88 timed checks, median 29,979 ms,
upper quartile 30,037 ms. N = 11 scans with timing. H (Helius plan tier) unknown: treated as free tier.

1. Cause gate (before budget): T = sell_quote and S > 60% -> ship the two-stage split, then set B; T = onchain_rpc and
   S > 60% -> B stays 8 until RPC error rate < 20%; T = rugcheck and S > 60% -> B stays 8 until RugCheck 429 rate < 5%.
   At registration T = holders_unreadable, which matches no gate: no gate fires.
2. Budget: P = upper quartile of per-coin (deep_a_s + deep_b_s) x 1.2 (retry allowance). B = clamp(floor(300,000 / P),
   8, 32); free tier -> B <= 20; N < 20 -> P from the whole sample and B <= 12; re-evaluate B and the allocation at
   N = 50. At registration P = 36,045 ms -> B = 8. DEEP_CHECKS_PER_RUN stays 8.
3. Stratum allocation of B (largest remainder; ties mature, old, young): young n < 30 -> forced exploration young 25% /
   mature 50% / old 25% (2 / 4 / 2 at B = 8). Once young n >= 30 (re-evaluation): young pass < 1% -> mature + old 50 / 50;
   young pass >= mature pass -> 60 / 30 / 10; otherwise even. Mature and old slots are decision-affecting deep checks in
   the standard sort order within band. Young slots are EXPLORATION: coins whose only cheap fails are the 3h age rule
   (H1) and/or the regime abstain. H1 still rejects them (decision REJECT, never a candidate); results go to
   shadow_deep.csv with shadow_reason = young_explore. Unfilled slots go to the remaining standard order; the regime
   shadow checks get whatever budget is left, as before.
4. Governor: deep-check seconds in one scan (real + shadow + canary) > 600 -> B halved for the rest of the session
   (session = one workflow run, GITHUB_RUN_ID), budget_degraded = 1 in scans.csv.
5. Pass conditions, judged on the first 3 finished sessions on the new rules hash (scripts/front_b_check.py).
   Pre-change baselines (GREEN/NEUTRAL scans, 7-15 Dec):
   a. candidates per 100 gate-passers > 1.0 (pre-change 2.58, n = 17,658 gate-passers);
   b. mature-band candidates per 100 mature gate-passers >= pre-change value (0.00, n = 882; no mature coin was ever
      deep-checked before this addendum, so this condition cannot fail; recorded as is);
   c. median scan duration < 18 min (pre-change 7.52 min, n = 327 scans);
   d. deep_a unverified rate < 45%: deep_results rows with n_fails = 0 and at least one onchain_rpc / rugcheck /
      holders_unreadable fragment (pre-change 31.9%, n = 1,672). deep_b (sell_quote, pool_check) unverified is expected
      and excluded. This replaces the global "unverified < 50%" condition.
   A condition with no data in the 3 sessions is reported NOT JUDGEABLE; the owner decides (no automatic kill).
6. Kill: any pass condition failing at 3 sessions -> revert to the pre-addendum order (FRONT_B = False) and close
   Front B (a commit, owner approval).
7. API-failure kill (automatic): HTTP non-200 responses from Helius (the RPC host) plus RugCheck (api.rugcheck.xyz),
   summed over one session, >= 5 -> state.json front_b_closed, deep budget 8 in the pre-addendum order from the next
   scan, Telegram alert. Counted: every HTTP error status, including a 429 that is then retried. Not counted: JSON-RPC
   errors returned inside an HTTP 200 and timeouts (no status). On 7-15 Dec data this would have fired in 2 of 43
   six-scan blocks, both RugCheck outages (21 and 25 errors); the other 41 had 0 or 1.
8. Logging that ships alongside: deep_results.csv / shadow_deep.csv gain holder_reason (the holder-read failure reason
   string, redacted, 120 chars) and shadow_reason (regime | young_explore); scans.csv gains run_id, deep_budget,
   budget_degraded, front_b, non200_helius, non200_rugcheck.
9. Boundary: rules_version 1.5.3-e42f07 -> 1.5.3-ae6803 (FRONT_B, FRONT_B_SPLIT, FRONT_B_GOVERNOR_S, FRONT_B_API_KILL
   added to RULE_KEYS; with B unchanged at 8, DEEP_CHECKS_PER_RUN alone would not have moved the hash). Candidate rows
   with rules = 1.5.3-ae6803 are post-boundary. Code commit: recorded below when merged.
   Shipped: code merge 91bfb49 (PR #18, 16 Dec 2026), on top of this registration (merge 7e73b3d, PR #17).
Variants added by this addendum: 1 (stratified deep-check allocation, secondary arm). Running total 30.

## eval-5 addendum 6 (16 Dec 2026, ~18:11 UTC; git time of merge 3a6d041 is authoritative), registered BEFORE any trigger result is computed: entry triggers
Owner request of 16 Dec 18:06 / 18:09. Exploratory. Primary arm aged_first and the section-5 verdict are untouched.
Motivation (descriptive, already seen): candidate trades close mostly at the window end (81 of 84 at 60 min); gross is
about flat (60-min mean +0.06%, median -0.39%) and costs (median 2.26 points) make the net negative. The scanner has no
entry trigger: a token fires when it is on a feed and passes the gates. These arms test whether an entry trigger adds
gross edge above costs. Code: entry_trigger.py (tests: test_entry_trigger.py), committed before the run.

Archive limits, stated before computing: candles24 blobs hold [ts, open, high, low, close] per minute with NO volume,
from t0 - 15 min to t0 + 24h12m. GeckoTerminal writes a minute candle only when trades happened, so active minutes
(candles present) are the activity proxy. Every baseline trails from t0 - 15 min; a fixed pre-sighting lookback does not
exist in the archive.

1. Population: the eval5_score primary population (aged_first, eval-5 period, GREEN+NEUTRAL, blob present, entry
   exists), archive as of the run. One row per mint. Scan-clustered bootstrap, 2,000 draws, seed 7 (as eval-5).
2. Watch window: t0 + 60 min to t0 + 20 h (a 240-min hold fits inside the archive).
3. Arm BO (breakout): first minute in the window whose close is above the highest high of all candles from t0 - 15 min
   to the minute before.
4. Arm AS (activity surge, VOLUME PROXY, not volume): first minute m in the window with >= 12 active minutes in the last
   15, at least 2x the trailing average active minutes per 15 min over [t0 - 15 min, m - 15 min], and close(m) above
   the close at or before m - 15 min.
5. Entry: HIGH of the first candle at >= trigger + 2 min, within 5 min; else no trade. Exit: trailing 15% from the
   running high (candle LOW), rug rule (LOW <= 10% of entry -> -100), else the close at entry + 240 min (end tolerance
   16 min, else unscored). Cost: the sighting's rt_cost_pct. Net = max(-100, gross - cost).
6. Comparators (not variants): the same exit from the sighting entry (t0 + 2 min) on every mint, and on each arm's
   triggered mints only (separates timing from selection).
7. Decision per arm: EDGE CANDIDATE only if triggered n >= 60, scan-weighted mean net > 0 AND the 95% CI lower bound
   > 0; otherwise NO EDGE. An edge candidate goes to a forward paper test under a new addendum, never to capital.
8. Weekly cap (owner, 18:09): cannot be scored on the archive, which holds at most one aged window and one first
   candidate window per mint (no repeats). Registered FORWARD instead: candidate trades with t0 after this addendum's
   merge, one per mint per 7 days, 60-min label net as recorded by the scanner, judged at n >= 40 trades: EDGE
   CANDIDATE only if mean > 0 and the 95% bootstrap CI (by trade, 2,000 draws, seed 7) lower bound > 0, else NO EDGE.
   At the observed rate (43 such trades in about 40 days) this takes weeks. The -1.24% seen on 16 Dec is in-sample and
   is not evidence for or against this arm.
Variants added by this addendum: 2 (BO, AS) + 1 (weekly cap) = 3. Running total 33.

## eval-5 addendum 7 (19 Dec 2026, ~19:59 UTC; git time of merge 89d06ca is authoritative): Front B rejected and parked
Owner decision 19 Dec 19:58. Front B (addendum 5) is switched off: FRONT_B = False restores the pre-addendum deep-check
order (8 slots in the standard sort, no young exploration). Its parameters (FRONT_B_SPLIT, FRONT_B_GOVERNOR_S,
FRONT_B_API_KILL) stay in nexus_v15.py, unchanged, so the exact settings can be restored. Machine-readable record:
PREREG_STATUS.json (entry eval5-a5-front-b); test_prereg_status.py fails if Front B is re-enabled while that entry says
rejected, or if the live rules hash equals the parked one.
Rules hash: parked (Front B on) 1.5.3-ae6803 -> off 1.5.3-e3cac4.
Reason (forensic, EXPLORATORY, split after the fact; data_v15/reports/front_b_forensic_2026-12-19.md, reproducible
with scripts/front_b_forensic.py): under Front B, 60-min candidate trades fell from net median -2.6% (n = 81) to
-7.4% (n = 26). Mechanism: entries moved to tiny young pools (3-24h group: median liquidity about $32k, before-cost
median -17.3%, n = 20); 12 of those 20 were already up more than 20% in the prior hour (median +100%); costs rose to
2.8-2.9 points on thin liquidity. Fits the addendum-3 chase finding. Not an age finding: the 3-24h group is confounded
by prior-hour run-up, and 3-24h tokens without a prior run-up (n = 8) are untested; the 3h rule gains no support.
Front B's own pass conditions (addendum 5, item 5) still read PASS: they measure candidate count, scan time and
unverified rate, not trade results. That gap is recorded here; the rejection is an owner decision on trade results.
Shipped: code merge b407e3d (PR #26, 19 Dec 2026 ~20:01 UTC), on top of this record (merge 89d06ca, PR #25).
Variants added by this addendum: 0. Running total 33.
