"""Launch-minutes fill calibration, v3 (19 Dec 2026). Quotes only, no wallet, no trades. Run after each scan.

    python3 launch_calib.py --data data_v15        -> appends data_v15/launch_calib_v3.csv

v3 = v2 measurement + the eligibility rules below, codified BEFORE the sample counts (owner, 19 Dec 22:05). Rows in
launch_calib_v2.csv (21:32-22:15 UTC) are EXCLUDED: they lack ref_route, so the route-match rule cannot be checked.

ELIGIBILITY (computed per row, never by hand; a row failing a rule is logged and excluded from that job only):
  haircut  (entry-haircut verdict): both entry quotes returned tokens; pair_delta_ms <= 1000; ref_route == buy_route;
           actual_impact_pct >= -0.5 (a $50 fill better than the $1 reference means the state moved: unreliable).
  formula  (virtual-reserve formula check, stricter): haircut-eligible AND slot_delta in {0, 1} (reserves static-ish:
           at most one block apart) AND the route is the Pump.fun curve alone AND the model could be computed.
  exit     (exit calibration): haircut-eligible AND the exit quote succeeded (after the one 429 retry).
  Formula discards never remove a row from the haircut sample; jobs are tagged independently in `jobs`.
STOPS (fixed now; no verdict is read before them; scripts/launch_calib_verdict.py refuses to print values earlier):
  haircut 40 eligible pairs; formula 40 eligible pairs; exit 30 eligible rows. No harness change mid-sample: a change
  starts a new file and a new count.
SLIPPAGE-TAX SIGNAL (from the same rows, no second harness): slippage_tax_pct = actual_impact_pct - model_impact_pct;
  tax_material = 1 when it exceeds 1.0 percentage point.

v1 (data_v15/launch_calib.csv, 8 rows, 19 Dec 20:17-20:24 UTC) is EXCLUDED from calibration: its reference price was
GeckoTerminal spot, which is stale for pools under a minute old (actual-vs-spot ranged -79% to +94%).

Population: new Pump.fun pre-graduation pools (GeckoTerminal dex id pump-fun, quote token WSOL), first new-pools page,
newest first, at most MAX_PER_SCAN per scan, each pool once ever.

Per pool, at signal time (= when this script sees it; no latency buckets in v2):
  1. REFERENCE: Jupiter quote of $1 of SOL -> token. Spot reference ONLY. Never part of any cost.
  2. BUY: Jupiter quote of $50 of SOL -> token, sent immediately after (no sleep between the two).
  3. PAIR GUARD: pair_delta_ms = wall time between the two quote responses; slot_delta from Jupiter's contextSlot.
     pair_delta_ms > 1000 -> status pair_drift (row kept, excluded from calibration: it measures drift, not impact).
  4. ACTUAL IMPACT, derived from the two quotes ourselves (Jupiter's priceImpactPct read 0 on half the v1 pools and is
     logged but never used):  actual_impact_pct = (lamports_50 / tokens_50) / (lamports_1 / tokens_1) - 1.
     Both legs pay the same percentage fee, so the fee cancels: this is price impact only.
  5. MODEL IMPACT (Pump.fun bonding curve). CONVENTION, do not "simplify" to plain constant product on pool reserves:
     the curve is constant product on VIRTUAL reserves, virtual SOL = 30 SOL + real SOL deposited, virtual tokens =
     1,073,000,000 - tokens sold, so k = 30 * 1.073e9 SOL*tokens stays constant along the curve (Pump.fun launch
     parameters as assumed on 19 Dec 2026; if Pump.fun changes them, K_PUMP must change).
     From the reference price p (SOL per token): virtual SOL x = sqrt(k * p);  model_impact_pct = 100 * d / (x + d),
     d = SOL spent on the $50 buy. GeckoTerminal reserve_in_usd is NOT used for the model (it is ambiguous on a curve);
     virt_sol_alt = 30 + reserve_usd / sol_usd is logged as a cross-check only.
     Slippage tax = actual_impact_pct - model_impact_pct (analysis, not here).
  6. EXIT (opportunistic, UNCALIBRATED; the test's exit haircut is set by principle, entry x 1.5, and is calibrated only
     if n >= 30 clean exit quotes): Jupiter token -> SOL for the bought amount, 1.5 s after the buy; one retry after 3 s
     on HTTP 429. If it still fails the row is KEPT with status exit_uncalibrated (never dropped: dropping would leave
     exits calibrated on survivors only). exit_cost_pct = 1 - SOL_back / (tokens_50 * p), p in SOL per raw unit.
Failure tax (dropped, failed or sandwiched transactions) is NOT measurable from quotes: deferred, needs inclusion data.
Never fails the session: problems become rows, exit code 0.
"""
import argparse, csv, math, os, sys, time, urllib.error
from datetime import datetime, timezone

import fill_test as ft

