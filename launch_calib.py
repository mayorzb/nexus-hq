"""Launch-minutes fill calibration, v1 (19 Dec 2026). Quotes only, no wallet, no trades. Run after each scan.

    python3 launch_calib.py --data data_v15

Purpose: measure the slippage tax for the first-minutes test BEFORE it is registered. For new Pump.fun pre-graduation
pools (GeckoTerminal dex id pump-fun) seen in the latest new-pools page, at signal time (= when this script sees the
pool; no latency buckets in v1) it records:
  - signal-time quote: GeckoTerminal spot price (base_token_price_usd) and SOL price (quote_token_price_usd);
  - signal-time reserves: GeckoTerminal reserve_in_usd, and DexScreener liquidity.quote (SOL side) when it has one;
  - implied impact of a $50 buy from those reserves, constant product: d / (R + d), d = $50, R = quote-side reserve
    in USD (DexScreener quote side if present, else half of GeckoTerminal reserve_in_usd); impact_src says which;
  - actual quote: Jupiter $50 SOL -> token; actual_cost_pct = effective price / spot - 1 (percent), Jupiter's own
    priceImpactPct and the route labels beside it;
  - exit, opportunistic (uncalibrated in v1): Jupiter token -> SOL for the bought amount, exit_cost_pct vs spot;
  - timestamps. No route -> status no_route (the test scores route-gone as -100%; here it is only counted).
Slippage tax = actual_cost_pct - implied_impact_pct (computed in analysis, not here). Failure tax (dropped or
sandwiched transactions) is NOT measurable from quotes: it needs inclusion data, and is deferred.
Never fails the session: problems become rows with status error, exit code 0. Append-only data_v15/launch_calib.csv.
"""
import argparse, csv, os, sys, time, urllib.error
from datetime import datetime, timezone

import fill_test as ft

GT = "https://api.geckoterminal.com/api/v2"
DS = "https://api.dexscreener.com/tokens/v1/solana/{mints}"
WSOL = "So11111111111111111111111111111111111111112"
DEX = "pump-fun"                  # pre-graduation Pump.fun bonding curve (PumpSwap = post-graduation, out of v1 scope)
SIZE_USD = 50.0
MAX_PER_SCAN = 8                  # newest first; Jupiter: 2 calls each
COLS = ["logged_at", "pool", "mint", "dex_id", "pool_created_at", "age_s", "spot_px_usd", "sol_usd", "reserve_usd",
        "ds_quote_reserve_sol", "implied_impact_pct", "impact_src", "lamports_in", "decimals", "tokens_out",
        "eff_px_usd", "actual_cost_pct", "jup_impact_pct", "route", "lamports_back", "exit_cost_pct", "status",
        "detail"]


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def new_pools(get):
    """-> list of dicts for pump-fun pools on the first new-pools page, newest first."""
    d = get(f"{GT}/networks/solana/new_pools?include=base_token,quote_token,dex&page=1")
    toks = {t["id"]: t.get("attributes") or {} for t in d.get("included") or [] if t.get("type") == "token"}
    out = []
    for p in d.get("data") or []:
        rel = p.get("relationships") or {}
        dex = ((rel.get("dex") or {}).get("data") or {}).get("id")
        if dex != DEX:
            continue
        a = p.get("attributes") or {}
        bid = ((rel.get("base_token") or {}).get("data") or {}).get("id", "")
        qid = ((rel.get("quote_token") or {}).get("data") or {}).get("id", "")
        if not qid.endswith(WSOL):
            continue
        out.append({"pool": a.get("address"), "mint": bid.split("_", 1)[-1], "dex_id": dex,
                    "created": a.get("pool_created_at") or "", "spot": f(a.get("base_token_price_usd")),
                    "sol_usd": f(a.get("quote_token_price_usd")), "reserve_usd": f(a.get("reserve_in_usd")),
                    "decimals": (toks.get(bid) or {}).get("decimals")})
    out.sort(key=lambda x: x["created"], reverse=True)
    return out


def ds_quote_reserves(get, pools):
    """pool address -> SOL-side liquidity from DexScreener, when it reports one (often absent on bonding curves)."""
    mints = [p["mint"] for p in pools]
    out = {}
    if not mints:
        return out
    try:
        for pr in get(DS.format(mints=",".join(mints[:30]))) or []:
            q = f((pr.get("liquidity") or {}).get("quote"))
            if q and (pr.get("quoteToken") or {}).get("address") == WSOL:
                out[pr.get("pairAddress")] = q
    except (urllib.error.URLError, TimeoutError, ValueError, TypeError, KeyError):
        pass
    return out


