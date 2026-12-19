# Front B forensic, 19 Dec 2026 (eval-5 addendum 7) - EXPLORATORY

Reproduce: `python3 scripts/front_b_forensic.py --data data_v15 --until 2026-12-19T20:00`
(data as of the commit that adds this file).

Front B forensic (exploratory, split after the fact), labels/sightings in data_v15, until 2026-12-19T20:00
60-min horizon, one trade per mint per 24h. Medians unless stated. ch_h1 = price change in the hour before the signal (from the feed).

| Group | n | gross median % | net median % | net mean % | stops | TPs | ch_h1 median % | cost median pts | liquidity median $ | mcap median $ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pre-Front B, all (all 24h+) | 81 | -0.3 | -2.6 | -2.2 | 0 | 1 | 0.0 | 2.3 | 339,601 | 5,904,132 |
| Front B, 24h+ | 6 | -2.6 | -4.8 | -9.3 | 1 | 0 | 0.7 | 2.3 | 211,390 | 917,738 |
| Front B, 3-24h | 20 | -17.3 | -19.9 | -13.8 | 10 | 4 | 27.6 | 2.8 | 31,763 | 227,024 |
| Front B, 3-24h, ch_h1 > +20% | 12 | -25.8 | -28.7 | -13.4 | 7 | 2 | 100.2 | 2.9 | 29,734 | 205,590 |
| Front B, 3-24h, ch_h1 <= +20% | 8 | -4.4 | -7.0 | -14.5 | 3 | 2 | 4.4 | 2.7 | 37,326 | 228,640 |
| Front B, all | 26 | -4.7 | -7.4 | -12.8 | 11 | 4 | 18.0 | 2.7 | 36,723 | 244,247 |

Mechanism: Front B moved deep-check slots from old tokens to 3-24h tokens. Those were tiny pools (median liquidity
about $32k, market cap about $0.23M vs $340k / $5.9M before), about half (12 of 20) were already up more than 20% in
the hour before the signal with a median run-up of +100%, and round-trip costs rose to 2.8-2.9 points on the thin
liquidity. The loss came from entries (before-cost 60-min median -17.3% in the 3-24h group, stops hit on 10 of 20),
not from exits.

Caveat: n = 20 in the 3-24h group, and every split in the table was chosen AFTER the Front B results were seen.
Exploratory only. Fit: matches the earlier chase finding (6 tokens up more than 100% in the hour before entry all
lost, median worst dip -77.4%; addendum 3, also exploratory).

What this does NOT show: that tokens younger than 24h are worse because of age. The 3-24h group is confounded by
prior-hour run-up. The 3-24h tokens NOT up more than 20% in the prior hour (n = 8) have not been tested as a group.
The 3h age rule (H1) therefore gets no support from Front B: its evidence remains "not validated" plus this
confounded result.