GT = "https://api.geckoterminal.com/api/v2"
WSOL = "So11111111111111111111111111111111111111112"
DEX = "pump-fun"
K_PUMP = 30.0 * 1_073_000_000            # SOL * tokens, Pump.fun bonding curve (see docstring item 5)
REF_USD, SIZE_USD = 1.0, 50.0
PAIR_MAX_MS = 1000
EXIT_GAP_S, RETRY_WAIT_S = 1.5, 3.0
MAX_PER_SCAN = 8
OUT = "launch_calib_v3.csv"
STOP_N = {"haircut": 40, "formula": 40, "exit": 30}
NEG_IMPACT_FLOOR = -0.5           # percent; below this the pair is unreliable (state moved between the quotes)
FORMULA_MAX_SLOT_DELTA = 1
TAX_MATERIAL_PTS = 1.0
COLS = ["logged_at", "pool", "mint", "pool_created_at", "age_s", "gt_spot_px_usd", "sol_usd", "reserve_usd",
        "decimals", "ref_lamports", "ref_tokens", "ref_slot", "buy_lamports", "buy_tokens", "buy_slot", "pair_delta_ms",
        "slot_delta", "ref_px_sol", "virt_sol", "virt_sol_alt", "model_impact_pct", "actual_impact_pct",
        "jup_impact_pct_logged_only", "ref_route", "route", "exit_lamports_back", "exit_http", "exit_attempts",
        "exit_cost_pct", "slippage_tax_pct", "tax_material", "jobs", "excluded_because", "status", "detail"]


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def new_pools(get):
    d = get(f"{GT}/networks/solana/new_pools?include=base_token,quote_token,dex&page=1")
    toks = {t["id"]: t.get("attributes") or {} for t in d.get("included") or [] if t.get("type") == "token"}
    out = []
    for p in d.get("data") or []:
        rel = p.get("relationships") or {}
        if ((rel.get("dex") or {}).get("data") or {}).get("id") != DEX:
            continue
        a = p.get("attributes") or {}
        bid = ((rel.get("base_token") or {}).get("data") or {}).get("id", "")
        qid = ((rel.get("quote_token") or {}).get("data") or {}).get("id", "")
        if not qid.endswith(WSOL):
            continue
        out.append({"pool": a.get("address"), "mint": bid.split("_", 1)[-1], "created": a.get("pool_created_at") or "",
                    "spot": f(a.get("base_token_price_usd")), "sol_usd": f(a.get("quote_token_price_usd")),
                    "reserve_usd": f(a.get("reserve_in_usd")), "decimals": (toks.get(bid) or {}).get("decimals")})
    out.sort(key=lambda x: x["created"], reverse=True)
    return out


def quote(get, inp, out, amount):
    q = get(f"{ft.JUP}/swap/v1/quote?inputMint={inp}&outputMint={out}&amount={int(amount)}&slippageBps=1000")
    return int(q["outAmount"]), q


def model_impact(ref_px_sol, d_sol):
    """Pump.fun curve: virtual SOL x = sqrt(K * p); impact of spending d SOL = d / (x + d)."""
    x = math.sqrt(K_PUMP * ref_px_sol)
    return x, 100 * d_sol / (x + d_sol)


def classify(row):
    """Eligibility per job (rules in the module docstring). Pure function of the row: re-runnable on the CSV."""
    why = []
    ok = row.get("buy_tokens") not in ("", None) and row.get("ref_tokens") not in ("", None)
    if not ok:
        why.append("quote_failed")
    d = f(row.get("pair_delta_ms"))
    if d is None or d > PAIR_MAX_MS:
        why.append("pair_delta")
    if row.get("ref_route", "") != row.get("route", "") or not row.get("route"):
        why.append("route_mismatch")
    a = f(row.get("actual_impact_pct"))
    if a is None or a < NEG_IMPACT_FLOOR:
        why.append("impact_unreliable")
    jobs = []
    if not why:
        jobs.append("haircut")
        sd = f(row.get("slot_delta"))
        fw = []
        if sd is None or not 0 <= sd <= FORMULA_MAX_SLOT_DELTA:
            fw.append("formula:slot_delta")
        if row.get("route") != "Pump.fun":
            fw.append("formula:not_curve_only")
        if row.get("model_impact_pct") in ("", None):
            fw.append("formula:no_model")
        if fw:
            why += fw
        else:
            jobs.append("formula")
        if row.get("status") == "ok":
            jobs.append("exit")
        else:
            why.append("exit:quote_failed")
    return dict(row, jobs=";".join(jobs), excluded_because=";".join(why))