def implied_impact(ds_sol, sol_usd, reserve_usd):
    if ds_sol and sol_usd:
        r, src = ds_sol * sol_usd, "ds_quote"
    elif reserve_usd:
        r, src = reserve_usd / 2, "gt_half_reserve"
    else:
        return "", ""
    return round(100 * SIZE_USD / (r + SIZE_USD), 4), src


def run(data, get=ft.http_json, sleep=time.sleep, clock=time.time):
    rows = []
    path = os.path.join(data, "launch_calib.csv")
    seen = set()
    if os.path.exists(path):
        with open(path, newline="") as fh:
            seen = {r["pool"] for r in csv.DictReader(fh)}
    try:
        pools = [p for p in new_pools(get) if p["pool"] and p["pool"] not in seen][:MAX_PER_SCAN]
    except (urllib.error.URLError, TimeoutError, ValueError, TypeError, KeyError) as e:
        now = clock()
        rows = [{**{k: "" for k in COLS}, "logged_at": datetime.fromtimestamp(now, timezone.utc).isoformat(
            timespec="seconds"), "status": "error", "detail": f"new_pools failed: {type(e).__name__} {str(e)[:80]}"}]
        pools = []
    dsq = ds_quote_reserves(get, pools)
    for p in pools:
        now = clock()
        row = {k: "" for k in COLS}
        created = p["created"]
        try:
            age = int(now - datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()) if created else ""
        except ValueError:
            age = ""
        imp, src = implied_impact(dsq.get(p["pool"]), p["sol_usd"], p["reserve_usd"])
        row.update(logged_at=datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="seconds"), pool=p["pool"],
                   mint=p["mint"], dex_id=p["dex_id"], pool_created_at=created, age_s=age,
                   spot_px_usd=p["spot"] or "", sol_usd=p["sol_usd"] or "", reserve_usd=p["reserve_usd"] or "",
                   ds_quote_reserve_sol=dsq.get(p["pool"], ""), implied_impact_pct=imp, impact_src=src,
                   decimals=p["decimals"] if p["decimals"] is not None else "")
        if not (p["spot"] and p["sol_usd"] and p["decimals"] is not None):
            rows.append(dict(row, status="error", detail="missing spot, SOL price or decimals"))
            continue
        lamports = int(SIZE_USD / p["sol_usd"] * 1e9)
        row["lamports_in"] = lamports
        try:
            q = get(f"{ft.JUP}/swap/v1/quote?inputMint={WSOL}&outputMint={p['mint']}&amount={lamports}"
                    f"&slippageBps=1000")
        except urllib.error.HTTPError as e:
            rows.append(dict(row, status="no_route" if e.code in (400, 404) else "error",
                             detail=f"buy quote HTTP {e.code}"))
            continue
        except (urllib.error.URLError, TimeoutError, ValueError, TypeError) as e:
            rows.append(dict(row, status="error", detail=f"buy quote: {type(e).__name__} {str(e)[:60]}"))
            continue
        try:
            out = int(q["outAmount"])
        except (KeyError, TypeError, ValueError):
            rows.append(dict(row, status="no_route", detail=str(q.get("error") or q.get("errorCode") or "")[:80]))
            continue
        tokens = out / 10 ** int(p["decimals"])
        eff = SIZE_USD / tokens if tokens else None
        route = "+".join(((s.get("swapInfo") or {}).get("label") or "?") for s in q.get("routePlan") or [])
        row.update(tokens_out=out, eff_px_usd=f"{eff:.12g}" if eff else "",
                   actual_cost_pct=round(100 * (eff / p["spot"] - 1), 4) if eff else "",
                   jup_impact_pct=round(100 * float(q.get("priceImpactPct") or 0), 4), route=route[:80])
        sleep(0.6)
        try:
            back = int(get(f"{ft.JUP}/swap/v1/quote?inputMint={p['mint']}&outputMint={WSOL}&amount={out}"
                           f"&slippageBps=1000")["outAmount"])
            row.update(lamports_back=back,
                       exit_cost_pct=round(100 * (1 - (back / 1e9 * p["sol_usd"]) / (tokens * p["spot"])), 4))
            rows.append(dict(row, status="ok"))
        except (urllib.error.URLError, TimeoutError, ValueError, TypeError, KeyError) as e:
            rows.append(dict(row, status="ok_no_exit", detail=f"exit quote: {type(e).__name__}"[:80]))
        sleep(0.6)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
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
    except (OSError, ValueError, KeyError) as e:
        print(f"::warning::launch calibration skipped: {type(e).__name__}: {e}")
        return 0
    st = {}
    for r in rows:
        st[r["status"]] = st.get(r["status"], 0) + 1
    print(f"launch calib: {len(rows)} pool(s) {st}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
