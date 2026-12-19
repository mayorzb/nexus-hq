# First-minutes test: DRAFT decisions (19 Dec 2026). NOT a pre-registration.

Registration waits for three inputs: the population answer, the slippage-tax numbers, and the exit multiplier.

| Item | Decision (owner, 19 Dec 20:06) | Status |
| --- | --- | --- |
| Population | Pump.fun pre-graduation pools: GeckoTerminal indexes them as dex id `pump-fun` (separate from `pumpswap`, post-graduation); CoinGecko documents OHLCV from token creation. CONFIRMED BY DATA 19 Dec 20:17-20:24 UTC: 8 of 8 new pump-fun pools (20-38 s old) were listed by GeckoTerminal and got a Jupiter quote routed through the Pump.fun curve. The free new-pools page returns at most 20 pools per page, so the population is a sample of launches, not all of them. | ANSWERED: YES |
| Latency | 60 s after the signal, pinned ("executable at $50 by hand"). No sensitivity sweep; revisit only if calibration shows fills wildly off. | PINNED |
| Entry haircut | Until the haircut stop: 2x model impact + measured slippage tax (owner, 19 Dec 20:06). AT the stop (rule recorded 19 Dec 22:05, before any v3 value): report the real median actual impact next to the model median, and set the entry haircut to the 75th percentile of haircut-eligible actual impact (the real figure plus a margin). This REPLACES the blind 2x rule. Expected: 2x may prove too harsh on curve pools once virtual reserves are right; that is the 2x being set on the wrong reserve base, not a moved goalpost. | rule PINNED; value at stop |
| Exit haircut | Entry haircut x 1.5, set by principle (selling into thinner books after launch), UNCALIBRATED. Exit quotes logged opportunistically; a failed exit quote is kept as exit_uncalibrated, never dropped. The haircut stays principle-set unless n >= 30 clean exit quotes; a smaller exit sample never sets it. | PINNED, uncalibrated |
| Failure tax | DEFERRED: dropped, failed or sandwiched transactions need inclusion data, which quotes cannot give. Not modelled; any positive result needs a live-quote shadow test before money. | DEFERRED |
| Route gone | No sellable route at signal = not tradeable (excluded and counted); route disappears during the hold = -100%. | PINNED |
| Kill rule | Negative after costs at 100 trades = stop; written before the first backfill. | to be filed |

Model status: the curve formula (constant product on virtual reserves, 30 SOL + real SOL) has ONE confirming data
point (v1, 19 Dec). It is a formula that is roughly right, NOT a calibrated model; calibration needs the v2 sample.

Calibration v3 (19 Dec 2026 ~22:15 UTC, launch_calib.py -> data_v15/launch_calib_v3.csv). Rules fixed in code
before the sample counts (owner, 19 Dec 22:05):
- Stops: haircut verdict at 40 eligible pairs; formula check at 40; exit calibration at 30. Nothing is read before its
  stop: scripts/launch_calib_verdict.py prints counts only until then. No harness change mid-sample; a change starts
  a new file and a new count.
- Clean pair (haircut job): both entry quotes returned tokens; quotes <= 1000 ms apart; same route on the $1 and $50
  quotes; actual impact >= -0.5%. Formula job (stricter): also slot_delta 0 or 1, route = the Pump.fun curve alone, model
  computable. Exit job: haircut-clean and the exit quote succeeded. Each row is tagged with its jobs (`jobs`) and the
  reasons it was excluded (`excluded_because`); formula discards never shrink the haircut sample.
- Slippage-tax signal from the same rows: slippage_tax_pct = actual - model impact; tax_material = 1 above 1.0 point.
- Rows in launch_calib_v2.csv (21:32-~22:15 UTC) are EXCLUDED: no ref_route, so the route rule cannot be checked.

Calibration harness v2 (19 Dec 2026, launch_calib.py -> data_v15/launch_calib_v2.csv): $1 Jupiter quote as spot
reference only (never a cost), $50 quote immediately after, actual impact derived from the two quotes (Jupiter's
priceImpactPct is logged, never used), pair guard (quotes more than 1 s apart -> pair_drift, excluded), model impact
from the Pump.fun virtual-reserve convention, exit quote with one retry on HTTP 429 and the HTTP code recorded.
v1 rows (data_v15/launch_calib.csv, 8 pools, GeckoTerminal spot as reference) are EXCLUDED from calibration.

Calibration harness v1: `launch_calib.py`, run after every scan; output `data_v15/launch_calib.csv`
(signal-time spot, reserves, implied impact, Jupiter actual quote, opportunistic exit quote, timestamps).
