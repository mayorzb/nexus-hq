"""eval-5 supply probe: measure each candidate feed's yield of ELIGIBLE mints (Solana, best pair >= $15k liquidity,
pair age >= 3h at first sighting) over a 10-minute window. No outcomes, no trading. Needs open network (Colab/Actions).

    python3 feed_probe.py [--minutes 10] [--out feed_probe.json]

All feeds are polled together, once a minute, for --minutes. Every mint any feed returns is then looked up on
DexScreener tokens/v1 (30 per call) to get liquidity and pair age the same way for every feed.
Reported per feed:
  stock  = eligible mints in the FIRST poll (a backlog: not a rate)
  flow   = eligible mints first seen AFTER the first poll, scaled to per hour (the rate that matters for supply)
  new_vs_current = eligible mints not returned by any of the three feeds the scanner already uses
plus HTTP status counts, so a feed that needs a key or is rate-limited shows that instead of a zero.
"""
import argparse, json, sys, threading, time, urllib.error, urllib.request
from datetime import datetime, timezone

GT, DS, JUPL, JUPA = ("https://api.geckoterminal.com/api/v2", "https://api.dexscreener.com",
                      "https://lite-api.jup.ag/tokens/v2", "https://api.jup.ag/tokens/v2")
SOL, USDC = "So11111111111111111111111111111111111111112", "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
QUOTES = {SOL, USDC, "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"}
MIN_LIQ, MIN_AGE_H = 15_000, 3.0


def gt_pools(d):
    out = []
    for p in d.get("data") or []:
        tid = (((p.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "")
        if tid.startswith("solana_"):
            out.append(tid.split("_", 1)[1])
    return out


def ds_list(d):
    return [x.get("tokenAddress") for x in (d if isinstance(d, list) else []) if x.get("chainId") == "solana"]


def jup_list(d):
    return [x.get("id") for x in (d if isinstance(d, list) else []) if x.get("id")]


def raydium(d):
    out = []
    for p in ((d.get("data") or {}).get("data") or []):
        for k in ("mintA", "mintB"):
            a = (p.get(k) or {}).get("address")
            if a and a not in QUOTES:
                out.append(a)
    return out


# name: (url, parser, auth, documented limit, current scanner feed?)
FEEDS = {
    "gt_new_pools": (f"{GT}/networks/solana/new_pools", gt_pools, "none", "~10/min keyless (GT, shared)", True),
    "gt_trending_pools": (f"{GT}/networks/solana/trending_pools", gt_pools, "none", "~10/min keyless (GT, shared)", True),
    "ds_token_profiles": (f"{DS}/token-profiles/latest/v1", ds_list, "none", "60/min", True),
    "gt_top_pools": (f"{GT}/networks/solana/pools", gt_pools, "none", "~10/min keyless (GT, shared)", False),
    "gt_trending_6h": (f"{GT}/networks/solana/trending_pools?duration=6h", gt_pools, "none", "~10/min keyless (GT, shared)", False),
    "ds_profile_updates": (f"{DS}/token-profiles/recent-updates/v1", ds_list, "none", "60/min", False),
    "ds_boosts_latest": (f"{DS}/token-boosts/latest/v1", ds_list, "none", "not stated", False),
    "ds_boosts_top": (f"{DS}/token-boosts/top/v1", ds_list, "none", "not stated", False),
    "ds_takeovers": (f"{DS}/community-takeovers/latest/v1", ds_list, "none", "60/min", False),
    "jup_recent_lite": (f"{JUPL}/recent", jup_list, "none (lite)", "not stated", False),
    "jup_recent_api": (f"{JUPA}/recent", jup_list, "x-api-key (keyless for testing)", "not stated", False),
    "jup_toptraded_1h": (f"{JUPL}/toptraded/1h?limit=100", jup_list, "none (lite)", "not stated", False),
    "jup_toporganic_1h": (f"{JUPL}/toporganicscore/1h?limit=100", jup_list, "none (lite)", "not stated", False),
    "raydium_top_volume": ("https://api-v3.raydium.io/pools/info/list?poolType=all&poolSortField=volume24h"
                           "&sortType=desc&pageSize=100&page=1", raydium, "none", "not stated", False),
}
NOT_PROBED = {
    "Birdeye new listings / token list": "needs X-API-KEY (paid tiers)",
    "Helius webhooks / DAS": "needs API key (the repo's SOLANA_RPC_URL secret is one); a push feed, not a poll",
    "Moralis / Bitquery / Solscan Pro": "need API keys",
    "pump.fun frontend API": "unofficial, undocumented, terms unclear: not used",
}


def http_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "nexus-feed-probe/1", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def probe(minutes=10, getter=http_json, sleep=time.sleep, clock=time.time):
    seen = {k: {} for k in FEEDS}            # feed -> mint -> (first poll index, first seen epoch)
    status = {k: {} for k in FEEDS}
    lock = threading.Lock()

    def poll_feed(name, i):
        url, parse = FEEDS[name][0], FEEDS[name][1]
        try:
            mints, code = parse(getter(url)), "200"
        except urllib.error.HTTPError as e:
            mints, code = [], str(e.code)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, ValueError) as e:
            mints, code = [], type(e).__name__
        with lock:
            status[name][code] = status[name].get(code, 0) + 1
            for m in mints:
                seen[name].setdefault(m, (i, clock()))

    t_start = clock()
    for i in range(minutes):
        t_poll = clock()
        ths = [threading.Thread(target=poll_feed, args=(n, i)) for n in FEEDS]
        for t in ths:
            t.start()
            sleep(0.4)                         # spread the GT feeds a little inside the minute
        for t in ths:
            t.join()
        if i < minutes - 1:
            sleep(max(0.0, 60 - (clock() - t_poll)))
    return seen, status, clock() - t_start


def enrich(mints, getter=http_json, sleep=time.sleep):
    """mint -> (best liquidity usd, pairCreatedAt epoch s) via DexScreener tokens/v1 (30 per call)."""
    out, ms = {}, sorted(mints)
    for k in range(0, len(ms), 30):
        batch = ms[k:k + 30]
        try:
            pairs = getter(f"{DS}/tokens/v1/solana/{','.join(batch)}")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, ValueError):
            pairs = []
        for p in pairs if isinstance(pairs, list) else []:
            m = (p.get("baseToken") or {}).get("address")
            liq = ((p.get("liquidity") or {}).get("usd")) or 0
            if m in batch and (m not in out or liq > out[m][0]):
                out[m] = (float(liq), (p.get("pairCreatedAt") or 0) / 1000)
        sleep(1.1)
    return out


