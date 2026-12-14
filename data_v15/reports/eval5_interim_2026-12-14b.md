# eval-5 interim scorer (descriptive; verdict rule unchanged)

mints scored 708, eval-5 307 (price-problem flagged 2)

**Pooled GREEN+NEUTRAL is mostly Jupiter-sourced:** 159/219 = 73% of the multiples rows and 161/233 = 69% of the exit-arm rows. Read every arm by feed; pooled figures alone can invert a conclusion.

Candidate-label compliance boundary (CAND_PER_MINT_SINCE = 2026-12-14T09:30:00+00:00): 905 pre-fix rows, 0 post-fix rows. The primary arm (aged_first) is not affected by this fix.

## Multiples (24h, from entry)

| view | n | median peak x | p75 | p90 | p99 \| max \| excl-flag max | reach 2x | 3x | 5x | 10x | median h to 2x | close>=2x | median MAE | median DD from peak |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eval-5 GREEN+NEUTRAL (primary population) | 219 | 1.07 | 1.32 | 2.06 | p99 8.71 \| max 608.9 \| excl-flag max 10.5 | 10.5% | 4.6% | 1.8% | 0.9% | 7.0 | 9.6% | -14.0% | -22.5% |
|   existing feeds only | 60 | 1.31 | 1.99 | 3.37 | p99 608.86 \| max 608.9 \| excl-flag max 10.5 | 23.3% | 15.0% | 5.0% | 3.3% | 4.6 | 20.0% | -60.4% | -75.9% |
|   Jupiter feeds only | 159 | 1.05 | 1.16 | 1.61 | p99 2.92 \| max 6.1 \| excl-flag max 6.1 | 5.7% | 0.6% | 0.6% | 0.0% | 11.8 | 5.7% | -5.0% | -11.0% |
|   price-problem flag excluded | 218 | 1.07 | 1.31 | 2.01 | p99 6.07 \| max 10.5 \| excl-flag max 10.5 | 10.1% | 4.1% | 1.4% | 0.5% | 7.0 | 9.2% | -13.7% | -21.7% |
|   chase filter: kept (ch_h1 <= +100%) | 213 | 1.08 | 1.33 | 2.06 | p99 8.71 \| max 608.9 \| excl-flag max 10.5 | 10.8% | 4.7% | 1.9% | 0.9% | 7.0 | 9.9% | -12.7% | -20.6% |
|   chase filter: excluded (ch_h1 > +100%) | 6 | 1.03 | 1.07 | 1.19 | p99 1.19 \| max 1.2 \| excl-flag max 1.2 | 0.0% | 0.0% | 0.0% | 0.0% | None | 0.0% | -77.4% | -79.1% |
| eval-5 RED+DEEP_RED (regime block test) | 54 | 1.1 | 1.4 | 1.98 | p99 3.23 \| max 3.2 \| excl-flag max 3.2 | 9.3% | 3.7% | 0.0% | 0.0% | 5.7 | 5.6% | -25.5% | -33.9% |
| context: pre-eval-5 windows (all regimes) | 369 | 1.32 | 1.91 | 3.35 | p99 11.02 \| max 26.8 \| excl-flag max 16.3 | 22.5% | 11.7% | 3.5% | 1.1% | 6.0 | 20.1% | -56.4% | -71.3% |

## Exit arms (net % per mint after costs; S scalp TP40/SL25 60m, T trail-15% 24h, M thirds at 2x/3x/5x stop -50% 24h, F80/F90 fixed stop -80%/-90% no take-profit 24h: EXPLORATORY, addendum 4)

