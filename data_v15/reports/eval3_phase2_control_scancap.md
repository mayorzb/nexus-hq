# eval-3 instrument report (eval-2 records, cap=scan, ratio=[0.5, 2.0])

**Status:** REVIEW MILESTONE REACHED: all four section-7 conditions pass

## Funnel (tracked metric)

- young 1711 -> matched 266 (15.5%) -> complete pairs 161  | baseline: 1711 -> 266 (15.5%) -> 161
- distinct mints: young 1711, mature 215 (from 726 mature outcome rows)
- most-used comparator mints: [('5tCju6YNxHq5zrA6tGndr6F7TK42mpUFmeE31cSFpump', 28), ('Tm2iqbxYjKpW8xCMe6q1xUraNMNzcG5xMztAir3pump', 10), ('FSkyjfqB26u6c2GSgpACrjbxp9yQAR8rutxprVNppump', 4), ('2va3NUJtEcPemDYg2N1RgA79rPKGTGGJKo3gTY5zpump', 3), ('14coJKKEShg6ZaSKggQjubtKsCjWUZBWRa2v3E5ypump', 2)]

## Headline (young - mature, after costs, unit = scan)

- -27.44 points, 95% CI (-37.76, -17.13), 161 pairs in 102 scans; scans negative 72/102; pairs young worse 72.7%
- leave-one-scan-out: min -28.72 (drop 20261117T025733), max -26.35 (drop 20261111T165905); direction holds in all: True

## Per regime (floor 10 pairs)

| regime | pairs | scans | mean | 95% CI |
|---|---|---|---|---|
| GREEN | 13 | 9 | -49.74 | (-91.3, -6.65) |
| NEUTRAL | 96 | 61 | -23.66 | (-36.23, -10.55) |
| RED | 41 | 25 | -34.3 | (-51.19, -16.51) |
| DEEP_RED | 11 | 7 | -7.19 | (-49.64, 33.17) |

## Drop-rate sensitivity

- young: 246 unknown + 84 unreliable of 1711 = 19.3%
- mature: 52 unknown + 0 unreliable of 726 = 7.2%
- headline with dropped = -100: -17.97 points, CI (-27.48, -7.06), 256 pairs / 140 scans
- headline with dropped = 0: -21.42 points, CI (-28.57, -13.77), 256 pairs / 140 scans

## Section 7 (all four required for the review string)

- [x] 1 scan mean <= -10 and CI excludes 0
- [x] 2 young worse in >= 66% of pairs
- [x] 3 direction holds leaving out any one scan
- [x] 4 direction holds in every regime with >= 10 pairs

## Control arm (random token aged >= 3h, same scan and liquidity band, seed 11)

- young tokens with a control draw: 413
- young - random_mature: -27.33 points, CI (-36.41, -18.42), 245 pairs / 112 scans
- selected_mature - random_mature: 11.66 points, CI (-17.91, 45.96), 6 pairs / 5 scans