def run(data, get=ft.http_json, sleep=time.sleep, clock=time.time, mono=time.monotonic):
    path = os.path.join(data, OUT)
    seen = set()
    if os.path.exists(path):
        with open(path, newline="") as fh:
            seen = {r["pool"] for r in csv.DictReader(fh)}
    stamp = lambda: datetime.fromtimestamp(clock(), timezone.utc).isoformat(timespec="seconds")
    rows = []
    try:
        pools = [p for p in new_pools(get) if p["pool"] and p["pool"] not in seen][:MAX_PER_SCAN]
    except (urllib.error.URLError, TimeoutError, ValueError, TypeError, KeyError) as e:
        rows.append({**{k: "" for k in COLS}, "logged_at": stamp(), "status": "error",
                     "detail": f"new_pools failed: {type(e).__name__} {str(e)[:80]}"})
        pools = []
    for p in pools:
        row = {k: "" for k in COLS}
        try:
            age = int(clock() - datetime.fromisoformat(p["created"].replace("Z", "+00:00")).timestamp())
        except (ValueError, AttributeError):
            age = ""
        alt = round(30 + p["reserve_usd"] / p["sol_usd"], 4) if p["reserve_usd"] and p["sol_usd"] else ""
        row.update(logged_at=stamp(), pool=p["pool"], mint=p["mint"], pool_created_at=p["created"], age_s=age,
                   gt_spot_px_usd=p["spot"] or "", sol_usd=p["sol_usd"] or "", reserve_usd=p["reserve_usd"] or "",
                   decimals=p["decimals"] if p["decimals"] is not None else "", virt_sol_alt=alt)
        if not p["sol_usd"]:
            rows.append(dict(row, status="error", detail="no SOL price"))
            continue
        ref_l, buy_l = int(REF_USD / p["sol_usd"] * 1e9), int(SIZE_USD / p["sol_usd"] * 1e9)
        row.update(ref_lamports=ref_l, buy_lamports=buy_l)
        try:
            ref_t, qr = quote(get, WSOL, p["mint"], ref_l)
            t1 = mono()
            buy_t, qb = quote(get, WSOL, p["mint"], buy_l)
            t2 = mono()
        except urllib.error.HTTPError as e:
            rows.append(dict(row, status="no_route" if e.code in (400, 404) else "error", detail=f"quote HTTP {e.code}"))
            continue
        except (urllib.error.URLError, TimeoutError, ValueError, TypeError, KeyError) as e:
            rows.append(dict(row, status="error", detail=f"quote: {type(e).__name__} {str(e)[:60]}"))
            continue
        if not ref_t or not buy_t:
            rows.append(dict(row, status="no_route", detail="zero tokens out"))
            continue
        delta_ms = int(round((t2 - t1) * 1000))
        s1, s2 = qr.get("contextSlot"), qb.get("contextSlot")
        ref_px = (ref_l / 1e9) / ref_t                     # SOL per raw token unit
        virt, mimp = model_impact(ref_px * 10 ** int(p["decimals"] or 0), buy_l / 1e9) if p["decimals"] is not None \
            else (None, None)
        actual = 100 * ((buy_l / buy_t) / (ref_l / ref_t) - 1)
        route = "+".join(((s.get("swapInfo") or {}).get("label") or "?") for s in qb.get("routePlan") or [])
        ref_route = "+".join(((s.get("swapInfo") or {}).get("label") or "?") for s in qr.get("routePlan") or [])
        row.update(ref_tokens=ref_t, ref_slot=s1 if s1 is not None else "", buy_tokens=buy_t,
                   buy_slot=s2 if s2 is not None else "", pair_delta_ms=delta_ms,
                   slot_delta=(s2 - s1) if isinstance(s1, int) and isinstance(s2, int) else "",
                   ref_px_sol=f"{ref_px:.6g}", virt_sol=round(virt, 4) if virt else "",
                   model_impact_pct=round(mimp, 4) if mimp is not None else "", actual_impact_pct=round(actual, 4),
                   jup_impact_pct_logged_only=round(100 * float(qb.get("priceImpactPct") or 0), 4), route=route[:80],
                   ref_route=ref_route[:80])
        if mimp is not None:
            tax = actual - mimp
            row.update(slippage_tax_pct=round(tax, 4), tax_material=int(tax > TAX_MATERIAL_PTS))
        if delta_ms > PAIR_MAX_MS:
            rows.append(classify(dict(row, status="pair_drift", detail=f"quotes {delta_ms} ms apart")))
            continue
        status, code, attempts = "exit_uncalibrated", "", 0
        sleep(EXIT_GAP_S)
        for attempt in (1, 2):
            attempts = attempt
            try:
                back, _ = quote(get, p["mint"], WSOL, buy_t)
                row.update(exit_lamports_back=back,
                           exit_cost_pct=round(100 * (1 - (back / 1e9) / (buy_t * ref_px)), 4))
                status, code = "ok", 200
                break
            except urllib.error.HTTPError as e:
                code = e.code
                if e.code == 429 and attempt == 1:
                    sleep(RETRY_WAIT_S)
                    continue
                break
            except (urllib.error.URLError, TimeoutError, ValueError, TypeError, KeyError) as e:
                code = type(e).__name__
                break
        rows.append(classify(dict(row, exit_http=code, exit_attempts=attempts, status=status)))
        sleep(EXIT_GAP_S)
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
    print(f"launch calib v2: {len(rows)} pool(s) {st}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
