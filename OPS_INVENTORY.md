# Ops inventory and feature freeze: step 1 of 10, *Thirty Days Of Clean Rows*

**Written:** 10 Dec 2026, ~22:15 UTC, by Claude for the owner. **Sources:** the GitHub Actions API run history and the code at `main` `b2a3cd3` (nexus-hq), `6194efb` (nexus-forge), `1118b3c` (nexus-scanner), `e974af5` (nexus), plus `nexus-team-review` as of 4 Dec. Measured figures cover **7 Dec 00:00 UTC to 10 Dec ~22:00 UTC**, unless stated otherwise.

## Feature freeze (in force now)
From this PR until step 10 is merged:
- No new detection logic, no new systems, and nothing added to "The Four".
- The only permitted changes are the ten steps of the brief, each as its own PR, in order.
- If a step is blocked, work stops and the blocker is reported. Nothing is worked around.

## 1. The scanner that hasn't run in weeks
**`calm-scan` (repo `nexus-scanner`)** was an hourly scan (`7 * * * *`, 218 runs). Its **last run was 29 Oct 2026 09:46 UTC, six weeks ago**, and it has since been manually disabled. Its outputs are frozen at that date: `dashboard.html`, `brief_latest.md`, `briefs/`, `shadow_log.csv`, `paper_trades.csv` and `concept_log_v1_4.csv`.

Its successor job in nexus-hq, **"Nexus Scan (v1.4.2)"**, is the worse case. It ran "green" every hour while saving nothing (defect D7: its `git add … || true` staged four files that never existed). It was retired on 6 Nov and now only prints a notice.

## 2. What runs, on what schedule, and how it actually ran
| system (repo) | trigger as written | what actually happened, 7–10 Dec | what it does | writes | where |
|---|---|---|---|---|---|
| **Nexus v1.5 paper test** (`nexus-hq`, `nexus-v15-paper.yml`) | cron `17,47 * * * *` plus self-chaining `workflow_dispatch` sessions of 6 scans, 30 min apart | **Scheduled triggers fired 6 of 188 times (3%).** Continuity depends on each session starting the next. **Scans: 127 of 169 half-hour slots (75%).** Blackouts: 8 Dec from 17:09 (+7.9 h) and 9 Dec from 15:34 (+12.7 h). 3 failed runs (8 Dec 02:19 and 14:32, 9 Dec 12:51). | `nexus_v15.py` scans (DEX Screener, GeckoTerminal, Solana RPC via Helius, RugCheck); `fill_log.py` (Jupiter quotes); `nexus_review.py` via `write_reports.sh`; `candles24.py` (24h candle stock); Telegram alerts | `data_v15/`: `scans.csv`, `sightings.csv`, `labels.csv`, `label_attempts.csv`, `deep_results.csv`, `score_inputs.csv`, `pool_state.csv`, `feed_status.csv`, `fill_log.csv`, `pools.json`, `state.json`, `dead_checks.json`, `candles/*.jsonl.gz`, `reports/*`; plus `candles24/manifest.csv` and `assets.csv` | **git, as the database:** `sync_data.sh` runs `git reset --hard origin/main` before each scan; `save_logs.sh` adds, commits, `pull --rebase` and pushes to **`main`** after each scan. `data_v15` is 76 MB; the repo has 760 tracked files and a 47 MB `.git`. |
| **Nexus heartbeat** (`nexus-hq`, `nexus-heartbeat.yml`) | cron `2,32 * * * *` | **Fired 6 of 188 times (3%).** 3 of its 7 runs failed (gap over 90/75 min found: 7 Dec 13:34, 9 Dec 00:36, 10 Dec 03:29). The silence detector is itself mostly silent. | `scripts/heartbeat_check.py` reads `data_v15/scans.csv` | nothing; a Telegram message on failure | — |
| **Nexus Scan (v1.4.2): RETIRED** (`nexus-hq`) | manual only | not run | prints a notice | nothing | — |
| **forge-nightly** (`nexus-forge`) | cron `17 21 * * 1-5` | **3 of 4 weekday runs happened, starting 8.6–12.5 h late**; 1 weekday was skipped | Trading 212 *Practice* S&P 500 research pipeline (**stocks, separate from the crypto scanner**; never places orders) | `reports/`, `logs/` (1.4 MB), `data/` | git push to `main`; ntfy alert |
| **forge-heartbeat** (`nexus-forge`) | cron `47 23 * * 1-5` | 3 of 3 runs, **8.2–11.8 h late** | `heartbeat.py` | nothing | ntfy |
| **Volume research pilot** (`nexus-team-review`) | runs on a push to `live-volume-pilot` | **last ran 28 Nov 22:11**; still enabled, so a push to that branch would run it | the 28 Nov pilot capture | `pilot/` | git, on that branch |
| **calm-scan** (`nexus-scanner`) | cron `7 * * * *` | **disabled; last run 29 Oct** | v1.4.2-era scan and brief | see §1 | git, `main` |
| Copilot cloud agent (nexus-hq, nexus-forge, nexus-scanner) | on demand | — | GitHub's coding agent | branches and PRs | — |
| `nexus` (private) | — | **nothing since 14 Oct** (README only) | — | — | — |

