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
