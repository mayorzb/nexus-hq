# eval-5 interim scorer (descriptive; verdict rule unchanged)

mints scored 708, eval-5 307 (price-problem flagged 2)

## Multiples (24h, from entry)

| view | n | median peak x | p75 | p90 | p99 | max | reach 2x | 3x | 5x | 10x | median h to 2x | close>=2x | median MAE | median DD from peak |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eval-5 GREEN+NEUTRAL (primary population) | 219 | 1.07 | 1.32 | 2.06 | 8.71 | 608.9 | 10.5% | 4.6% | 1.8% | 0.9% | 7.0 | 9.6% | -14.0% | -22.5% |
|   existing feeds only | 60 | 1.31 | 1.99 | 3.37 | 608.86 | 608.9 | 23.3% | 15.0% | 5.0% | 3.3% | 4.6 | 20.0% | -60.4% | -75.9% |
|   Jupiter feeds only | 159 | 1.05 | 1.16 | 1.61 | 2.92 | 6.1 | 5.7% | 0.6% | 0.6% | 0.0% | 11.8 | 5.7% | -5.0% | -11.0% |
|   price-problem flag excluded | 218 | 1.07 | 1.31 | 2.01 | 6.07 | 10.5 | 10.1% | 4.1% | 1.4% | 0.5% | 7.0 | 9.2% | -13.7% | -21.7% |
|   chase filter: kept (ch_h1 <= +100%) | 213 | 1.08 | 1.33 | 2.06 | 8.71 | 608.9 | 10.8% | 4.7% | 1.9% | 0.9% | 7.0 | 9.9% | -12.7% | -20.6% |
|   chase filter: excluded (ch_h1 > +100%) | 6 | 1.03 | 1.07 | 1.19 | 1.19 | 1.2 | 0.0% | 0.0% | 0.0% | 0.0% | None | 0.0% | -77.4% | -79.1% |
| eval-5 RED+DEEP_RED (regime block test) | 54 | 1.1 | 1.4 | 1.98 | 3.23 | 3.2 | 9.3% | 3.7% | 0.0% | 0.0% | 5.7 | 5.6% | -25.5% | -33.9% |
| context: pre-eval-5 windows (all regimes) | 369 | 1.32 | 1.91 | 3.35 | 11.02 | 26.8 | 22.5% | 11.7% | 3.5% | 1.1% | 6.0 | 20.1% | -56.4% | -71.3% |

## Exit arms (net % per mint after costs; S scalp TP40/SL25 60m, T trail-15% 24h, M thirds at 2x/3x/5x stop -50% 24h)