## 3. Dead code and never-run work
- **nexus-hq, not run by any workflow or script:**
  - 12 one-off analysis scripts: `scripts/eval3_*.py` (7), `scripts/eval4_*.py` (4) and `scripts/exit_lab_distinct.py`;
  - `scripts/candles24_summary.py`;
  - `feed_probe.py`, which only tests import it.
- **Tests CI never runs:** `test_candles24.py` and `test_supply_tools.py`. CI runs only `concept_scorer_v1_4.py --selftest`, `test_nexus_v15` and `test_eval2`.
- **Library only:** `concept_scorer_v1_4.py` (v1.4.2). Only its fetch and check functions, imported by `nexus_v15.py`, and its self-test still run. Its own scan entry point is dead.
- **Archive:** `nexus-bundle.zip` (a 15–16 Oct snapshot).
- **nexus-hq branches:**
  - **Unmerged, never run:** `runner-track` with PR #6 (Runner Track 0.1), and `runner-data`, which is an empty orphan.
  - **Stale and unmerged:** `V15-dev` (7 commits ahead), `release-v1.5.1c` and `release-v1.5.3` (4 ahead each), `copilot/add-nexus-v15-monitoring-scorecard` (PR #3, "no changes").
  - **Fully merged, safe to delete later:** `eval5-deploy`, `feeds-jupiter`, `ops-15s-poolstate`, `ops-enable-schedule`, `ops-reserves-batch`, `ops-single-session`.
- **nexus-team-review:** offline research and builds only. `observer/` and the locked `pilot_live/` have never run live. Open PRs #1–#3.
- **Whole repos dormant:** `nexus-scanner` (since 29 Oct) and `nexus` (since 14 Oct).

## 4. What this means for the next steps
- **Step 2 (persistent runner):**
  - GitHub's scheduler fired only **3%** of the scan and heartbeat cron slots.
  - The nightly stock jobs start **8–12 h late**.
  - The scan loop only reaches 75% coverage by chaining its own sessions, and still lost 20.6 hours in two blackouts.
  - Nobody saw the drift, because the heartbeat runs on the same unreliable scheduler.
- **Step 3 (Postgres ledger):** every scan rewrites tracked CSVs on `main`, using `reset --hard` and `pull --rebase`. That's the source of the save-conflict class of bugs. `sync_data.sh` and `save_logs.sh` are the pieces step 3 removes.
- **Step 4 (quarantine):** all of `data_v15/` (677 scans since 31 Oct), the `nexus-scanner` CSVs and the `nexus-team-review` pilot archive count as **untrusted history**. They will not be migrated into the clean ledger.
