# eval-3 instrument report (eval-2 records, cap=global, ratio=[0.5, 2.0])

**Status:** REVIEW MILESTONE REACHED: all four section-7 conditions pass

## Funnel (tracked metric)

- young 1711 -> matched 233 (13.6%) -> complete pairs 139  | baseline: 1711 -> 266 (15.5%) -> 161
- distinct mints: young 1711, mature 215 (from 726 mature outcome rows)
- most-used comparator mints: [('14coJKKEShg6ZaSKggQjubtKsCjWUZBWRa2v3E5ypump', 2), ('22JKmY9YZfnQfb3pGYb6hctL5Jyvv3zhL3nQ8oyNuoYp', 2), ('2L9RzqPSwbRy7WaN7Qq1Dsq6ZjAU1t56bvFBafq8pump', 2), ('2va3NUJtEcPemDYg2N1RgA79rPKGTGGJKo3gTY5zpump', 2), ('34DXEU2ttEtBSb1TqGJm7izgvYTTkqKcCoiNWdPDpump', 2)]

## Headline (young - mature, after costs, unit = scan)

- -27.41 points, 95% CI (-38.13, -16.78), 139 pairs in 90 scans; scans negative 64/90; pairs young worse 72.7%
- leave-one-scan-out: min -28.87 (drop 20261117T025733), max -26.18 (drop 20261127T075447); direction holds in all: True

## Per regime (floor 10 pairs)

| regime | pairs | scans | mean | 95% CI |
|---|---|---|---|---|
| GREEN | 12 | 8 | -51.36 | (-85.34, -12.82) |
| NEUTRAL | 75 | 50 | -22.97 | (-36.99, -8.78) |
| RED | 41 | 25 | -34.3 | (-51.19, -16.51) |
| DEEP_RED | 11 | 7 | -7.19 | (-49.64, 33.17) |

## Drop-rate sensitivity

- young: 246 unknown + 84 unreliable of 1711 = 19.3%
- mature: 52 unknown + 0 unreliable of 726 = 7.2%
- headline with dropped = -100: -15.82 points, CI (-26.95, -3.87), 225 pairs / 122 scans
- headline with dropped = 0: -21.83 points, CI (-29.67, -14.13), 225 pairs / 122 scans

## Section 7 (all four required for the review string)

- [x] 1 scan mean <= -10 and CI excludes 0
- [x] 2 young worse in >= 66% of pairs
- [x] 3 direction holds leaving out any one scan
- [x] 4 direction holds in every regime with >= 10 pairs

## Control arm (random token aged >= 3h, same scan and liquidity band, seed 11)

- young tokens with a control draw: 413
- young - random_mature: -27.33 points, CI (-36.41, -18.42), 245 pairs / 112 scans
- selected_mature - random_mature: -3.32 points, CI (-26.18, 17.69), 5 pairs / 4 scans
