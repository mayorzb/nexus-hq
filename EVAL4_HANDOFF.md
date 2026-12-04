# eval-4: status and handoff (4 Dec 2026)

Branch `eval3-research`, local, unpushed. Paper only. eval-2 and eval-3 records and protocols are unchanged
(`git diff 23a3588 -- PROTOCOL_EVAL2.md nexus_eval.py data_v15/labels.csv data_v15/sightings.csv data_v15/scans.csv
data_v15/candles` is empty; PROTOCOL_EVAL3.md is unchanged since it was pinned). Tests: 122 OK. The current-policy
replay still reproduces 322/322 recorded arms.

## Verdict: NOT REACHABLE YET (hard blocker, proven)
1. **No eval-4 records exist.** eval-4 counts only sightings made after sign-off with the new collection live.
2. **The 24h backfill cannot run from this workspace.** The proxy refuses api.geckoterminal.com (`CONNECT tunnel
   failed, response 403`). It is built and runs as the `backfill24` workflow mode: 274 sightings, ~548 calls, ~55 min.
3. **The primary arm is too thin to reach the milestone in reasonable time.** Tier A+B yield = 0.12 new mints per scan
   against the 3.0 threshold, and 0 in RED/DEEP_RED. Even if EVERY aged liquid mint qualified, the ceiling is 0.86
   per scan. No selection change can meet the 3.0 threshold; only wider sourcing can. At the current yield the
   Tier A floor (100) takes about 118 days.

## Pre-registered results (rules committed before each computation)
| Phase | Rule commit | Result |
|---|---|---|
| 1 Score quintiles (mature, n 175) | 75558c9 | Not monotonic (2/4); Q5-Q1 = -4.68, CI (-12.58, 3.73) -> **CUT** |
| 2 P1 young - controls | 13038cd | -27.70, CI (-38.08, -16.95), 151 pairs / 97 scans |
| 2 P2 selected - controls | 13038cd | -1.22, CI (-17.07, 13.24), **9 pairs: underpowered** |
| 2 U1 selected - removed | 13038cd | +0.11, CI (-7.62, 7.83); selected -7.77 (n 174), removed -7.88 (n 27) |

## Kill list: assumptions most likely to be wrong, cheapest test each
1. **"Deep-check passers are better."** It rests on 13 mints at 60m (-0.12), found as one subgroup among several:
   this is exactly where multiple comparisons bite. Cheapest test: arm 1 itself, prospective. Nothing retrospective is
   allowed by the pre-registration.
2. **"Candidate yield can reach 3 per scan."** Impossible with current sourcing: the ceiling is 0.86 per scan.
   Cheapest test: already done (eval4_supply_ceiling.txt). Changing it means adding feeds or chains, or lowering the
   $15k liquidity floor. Each of those is a new population, so it needs a new protocol.
3. **Fills.** Entry at the candle high and stops at the low still decide the sign of the frozen exit (-2.29 vs +2.98
   with open/stop-line fills). Cheapest test: log 20 Jupiter quotes at signal time next to the paper fills.

## Phase 0 changes (all need approval to push; the collection changes need Stephen's approval)
- `candles24.py`: 24h queue, paged 1,000 per call, own pacing at 10 calls/min, exponential retry on 429/5xx, typed
  failures, write-once compressed file per sighting, append-only manifest. A file is never overwritten.
- `scripts/archive_candles24.sh`: each run's files become one deterministic tarball in the GitHub Release
  `candles24-YYYY-MM`. Local files are deleted only after the asset is listed. The blobs never enter git.
- Workflow: cron `17,47`, 9 scans x 30 min per session, a `3b` step for the 24h queue + archive, `backfill24` mode.
- `nexus-heartbeat.yml` is now active: it runs at `:02` and `:32`, alerts after 45 min without a scan, and has a
  `data_v15/PAUSED` switch. The 6-day gap had zero commits, not even from the hourly restart cron. So the workflow was
  disabled or paused, which no schedule change can prevent; the heartbeat is what catches it.
- `nexus_v15.py` (logging only; no selection rule or threshold changed; rules_version unchanged):
  `score_inputs.csv` (non-length score inputs) and `deep_results.csv` (every deep check's fails and unknowns, which
  Tier B needs). Both are separate append-only files, because adding a column to sightings.csv would rewrite every
  eval-2 row.

## Known limitations
- The backfill counts (ok / partial / empty / untestable) are unknown until the first Actions run. The 30 pools the
  scanner confirmed dead are expected to come back "partial"; that is an assumption.
- GeckoTerminal budget: the scanner already paces at 2.5 s (24/min) against ~10/min keyless guidance. The 30-min
  cadence plus the 24h queue may hit 429s. Watch `STATS.rate_limited` in the first session's log.
- Tier B is defined from deep_results.csv, which exists only from eval-4 on. The eval-2 Tier B number is a proxy.

## Riskiest thing to check first
The workflow changes, because they are the only part that runs unattended: a 30-min cadence, a new step that
deletes local files after upload, and a heartbeat that alerts every 30 min. Run `backfill24` once by hand
(workflow_dispatch) and read its log before letting the schedule pick up the new cadence.
