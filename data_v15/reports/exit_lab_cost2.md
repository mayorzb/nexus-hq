# Exit lab (pairs = 161, cost x2.0, cap = scan)

- replay of the current policy reproduces the recorded 60m net (to 0.01) for 322/322 arms
- variants tested this run: 9

| policy | mature mean [CI] | mature hit% | mature big-loss% | young mean | young hit% | young-mature [CI] | young worse scans | n pairs | dropped |
|---|---|---|---|---|---|---|---|---|---|
| trail 15% 4h | -1.51 (-9.99, 11.68) | 26.3 | 30.8 | -40.77 | 5.8 | -39.05 (-53.98, -26.76) | 79/96 | 150 | mature unknown 5, young unknown 5, young unreliable 1 |
| trail 25% 4h | -3.77 (-12.59, 8.81) | 29.2 | 42.2 | -44.99 | 7.1 | -41.17 (-54.76, -28.36) | 79/95 | 148 | mature unknown 7, young unknown 5, young unreliable 1 |
| trail 15% 60m | -4.47 (-11.34, 5.29) | 16.1 | 26.7 | -35.58 | 7.6 | -31.11 (-44.9, -18.55) | 82/102 | 158 | young unknown 3 |
| time exit 4h, no stop | -4.73 (-16.71, 13.8) | 30.5 | 40.9 | -75.23 | 6.5 | -70.46 (-91.08, -54.64) | 81/91 | 134 | mature unknown 7, young unknown 21, young unreliable 1 |
| trail 25% 60m | -4.91 (-12.7, 5.43) | 17.4 | 32.9 | -38.98 | 10.1 | -34.06 (-47.83, -20.22) | 81/102 | 158 | young unknown 3 |
| TP40/SL25 4h | -6.37 (-12.05, -0.58) | 35.7 | 42.9 | -35.28 | 25.6 | -28.32 (-39.1, -17.73) | 70/98 | 153 | mature unknown 7, young unreliable 1 |
| current TP40/SL25 60m | -9.53 (-13.87, -5.06) | 18.6 | 30.4 | -36.26 | 24.8 | -26.73 (-36.84, -16.69) | 72/102 | 161 | - |
| ATR 3.0x stop, TP40 60m | -10.48 (-14.6, -6.11) | 14.3 | 23.0 | -39.69 | 28.1 | -29.26 (-39.72, -18.8) | 74/102 | 160 | young unknown 1; ATR fallback 39 |
| ATR 2.0x stop, TP40 60m | -11.68 (-15.39, -7.78) | 10.6 | 24.8 | -36.44 | 25.6 | -24.77 (-34.45, -15.2) | 72/102 | 160 | young unknown 1; ATR fallback 39 |
| time exit 24h, no stop | not computable: archive ends ~4.2h after t0 | | | | | | | | |
| TP40/SL25 24h | not computable: archive ends ~4.2h after t0 | | | | | | | | |
| no exit, hold to 24h close | not computable: archive ends ~4.2h after t0 | | | | | | | | |

Sensitivity (young-mature with every dropped arm imputed):

- trail 15% 4h: dropped=-100 -> -38.49; dropped=0 -> -37.02; LOSO [-40.32, -34.22] holds=True
- trail 25% 4h: dropped=-100 -> -39.49; dropped=0 -> -39.0; LOSO [-42.87, -36.85] holds=True
- trail 15% 60m: dropped=-100 -> -31.49; dropped=0 -> -30.02; LOSO [-33.18, -27.13] holds=True
- time exit 4h, no stop: dropped=-100 -> -68.93; dropped=0 -> -59.45; LOSO [-72.64, -63.17] holds=True
- trail 25% 60m: dropped=-100 -> -34.48; dropped=0 -> -33.01; LOSO [-36.29, -30.06] holds=True
- TP40/SL25 4h: dropped=-100 -> -25.89; dropped=0 -> -29.33; LOSO [-29.64, -27.22] holds=True
- current TP40/SL25 60m: dropped=-100 -> -26.73; dropped=0 -> -26.73; LOSO [-27.98, -25.66] holds=True
- ATR 3.0x stop, TP40 60m: dropped=-100 -> -29.37; dropped=0 -> -29.05; LOSO [-30.42, -28.21] holds=True
- ATR 2.0x stop, TP40 60m: dropped=-100 -> -24.97; dropped=0 -> -24.64; LOSO [-25.91, -23.69] holds=True
