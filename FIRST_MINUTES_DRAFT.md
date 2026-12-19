# First-minutes test: DRAFT decisions (19 Dec 2026). NOT a pre-registration.

Registration waits for three inputs: the population answer, the slippage-tax numbers, and the exit multiplier.

| Item | Decision (owner, 19 Dec 20:06) | Status |
| --- | --- | --- |
| Population | Pump.fun pre-graduation pools: GeckoTerminal indexes them as dex id `pump-fun` (separate from `pumpswap`, post-graduation); CoinGecko documents OHLCV from token creation. CONFIRMED BY DATA 19 Dec 20:17-20:24 UTC: 8 of 8 new pump-fun pools (20-38 s old) were listed by GeckoTerminal and got a Jupiter quote routed through the Pump.fun curve. The free new-pools page returns at most 20 pools per page, so the population is a sample of launches, not all of them. | ANSWERED: YES |
| Latency | 60 s after the signal, pinned ("executable at $50 by hand"). No sensitivity sweep; revisit only if calibration shows fills wildly off. | PINNED |
| Entry haircut | 2x model impact (constant product on pool reserves) + the MEASURED slippage tax (Jupiter quote vs model, from launch_calib.py). The verdict uses both. | tax: MEASURING |
| Exit haircut | Entry haircut x 1.5, set by principle (selling into thinner books after launch), UNCALIBRATED. Exit quotes logged opportunistically; a failed exit quote is kept as exit_uncalibrated, never dropped. The haircut stays principle-set unless n >= 30 clean exit quotes; a smaller exit sample never sets it. | PINNED, uncalibrated |
| Failure tax | DEFERRED: dropped, failed or sandwiched transactions need inclusion data, which quotes cannot give. Not modelled; any positive result needs a live-quote shadow test before money. | DEFERRED |
| Route gone | No sellable route at signal = not tradeable (excluded and counted); route disappears during the hold = -100%. | PINNED |
| Kill rule | Negative after costs at 100 trades = stop; written before the first backfill. | to be filed |

Model status: the curve formula (constant product on virtual reserves, 30 SOL + real SOL) has ONE confirming data
point (v1, 19 Dec). It is a formula that is roughly right, NOT a calibrated model; calibration needs the v2 sample.

Calibration harness v2 (19 Dec 2026, launch_calib.py -> data_v15/launch_calib_v2.csv): $1 Jupiter quote as spot
reference only (never a cost), $50 quote immediately after, actual impact derived from the two quotes (Jupiter's
priceImpactPct is logged, never used), pair guard (quotes more than 1 s apart -> pair_drift, excluded), model impact
from the Pump.fun virtual-reserve convention, exit quote with one retry on HTTP 429 and the HTTP code recorded.
v1 rows (data_v15/launch_calib.csv, 8 pools, GeckoTerminal spot as reference) are EXCLUDED from calibration.

Calibration harness v1: `launch_calib.py`, run after every scan; output `data_v15/launch_calib.csv`
(signal-time spot, reserves, implied impact, Jupiter actual quote, opportunistic exit quote, timestamps).
