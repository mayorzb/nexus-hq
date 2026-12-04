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
