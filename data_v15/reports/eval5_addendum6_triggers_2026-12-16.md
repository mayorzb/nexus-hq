# eval-5 addendum 6: entry-trigger arms (archive, offline)

Population: 276 mints (eval-5 aged_first, GREEN+NEUTRAL, entry exists). Exit: trail 15%, 240 min.

| Row | n | fired | mean net (scan-weighted) [95% CI] | mean (n-weighted) | median | hit | big loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sighting entry, all mints | 256 |  | -8.2 (-10.86, -5.2) | -6.5 | -4.08 | 18.4% | 14.5% |
| BO breakout | 135 | 170 | -8.24 (-12.78, -4.23) | -7.75 | -5.08 | 14.1% | 11.1% |
|   same mints, sighting entry | 159 |  | -4.75 (-9.54, 0.34) | -3.4 | -2.89 | 22.6% | 8.2% |
| AS activity surge (proxy) | 63 | 70 | -2.94 (-5.47, 0.08) | -3.72 | -2.8 | 22.2% | 1.6% |
|   same mints, sighting entry | 66 |  | -3.02 (-8.17, 5.06) | -2.57 | -2.99 | 19.7% | 4.5% |

Verdict BO: NO EDGE
Verdict AS: NO EDGE
Run: 16 Dec 2026 after the addendum 6 merge (3a6d041); code entry_trigger.py at that commit; archive = 56 release assets,
all sha256-verified against candles24/assets.csv (1,081 windows). "fired" = trigger hit; n = trades with a valid entry
and a scorable end. The same-mint comparators include mints whose triggered trade was unscorable, so they are close
but not exact pairs.