def summarize(seen, status, info, minutes):
    def eligible(m, t):
        liq, created = info.get(m, (0, 0))
        return liq >= MIN_LIQ and created and (t - created) / 3600 >= MIN_AGE_H
    current = set()
    for n, v in FEEDS.items():
        if v[4]:
            current |= {m for m, (i, t) in seen[n].items() if eligible(m, t)}
    rows = []
    for n, (url, _, auth, limit, cur) in FEEDS.items():
        el = {m: (i, t) for m, (i, t) in seen[n].items() if eligible(m, t)}
        stock = sum(1 for i, _ in el.values() if i == 0)
        flow = sum(1 for i, _ in el.values() if i > 0)
        rows.append({"feed": n, "current_feed": cur, "auth": auth, "documented_limit": limit, "http": status[n],
                     "mints_returned": len(seen[n]), "eligible": len(el), "stock_first_poll": stock,
                     "flow_after_first_poll": flow,
                     "flow_per_hour": round(flow * 60 / max(1, minutes - 1), 1),
                     "eligible_new_vs_current": 0 if cur else len(set(el) - current)})
    return {"probed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "minutes": minutes,
            "eligibility": f"best pair liquidity >= ${MIN_LIQ:,} and pair age >= {MIN_AGE_H}h at first sighting",
            "current_feeds_eligible_union": len(current), "feeds": rows, "not_probed": NOT_PROBED}


def render(r):
    L = [f"# Feed probe {r['probed_at']} ({r['minutes']} min, {r['eligibility']})", "",
         "| feed | current? | auth | limit | http | mints | eligible | stock (poll 1) | flow after poll 1 | flow/h | eligible new vs current |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in sorted(r["feeds"], key=lambda x: (-x["flow_per_hour"], -x["eligible_new_vs_current"])):
        L.append(f"| {x['feed']} | {'yes' if x['current_feed'] else 'no'} | {x['auth']} | {x['documented_limit']} | "
                 f"{x['http']} | {x['mints_returned']} | {x['eligible']} | {x['stock_first_poll']} | "
                 f"{x['flow_after_first_poll']} | {x['flow_per_hour']} | {x['eligible_new_vs_current']} |")
    L += ["", f"Current three feeds, eligible union: {r['current_feeds_eligible_union']}", "", "Not probed:"]
    L += [f"- {k}: {v}" for k, v in r["not_probed"].items()]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=int, default=10)
    ap.add_argument("--out", default="feed_probe.json")
    a = ap.parse_args(argv)
    seen, status, secs = probe(a.minutes)
    allm = set().union(*[set(v) for v in seen.values()])
    print(f"polled {len(FEEDS)} feeds x {a.minutes} in {secs/60:.1f} min; enriching {len(allm)} mints ...", flush=True)
    r = summarize(seen, status, enrich(allm), a.minutes)
    json.dump(r, open(a.out, "w"), indent=1, sort_keys=True)
    sys.stdout.write(render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
