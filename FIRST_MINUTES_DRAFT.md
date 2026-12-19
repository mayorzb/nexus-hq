# First-minutes test: DRAFT decisions (19 Dec 2026). NOT a pre-registration.

Registration waits for three inputs: the population answer, the slippage-tax numbers, and the exit multiplier.

| Item | Decision (owner, 19 Dec 20:06) | Status |
| --- | --- | --- |
| Population | Pump.fun pre-graduation pools: GeckoTerminal indexes them as dex id `pump-fun` (separate from `pumpswap`, post-graduation); CoinGecko documents OHLCV from token creation. The free new-pools page returns at most 20 pools per page, so the population is a sample of launches, not all of them. | ANSWERED 19 Dec |
| Latency | 60 s after the signal, pinned ("executable at $50 by hand"). No sensitivity sweep; revisit only if calibration shows fills wildly off. | PINNED |
| Entry haircut | 2x model impact (constant product on pool reserves) + the MEASURED slippage tax (Jupiter quote vs model, from launch_calib.py). The verdict uses both. | tax: MEASURING |
| Exit haircut | Entry haircut x 1.5, set by principle (selling into thinner books after launch), UNCALIBRATED. Exit quotes logged opportunistically; calibrate only if n >= ~30. | PINNED, uncalibrated |
| Failure tax | DEFERRED: dropped, failed or sandwiched transactions need inclusion data, which quotes cannot give. Not modelled; any positive result needs a live-quote shadow test before money. | DEFERRED |
| Route gone | No sellable route at signal = not tradeable (excluded and counted); route disappears during the hold = -100%. | PINNED |
| Kill rule | Negative after costs at 100 trades = stop; written before the first backfill. | to be filed |

Calibration harness v1: `launch_calib.py`, run after every scan; output `data_v15/launch_calib.csv`
(signal-time spot, reserves, implied impact, Jupiter actual quote, opportunistic exit quote, timestamps).
