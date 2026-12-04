"""Fill test (prospective, paper only): how far is the protocol's paper fill from a real executable quote?

    python3 fill_test.py [--n 20] [--seed 17] [--out fill_test.json]

1. Signal time T: take Solana pools from GeckoTerminal trending + top pools; keep pools whose BASE token is not a
   quote token, liquidity >= $15k and pool age >= 3h (the scanner's mature population); pick --n with a seeded sample.
2. At T + 2 min (the protocol's entry minute) ask Jupiter for: BUY $50 (USDC -> token) and SELL that amount back
   (token -> USDC), slippage 10% (same as the scanner's sell check). Quote time is logged per token.
3. At T + 10 min fetch GeckoTerminal 1-minute candles. Paper entry = HIGH of the first candle starting at or after
   T + 2 min (protocol rule). Also the OPEN of that candle, and the candle that contains the quote time.
4. Report per token and in aggregate:
     entry divergence  = (paper_high - jupiter_buy_price) / jupiter_buy_price, in %
     open divergence   = (candle_open - jupiter_buy_price) / jupiter_buy_price, in %
     quoted round trip = 100 x (1 - USDC back / 50) vs the modelled rt_cost_pct (est_costs + 1.0% buffer)
Positive entry divergence = the paper fill is WORSE than an executable quote (paper pays more).
No wallet, no keys, no transactions: quotes only. Needs open network.
"""
import argparse, json, random, statistics as st, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

GT = "https://api.geckoterminal.com/api/v2"
JUP = "https://lite-api.jup.ag"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
QUOTES = {"So11111111111111111111111111111111111111112", USDC, "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"}
SIZE_USD, MIN_LIQ, MIN_AGE_H, BUFFER = 50, 15_000, 3.0, 1.0


