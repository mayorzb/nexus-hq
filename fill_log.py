"""eval-5 per-signal fill log (prospective, quotes only, no wallet). Run after each scan by scripts/run_session.sh.

    python3 fill_log.py --data data_v15

For every sighting in the LATEST scan that is in the eval-5 population (the mint's first liquid sighting aged >= 3h)
and in a GREEN or NEUTRAL scan: ask Jupiter for a $50 BUY (USDC -> token) and the SELL back (token -> USDC), and append
one row to data_v15/fill_log.csv (append-only). The paper fill (HIGH of the first 1-minute candle at or after t0 + 2 min)
comes later from the 24h candle archive; the analysis compares it with jup_buy_px, and also compares the high of the
candle that contains quote_at (same-minute check), because a scan takes a few minutes and the quote lands after t0 + 2.
Never fails the session: every problem is a typed row (status = error) and the exit code is 0.
"""
import argparse, csv, os, sys, time, urllib.error
from datetime import datetime, timezone

import candles24 as c24
import fill_test as ft

COLS = ["logged_at", "sighting_id", "scan_id", "mint", "pool", "t0", "weather", "liq_usd", "quote_at", "quote_lag_s",
        "decimals", "usdc_in", "tokens_out", "usdc_back", "jup_buy_px", "quoted_rt_loss_pct", "model_rt_cost_pct",
        "impact_buy_pct", "impact_sell_pct", "status", "detail"]
REGIMES = ("GREEN", "NEUTRAL")
MAX_PER_SCAN = 20                 # cap (eval-5 feeds add many signals); a seeded random sample keeps it unbiased
DECIMALS_URLS = ("https://lite-api.jup.ag/tokens/v2/search?query={q}", "https://api.jup.ag/tokens/v2/search?query={q}")


def decimals(get, mints):
    for tpl in DECIMALS_URLS:
        try:
            got = {t["id"]: int(t["decimals"]) for t in (get(tpl.format(q=",".join(mints))) or [])
                   if t.get("id") in mints and t.get("decimals") is not None}
            if got:
                return got, ""
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError) as e:
            err = f"{type(e).__name__}: {str(e)[:60]}"
            continue
        err = "empty result"
    return {}, err


def latest_signals(data):
    S = c24.read_csv(os.path.join(data, "sightings.csv"))
    if not S:
        return []
    last = max(s["scan_id"] for s in S)
    pop = {s["sighting_id"] for s in c24.aged_first(S)}
    sig = sorted((s for s in S if s["scan_id"] == last and s["sighting_id"] in pop and s.get("weather") in REGIMES),
                 key=lambda s: s["sighting_id"])
    if len(sig) > MAX_PER_SCAN:
        import random
        sig = sorted(random.Random(last).sample(sig, MAX_PER_SCAN), key=lambda s: s["sighting_id"])
    return sig


def run(data, get=ft.http_json, sleep=time.sleep, clock=time.time):
    sig = latest_signals(data)
    rows = []
    if not sig:
        return rows
    dec, derr = decimals(get, sorted({s["mint"] for s in sig}))
    for s in sig:
        t0 = c24.parse(s["seen_at"]).timestamp()
        wait = t0 + 120 - clock()
        if wait > 0:
            sleep(wait)                                   # never quote before the protocol's entry minute
        now = clock()
        row = {k: "" for k in COLS}
        row.update(logged_at=datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="seconds"),
                   sighting_id=s["sighting_id"], scan_id=s["scan_id"], mint=s["mint"], pool=s["pool"], t0=s["seen_at"],
                   weather=s["weather"], liq_usd=s["liq_usd"], quote_at=int(now), quote_lag_s=int(now - t0))
        if s["mint"] not in dec:
            rows.append(dict(row, status="error", detail=f"no decimals ({derr or 'mint not returned'})"))
            continue
        try:
            usdc_in = int(ft.SIZE_USD * 1e6)
            got, imp = ft.quote(get, ft.USDC, s["mint"], usdc_in)
            back, imp2 = ft.quote(get, s["mint"], ft.USDC, got)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, TypeError) as e:
            rows.append(dict(row, status="error", detail=f"quote failed: {type(e).__name__} {str(e)[:80]}"))
            continue
        liq = float(s["liq_usd"] or 0)
        rows.append(dict(row, decimals=dec[s["mint"]], usdc_in=usdc_in, tokens_out=got, usdc_back=back,
                         jup_buy_px=f"{ft.SIZE_USD / (got / 10 ** dec[s['mint']]):.12g}",
                         quoted_rt_loss_pct=round(100 * (1 - back / usdc_in), 3),
                         model_rt_cost_pct=ft.est_rt_cost(liq) if liq else "", impact_buy_pct=round(imp, 3),
                         impact_sell_pct=round(imp2, 3), status="ok"))
        sleep(0.6)
    path = os.path.join(data, "fill_log.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    a = ap.parse_args(argv)
    try:
        rows = run(a.data)
    except (OSError, ValueError, KeyError) as e:              # logged, never fatal to the scan session
        print(f"::warning::fill log skipped: {type(e).__name__}: {e}")
        return 0
    st = {}
    for r in rows:
        st[r["status"]] = st.get(r["status"], 0) + 1
    print(f"fill log: {len(rows)} signal(s) {st}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
