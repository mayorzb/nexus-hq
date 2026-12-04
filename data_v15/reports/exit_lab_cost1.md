# Exit lab (pairs = 161, cost x1.0, cap = scan)

- replay of the current policy reproduces the recorded 60m net (to 0.01) for 322/322 arms
- variants tested this run: 9

| policy | mature mean [CI] | mature hit% | mature big-loss% | young mean | young hit% | young-mature [CI] | young worse scans | n pairs | dropped |
|---|---|---|---|---|---|---|---|---|---|
| trail 15% 4h | 1.29 (-7.23, 14.47) | 34.6 | 16.0 | -38.63 | 5.8 | -39.72 (-54.63, -27.2) | 79/96 | 150 | mature unknown 5, young unknown 5, young unreliable 1 |
| trail 25% 4h | -0.97 (-9.79, 11.54) | 33.1 | 36.4 | -42.95 | 7.7 | -41.96 (-55.62, -28.96) | 79/95 | 148 | mature unknown 7, young unknown 5, young unreliable 1 |
| trail 15% 60m | -1.66 (-8.59, 8.16) | 28.0 | 15.5 | -33.41 | 8.2 | -31.75 (-45.61, -19.07) | 82/102 | 158 | young unknown 3 |
| time exit 4h, no stop | -1.96 (-13.95, 16.54) | 35.7 | 34.4 | -74.34 | 6.5 | -72.27 (-92.82, -56.37) | 81/91 | 134 | mature unknown 7, young unknown 21, young unreliable 1 |
| trail 25% 60m | -2.11 (-9.93, 8.27) | 26.1 | 28.6 | -36.91 | 11.4 | -34.8 (-48.67, -20.75) | 81/102 | 158 | young unknown 3 |
| TP40/SL25 4h | -3.57 (-9.27, 2.24) | 38.3 | 38.3 | -33.18 | 25.6 | -29.04 (-40.01, -18.21) | 70/98 | 153 | mature unknown 7, young unreliable 1 |
| current TP40/SL25 60m | -6.72 (-11.09, -2.25) | 28.6 | 26.7 | -34.16 | 25.5 | -27.44 (-37.76, -17.13) | 72/102 | 161 | - |
| ATR 3.0x stop, TP40 60m | -7.67 (-11.84, -3.33) | 21.7 | 19.9 | -37.71 | 28.8 | -30.07 (-40.67, -19.51) | 74/102 | 160 | young unknown 1; ATR fallback 39 |
| ATR 2.0x stop, TP40 60m | -8.87 (-12.62, -5.0) | 16.8 | 22.4 | -34.35 | 26.2 | -25.48 (-35.34, -15.75) | 72/102 | 160 | young unknown 1; ATR fallback 39 |
| time exit 24h, no stop | not computable: archive ends ~4.2h after t0 | | | | | | | | |
| TP40/SL25 24h | not computable: archive ends ~4.2h after t0 | | | | | | | | |
| no exit, hold to 24h close | not computable: archive ends ~4.2h after t0 | | | | | | | | |

Sensitivity (young-mature with every dropped arm imputed):

- trail 15% 4h: dropped=-100 -> -39.14; dropped=0 -> -37.67; LOSO [-41.02, -34.89] holds=True
- trail 25% 4h: dropped=-100 -> -40.21; dropped=0 -> -39.72; LOSO [-43.68, -37.64] holds=True
- trail 15% 60m: dropped=-100 -> -32.15; dropped=0 -> -30.68; LOSO [-33.83, -27.78] holds=True
- time exit 4h, no stop: dropped=-100 -> -70.8; dropped=0 -> -61.32; LOSO [-74.47, -64.97] holds=True
- trail 25% 60m: dropped=-100 -> -35.23; dropped=0 -> -33.76; LOSO [-37.03, -30.8] holds=True
- TP40/SL25 4h: dropped=-100 -> -26.5; dropped=0 -> -29.93; LOSO [-30.4, -27.92] holds=True
- current TP40/SL25 60m: dropped=-100 -> -27.44; dropped=0 -> -27.44; LOSO [-28.72, -26.35] holds=True
- ATR 3.0x stop, TP40 60m: dropped=-100 -> -30.2; dropped=0 -> -29.87; LOSO [-31.24, -29.01] holds=True
- ATR 2.0x stop, TP40 60m: dropped=-100 -> -25.69; dropped=0 -> -25.37; LOSO [-26.66, -24.38] holds=True