| view | arm | n | mean [scan CI] | median | p10 | p90 | p99 | hit % | big-loss % | 2x cost mean |
|---|---|---|---|---|---|---|---|---|---|---|
| eval-5 GREEN+NEUTRAL (primary population) | S | 233 | -6.05 (-8.88, -3.2) | -2.71 | -29.7 | 12.7 | 37.5 | 18.0 | 16.3 |  |
| eval-5 GREEN+NEUTRAL (primary population) | T | 233 | -7.3 (-10.69, -3.25) | -5.09 | -20.8 | 5.1 | 65.0 | 22.3 | 13.3 | -9.96 |
| eval-5 GREEN+NEUTRAL (primary population) | M | 226 | -14.48 (-22.26, -5.91) | -4.71 | -58.5 | 21.0 | 230.4 | 25.7 | 34.5 | -17.12 |
|   existing feeds only | S | 72 | -7.98 (-14.21, -1.42) | -7.75 | -34.9 | 37.0 | 37.6 | 30.6 | 31.9 |  |
|   existing feeds only | T | 72 | -10.93 (-16.73, -4.09) | -14.35 | -22.7 | 15.8 | 167.6 | 20.8 | 25.0 | -13.76 |
|   existing feeds only | M | 70 | -21.52 (-37.23, -4.86) | -53.76 | -84.4 | 100.6 | 231.0 | 21.4 | 60.0 | -24.31 |
|   Jupiter feeds only | S | 161 | -4.63 (-6.7, -2.4) | -2.54 | -18.3 | 3.8 | 37.3 | 12.4 | 9.3 |  |
|   Jupiter feeds only | T | 161 | -4.19 (-7.69, -0.1) | -3.42 | -19.5 | 3.5 | 53.8 | 23.0 | 8.1 | -6.76 |
|   Jupiter feeds only | M | 156 | -10.27 (-16.85, -3.64) | -3.08 | -55.3 | 10.8 | 121.4 | 27.6 | 23.1 | -12.83 |
|   price-problem flag excluded | S | 232 | -6.33 (-9.22, -3.41) | -2.72 | -29.7 | 12.2 | 37.5 | 17.7 | 16.4 |  |
|   price-problem flag excluded | T | 232 | -6.83 (-9.94, -2.97) | -4.95 | -20.8 | 5.1 | 65.0 | 22.4 | 12.9 | -9.5 |
|   price-problem flag excluded | M | 225 | -16.18 (-23.96, -7.75) | -4.76 | -58.5 | 18.8 | 229.9 | 25.3 | 34.7 | -18.82 |
|   chase filter: kept (ch_h1 <= +100%) | S | 227 | -5.35 (-8.17, -2.49) | -2.68 | -29.0 | 14.1 | 37.5 | 18.5 | 14.1 |  |
|   chase filter: kept (ch_h1 <= +100%) | T | 227 | -7.49 (-11.35, -3.19) | -4.64 | -20.8 | 5.3 | 65.0 | 22.9 | 12.3 | -10.13 |
|   chase filter: kept (ch_h1 <= +100%) | M | 220 | -12.51 (-21.08, -2.33) | -4.38 | -58.1 | 26.4 | 230.4 | 26.4 | 32.7 | -15.15 |
|   chase filter: excluded (ch_h1 > +100%) | S | 6 | -33.86 (-36.12, -31.53) | -34.84 | -37.8 | -28.0 | -28.0 | 0.0 | 100.0 |  |
|   chase filter: excluded (ch_h1 > +100%) | T | 6 | -22.14 (-28.87, -17.4) | -19.91 | -34.3 | -14.8 | -14.8 | 0.0 | 50.0 | -25.09 |
|   chase filter: excluded (ch_h1 > +100%) | M | 6 | -57.2 (-61.2, -53.68) | -55.64 | -64.6 | -52.7 | -52.7 | 0.0 | 100.0 | -60.15 |
| eval-5 RED+DEEP_RED (regime block test) | S | 57 | -8.25 (-14.89, -1.41) | -4.1 | -33.4 | 12.1 | 37.3 | 26.3 | 28.1 |  |
| eval-5 RED+DEEP_RED (regime block test) | T | 59 | -10.25 (-14.69, -5.46) | -9.35 | -24.0 | 6.7 | 40.3 | 18.6 | 20.3 | -12.94 |
| eval-5 RED+DEEP_RED (regime block test) | M | 56 | -28.19 (-37.77, -16.75) | -22.28 | -60.7 | 5.5 | 78.9 | 12.5 | 50.0 | -30.9 |
| context: pre-eval-5 windows (all regimes) | S | 399 | -8.71 (-11.16, -6.18) | -6.21 | -33.3 | 36.5 | 37.6 | 25.8 | 31.6 |  |
| context: pre-eval-5 windows (all regimes) | T | 398 | -7.01 (-10.77, -2.3) | -14.0 | -23.6 | 12.5 | 91.2 | 18.6 | 19.3 | -9.75 |
| context: pre-eval-5 windows (all regimes) | M | 388 | -17.41 (-24.47, -9.64) | -52.6 | -60.6 | 69.0 | 230.7 | 20.4 | 60.3 | -20.09 |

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
