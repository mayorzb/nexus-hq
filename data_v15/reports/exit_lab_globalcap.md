# Exit lab (pairs = 139, cost x1.0, cap = global)

- replay of the current policy reproduces the recorded 60m net (to 0.01) for 278/278 arms
- variants tested this run: 9

| policy | mature mean [CI] | mature hit% | mature big-loss% | young mean | young hit% | young-mature [CI] | young worse scans | n pairs | dropped |
|---|---|---|---|---|---|---|---|---|---|
| trail 15% 4h | 0.43 (-9.41, 14.22) | 31.3 | 19.4 | -38.48 | 6.0 | -38.64 (-55.29, -24.65) | 66/84 | 128 | mature unknown 5, young unknown 5, young unreliable 1 |
| trail 25% 4h | -2.2 (-11.93, 10.85) | 28.8 | 43.2 | -43.53 | 7.5 | -41.28 (-57.84, -26.55) | 67/83 | 126 | mature unknown 7, young unknown 5, young unreliable 1 |
| trail 15% 60m | -2.33 (-10.65, 9.3) | 28.8 | 18.7 | -32.39 | 8.8 | -30.06 (-45.7, -16.44) | 70/90 | 136 | young unknown 3 |
| trail 25% 60m | -2.93 (-12.01, 9.13) | 26.6 | 33.8 | -36.56 | 11.8 | -33.63 (-49.77, -19.28) | 70/90 | 136 | young unknown 3 |
| time exit 4h, no stop | -3.15 (-16.56, 16.39) | 33.3 | 39.4 | -74.57 | 5.1 | -71.08 (-94.08, -53.52) | 70/79 | 113 | mature unknown 7, young unknown 20, young unreliable 1 |
| TP40/SL25 4h | -5.85 (-11.98, 0.39) | 34.8 | 45.5 | -35.08 | 24.6 | -28.67 (-40.07, -17.44) | 62/86 | 131 | mature unknown 7, young unreliable 1 |
| current TP40/SL25 60m | -8.31 (-13.31, -3.42) | 29.5 | 31.7 | -35.72 | 25.2 | -27.41 (-38.13, -16.78) | 64/90 | 139 | - |
| ATR 3.0x stop, TP40 60m | -8.8 (-13.38, -4.09) | 20.9 | 23.0 | -38.2 | 29.0 | -29.45 (-40.97, -18.11) | 65/90 | 138 | young unknown 1; ATR fallback 35 |
| ATR 2.0x stop, TP40 60m | -9.56 (-14.02, -5.22) | 16.5 | 25.9 | -34.41 | 26.1 | -24.86 (-35.57, -14.33) | 63/90 | 138 | young unknown 1; ATR fallback 35 |
| time exit 24h, no stop | not computable: archive ends ~4.2h after t0 | | | | | | | | |
| TP40/SL25 24h | not computable: archive ends ~4.2h after t0 | | | | | | | | |
| no exit, hold to 24h close | not computable: archive ends ~4.2h after t0 | | | | | | | | |

Sensitivity (young-mature with every dropped arm imputed):

- trail 15% 4h: dropped=-100 -> -38.06; dropped=0 -> -36.39; LOSO [-40.16, -33.1] holds=True
- trail 25% 4h: dropped=-100 -> -39.35; dropped=0 -> -38.8; LOSO [-43.25, -36.32] holds=True
- trail 15% 60m: dropped=-100 -> -30.5; dropped=0 -> -28.84; LOSO [-32.39, -25.52] holds=True
- trail 25% 60m: dropped=-100 -> -34.12; dropped=0 -> -32.46; LOSO [-36.16, -29.08] holds=True
- time exit 4h, no stop: dropped=-100 -> -69.74; dropped=0 -> -59.37; LOSO [-73.61, -62.64] holds=True
- TP40/SL25 4h: dropped=-100 -> -25.8; dropped=0 -> -29.69; LOSO [-30.21, -27.39] holds=True
- current TP40/SL25 60m: dropped=-100 -> -27.41; dropped=0 -> -27.41; LOSO [-28.87, -26.18] holds=True
- ATR 3.0x stop, TP40 60m: dropped=-100 -> -29.59; dropped=0 -> -29.22; LOSO [-30.77, -28.23] holds=True
- ATR 2.0x stop, TP40 60m: dropped=-100 -> -25.1; dropped=0 -> -24.73; LOSO [-26.19, -23.6] holds=True