| view | arm | n | mean (scan-weighted) [scan CI] | mean (n-weighted) | median | p10 | p90 | p99 \| max \| excl-flag max | hit % | big-loss % | 2x cost mean (scan-weighted) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| eval-5 GREEN+NEUTRAL (primary population) | S | 233 | -6.05 (-8.88, -3.2) | -4.63 | -2.71 | -29.7 | 12.7 | p99 37.5 \| max 37.6 \| excl-flag max 37.6 | 18.0 | 16.3 |  |
| eval-5 GREEN+NEUTRAL (primary population) | T | 233 | -7.3 (-10.69, -3.25) | -6.19 | -5.09 | -20.8 | 5.1 | p99 65.0 \| max 167.6 \| excl-flag max 167.6 | 22.3 | 13.3 | -9.96 |
| eval-5 GREEN+NEUTRAL (primary population) | M | 226 | -14.48 (-22.26, -5.91) | -10.9 | -4.71 | -58.5 | 21.0 | p99 230.4 \| max 231.0 \| excl-flag max 230.7 | 25.7 | 34.5 | -17.12 |
| eval-5 GREEN+NEUTRAL (primary population) | F80 | 225 | -22.48 (-31.05, -12.81) | -17.64 | -5.68 | -84.5 | 10.8 | p99 223.9 \| max 413.8 \| excl-flag max 413.8 | 24.0 | 35.1 | -25.04 |
| eval-5 GREEN+NEUTRAL (primary population) | F90 | 225 | -23.66 (-32.64, -13.83) | -18.47 | -5.68 | -100.0 | 10.8 | p99 223.9 \| max 413.8 \| excl-flag max 413.8 | 24.0 | 35.1 | -25.98 |
|   existing feeds only | S | 72 | -7.98 (-14.21, -1.42) | -6.68 | -7.75 | -34.9 | 37.0 | p99 37.6 \| max 37.6 \| excl-flag max 37.6 | 30.6 | 31.9 |  |
|   existing feeds only | T | 72 | -10.93 (-16.73, -4.09) | -9.39 | -14.35 | -22.7 | 15.8 | p99 167.6 \| max 167.6 \| excl-flag max 167.6 | 20.8 | 25.0 | -13.76 |
|   existing feeds only | M | 70 | -21.52 (-37.23, -4.86) | -17.56 | -53.76 | -84.4 | 100.6 | p99 231.0 \| max 231.0 \| excl-flag max 230.7 | 21.4 | 60.0 | -24.31 |
|   existing feeds only | F80 | 70 | -39.69 (-55.42, -22.51) | -38.35 | -64.68 | -100.0 | 18.8 | p99 413.8 \| max 413.8 \| excl-flag max 413.8 | 15.7 | 62.9 | -42.31 |
|   existing feeds only | F90 | 70 | -42.18 (-58.79, -24.35) | -40.47 | -60.94 | -100.0 | 18.8 | p99 413.8 \| max 413.8 \| excl-flag max 413.8 | 15.7 | 62.9 | -44.25 |
|   Jupiter feeds only | S | 161 | -4.63 (-6.7, -2.4) | -3.71 | -2.54 | -18.3 | 3.8 | p99 37.3 \| max 37.4 \| excl-flag max 37.4 | 12.4 | 9.3 |  |
|   Jupiter feeds only | T | 161 | -4.19 (-7.69, -0.1) | -4.76 | -3.42 | -19.5 | 3.5 | p99 53.8 \| max 71.8 \| excl-flag max 71.8 | 23.0 | 8.1 | -6.76 |
|   Jupiter feeds only | M | 156 | -10.27 (-16.85, -3.64) | -7.91 | -3.08 | -55.3 | 10.8 | p99 121.4 \| max 230.4 \| excl-flag max 230.4 | 27.6 | 23.1 | -12.83 |
|   Jupiter feeds only | F80 | 155 | -10.78 (-17.48, -4.03) | -8.29 | -3.03 | -55.1 | 10.8 | p99 133.7 \| max 255.5 \| excl-flag max 255.5 | 27.7 | 22.6 | -13.34 |
|   Jupiter feeds only | F90 | 155 | -10.9 (-17.75, -4.11) | -8.54 | -3.03 | -55.1 | 10.8 | p99 133.7 \| max 255.5 \| excl-flag max 255.5 | 27.7 | 22.6 | -13.45 |
|   price-problem flag excluded | S | 232 | -6.33 (-9.22, -3.41) | -4.71 | -2.72 | -29.7 | 12.2 | p99 37.5 \| max 37.6 \| excl-flag max 37.6 | 17.7 | 16.4 |  |
|   price-problem flag excluded | T | 232 | -6.83 (-9.94, -2.97) | -5.79 | -4.95 | -20.8 | 5.1 | p99 65.0 \| max 167.6 \| excl-flag max 167.6 | 22.4 | 12.9 | -9.5 |
|   price-problem flag excluded | M | 225 | -16.18 (-23.96, -7.75) | -11.97 | -4.76 | -58.5 | 18.8 | p99 229.9 \| max 230.7 \| excl-flag max 230.7 | 25.3 | 34.7 | -18.82 |
|   price-problem flag excluded | F80 | 224 | -22.23 (-30.67, -12.75) | -17.28 | -5.49 | -84.4 | 10.8 | p99 223.9 \| max 413.8 \| excl-flag max 413.8 | 24.1 | 34.8 | -24.8 |
|   price-problem flag excluded | F90 | 224 | -23.42 (-32.4, -13.58) | -18.11 | -5.49 | -100.0 | 10.8 | p99 223.9 \| max 413.8 \| excl-flag max 413.8 | 24.1 | 34.8 | -25.74 |
|   chase filter: kept (ch_h1 <= +100%) | S | 227 | -5.35 (-8.17, -2.49) | -3.86 | -2.68 | -29.0 | 14.1 | p99 37.5 \| max 37.6 \| excl-flag max 37.6 | 18.5 | 14.1 |  |
|   chase filter: kept (ch_h1 <= +100%) | T | 227 | -7.49 (-11.35, -3.19) | -5.79 | -4.64 | -20.8 | 5.3 | p99 65.0 \| max 167.6 \| excl-flag max 167.6 | 22.9 | 12.3 | -10.13 |
|   chase filter: kept (ch_h1 <= +100%) | M | 220 | -12.51 (-21.08, -2.33) | -9.62 | -4.38 | -58.1 | 26.4 | p99 230.4 \| max 231.0 \| excl-flag max 230.7 | 26.4 | 32.7 | -15.15 |
|   chase filter: kept (ch_h1 <= +100%) | F80 | 219 | -22.62 (-31.39, -12.96) | -16.24 | -5.09 | -84.7 | 10.8 | p99 223.9 \| max 413.8 \| excl-flag max 413.8 | 24.7 | 33.3 | -25.17 |
|   chase filter: kept (ch_h1 <= +100%) | F90 | 219 | -23.88 (-33.23, -14.04) | -17.03 | -5.09 | -100.0 | 10.8 | p99 223.9 \| max 413.8 \| excl-flag max 413.8 | 24.7 | 33.3 | -26.16 |
|   chase filter: excluded (ch_h1 > +100%) | S | 6 | -33.86 (-36.12, -31.53) | -33.58 | -34.84 | -37.8 | -28.0 | p99 -28.0 \| max -28.0 \| excl-flag max -28.0 | 0.0 | 100.0 |  |
|   chase filter: excluded (ch_h1 > +100%) | T | 6 | -22.14 (-28.87, -17.4) | -21.62 | -19.91 | -34.3 | -14.8 | p99 -14.8 \| max -14.8 \| excl-flag max -14.8 | 0.0 | 50.0 | -25.09 |
|   chase filter: excluded (ch_h1 > +100%) | M | 6 | -57.2 (-61.2, -53.68) | -57.57 | -55.64 | -64.6 | -52.7 | p99 -52.7 \| max -52.7 \| excl-flag max -52.7 | 0.0 | 100.0 | -60.15 |
|   chase filter: excluded (ch_h1 > +100%) | F80 | 6 | -67.98 (-78.01, -57.96) | -68.9 | -69.13 | -83.7 | -51.3 | p99 -51.3 \| max -51.3 \| excl-flag max -51.3 | 0.0 | 100.0 | -70.94 |
|   chase filter: excluded (ch_h1 > +100%) | F90 | 6 | -69.71 (-81.23, -58.18) | -71.07 | -69.13 | -92.1 | -51.3 | p99 -51.3 \| max -51.3 \| excl-flag max -51.3 | 0.0 | 100.0 | -72.66 |
| eval-5 RED+DEEP_RED (regime block test) | S | 57 | -8.25 (-14.89, -1.41) | -8.49 | -4.1 | -33.4 | 12.1 | p99 37.3 \| max 37.3 \| excl-flag max 37.3 | 26.3 | 28.1 |  |
| eval-5 RED+DEEP_RED (regime block test) | T | 59 | -10.25 (-14.69, -5.46) | -10.17 | -9.35 | -24.0 | 6.7 | p99 40.3 \| max 40.3 \| excl-flag max 40.3 | 18.6 | 20.3 | -12.94 |
| eval-5 RED+DEEP_RED (regime block test) | M | 56 | -28.19 (-37.77, -16.75) | -26.95 | -22.28 | -60.7 | 5.5 | p99 78.9 \| max 78.9 \| excl-flag max 78.9 | 12.5 | 50.0 | -30.9 |
| eval-5 RED+DEEP_RED (regime block test) | F80 | 56 | -41.98 (-52.74, -30.9) | -39.35 | -34.45 | -85.6 | -1.3 | p99 27.4 \| max 27.4 \| excl-flag max 27.4 | 8.9 | 55.4 | -44.64 |
| eval-5 RED+DEEP_RED (regime block test) | F90 | 56 | -35.79 (-52.34, -15.08) | -36.28 | -31.09 | -100.0 | 2.5 | p99 212.7 \| max 212.7 \| excl-flag max 212.7 | 10.7 | 53.6 | -38.01 |
| context: pre-eval-5 windows (all regimes) | S | 399 | -8.71 (-11.16, -6.18) | -8.47 | -6.21 | -33.3 | 36.5 | p99 37.6 \| max 37.7 \| excl-flag max 37.7 | 25.8 | 31.6 |  |
| context: pre-eval-5 windows (all regimes) | T | 398 | -7.01 (-10.77, -2.3) | -7.43 | -14.0 | -23.6 | 12.5 | p99 91.2 \| max 464.8 \| excl-flag max 464.8 | 18.6 | 19.3 | -9.75 |
| context: pre-eval-5 windows (all regimes) | M | 388 | -17.41 (-24.47, -9.64) | -19.61 | -52.6 | -60.6 | 69.0 | p99 230.7 \| max 231.0 \| excl-flag max 231.0 | 20.4 | 60.3 | -20.09 |
| context: pre-eval-5 windows (all regimes) | F80 | 385 | -21.63 (-34.62, -7.98) | -23.01 | -42.76 | -87.1 | 38.2 | p99 487.4 \| max 1062.5 \| excl-flag max 1062.5 | 20.0 | 63.1 | -24.23 |
| context: pre-eval-5 windows (all regimes) | F90 | 383 | -23.49 (-36.68, -9.14) | -24.32 | -42.38 | -100.0 | 44.2 | p99 487.4 \| max 1062.5 \| excl-flag max 1062.5 | 20.4 | 62.4 | -25.56 |

## Power

- unpaired (arm T, eval-5 G+N): {'sd_T': 21.0, 'n_for_plus5_80pct': 139, 'n_for_plus10_80pct': 35, 'n_now': 233}
- paired (Tier A vs 2 matched same-scan controls, arm T): {'n': 0}

## Fill test (positive = candle price ABOVE the Jupiter quote)

- fill_rows_ok: 313
- quote_min_high: {'n': 149, 'median': -0.09, 'p25': -0.98, 'p75': 0.64}
- quote_min_open: {'n': 149, 'median': -1.02, 'p25': -2.39, 'p75': -0.11}
- quote_min_close: {'n': 149, 'median': -0.98, 'p25': -2.59, 'p75': -0.11}
- quote_min_typical: {'n': 149, 'median': -1.01, 'p25': -2.12, 'p75': -0.14}
- entry_candle_high: {'n': 221, 'median': -0.14, 'p25': -1.37, 'p75': 1.34}
- quoted_minus_model_rt: {'n': 274, 'median': -0.49, 'p25': -1.7, 'p75': 0.04}
- quote_lag_min: {'n': 274, 'median': 8.53, 'p25': 7.17, 'p75': 9.62}