def http_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "nexus-fill-test/1", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def pick_signals(get, now, n, seed, sleep=time.sleep):
    cands = {}
    for url in (f"{GT}/networks/solana/trending_pools?duration=6h", f"{GT}/networks/solana/pools"):
        for p in (get(url).get("data") or []):
            a = p.get("attributes") or {}
            tid = (((p.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "")
            mint = tid.split("_", 1)[1] if tid.startswith("solana_") else ""
            liq = float(a.get("reserve_in_usd") or 0)
            created = a.get("pool_created_at")
            if not mint or mint in QUOTES or liq < MIN_LIQ or not created:
                continue
            age_h = (now - datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()) / 3600
            if age_h >= MIN_AGE_H and mint not in cands:
                cands[mint] = {"mint": mint, "pool": a.get("address"), "symbol": (a.get("name") or "").split(" / ")[0],
                               "liq_usd": round(liq), "age_h": round(age_h, 1)}
        sleep(6.5)
    pool = [cands[k] for k in sorted(cands)]
    return random.Random(seed).sample(pool, min(n, len(pool))), len(pool)


def decimals(get, mints):
    out = {}
    for k in range(0, len(mints), 100):
        for t in get(f"{JUP}/tokens/v2/search?query={','.join(mints[k:k + 100])}") or []:
            if t.get("id") in mints and t.get("decimals") is not None:
                out[t["id"]] = int(t["decimals"])
    return out


def quote(get, inp, out, amount):
    q = get(f"{JUP}/swap/v1/quote?inputMint={inp}&outputMint={out}&amount={int(amount)}&slippageBps=1000")
    return int(q["outAmount"]), float(q.get("priceImpactPct") or 0) * 100


def est_rt_cost(liq):
    try:
        import concept_scorer_v1_4 as legacy
        c = legacy.est_costs(liq, SIZE_USD)
        return round(c["round_trip_pct"] + BUFFER, 2) if c else None
    except (ImportError, KeyError, TypeError):
        return None


def run(n=20, seed=17, get=http_json, sleep=time.sleep, clock=time.time):
    T = clock()
    sig, n_pool = pick_signals(get, T, n, seed, sleep)
    dec = decimals(get, [s["mint"] for s in sig])
    sleep(max(0, T + 120 - clock()))                         # protocol entry minute
    for s in sig:
        s["quote_at"] = clock()
        if s["mint"] not in dec:
            s["error"] = "no decimals from Jupiter tokens search"
            continue
        try:
            got, imp = quote(get, USDC, s["mint"], SIZE_USD * 1e6)
            back, imp2 = quote(get, s["mint"], USDC, got)
        except (urllib.error.HTTPError, urllib.error.URLError, KeyError, ValueError, TimeoutError) as e:
            s["error"] = f"quote failed: {type(e).__name__} {str(e)[:60]}"
            continue
        s["jup_buy_px"] = SIZE_USD / (got / 10 ** dec[s["mint"]])
        s["quoted_rt_loss_pct"] = round(100 * (1 - back / (SIZE_USD * 1e6)), 2)
        s["model_rt_cost_pct"] = est_rt_cost(s["liq_usd"])
        s["impact_pct_buy_sell"] = (round(imp, 2), round(imp2, 2))
        sleep(0.6)
    sleep(max(0, T + 600 - clock()))
    for s in sig:
        if "jup_buy_px" not in s:
            continue
        try:
            d = get(f"{GT}/networks/solana/pools/{s['pool']}/ohlcv/minute?aggregate=1&limit=30"
                    f"&before_timestamp={int(T + 720)}&currency=usd")
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            s["error"] = f"candles failed: {type(e).__name__}"
            continue
        cs = sorted([float(x) for x in r[:5]] for r in ((d.get("data") or {}).get("attributes") or {}).get("ohlcv_list") or [])
        entry = next((c for c in cs if c[0] >= T + 120), None)
        if not entry or entry[0] - (T + 120) > 300:
            s["error"] = "no candle within 5 min of entry (thin pool)"
            continue
        qc = next((c for c in cs if c[0] <= s["quote_at"] < c[0] + 60), None)
        jp = s["jup_buy_px"]
        s["paper_high"], s["candle_open"] = entry[2], entry[1]
        s["entry_div_pct"] = round(100 * (entry[2] - jp) / jp, 2)
        s["open_div_pct"] = round(100 * (entry[1] - jp) / jp, 2)
        s["quote_minute_high_div_pct"] = round(100 * (qc[2] - jp) / jp, 2) if qc else None
        sleep(6.5)
    done = [s for s in sig if "entry_div_pct" in s]

    def agg(k):
        v = sorted(s[k] for s in done if s.get(k) is not None)
        return {"n": len(v), "median": round(st.median(v), 2), "p25": round(v[len(v) // 4], 2),
                "p75": round(v[(3 * len(v)) // 4], 2), "min": v[0], "max": v[-1]} if v else {"n": 0}
    gap = [s["quoted_rt_loss_pct"] - s["model_rt_cost_pct"] for s in done if s.get("model_rt_cost_pct") is not None]
    return {"signal_time": datetime.fromtimestamp(T, timezone.utc).isoformat(timespec="seconds"), "seed": seed,
            "eligible_pool": n_pool, "picked": len(sig), "complete": len(done),
            "entry_div_pct": agg("entry_div_pct"), "open_div_pct": agg("open_div_pct"),
            "quote_minute_high_div_pct": agg("quote_minute_high_div_pct"),
            "quoted_rt_loss_pct": agg("quoted_rt_loss_pct"),
            "quoted_minus_model_rt_pct": {"n": len(gap), "median": round(st.median(gap), 2)} if gap else {"n": 0},
            "rows": sig}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=17)
    ap.add_argument("--out", default="fill_test.json")
    a = ap.parse_args(argv)
    r = run(a.n, a.seed)
    json.dump(r, open(a.out, "w"), indent=1, sort_keys=True, default=str)
    for k in ("signal_time", "eligible_pool", "picked", "complete", "entry_div_pct", "open_div_pct",
              "quote_minute_high_div_pct", "quoted_rt_loss_pct", "quoted_minus_model_rt_pct"):
        print(f"{k}: {r[k]}")
    print("errors:", {s['symbol']: s['error'] for s in r["rows"] if s.get("error")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
