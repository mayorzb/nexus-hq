"""Offline tests for feed_probe.py and fill_test.py with fake APIs and a fake clock. python -m unittest test_supply_tools"""
import unittest
import feed_probe as fp
import fill_test as ft

NOW = 1796400000.0
SOLM, USDC = "So11111111111111111111111111111111111111112", ft.USDC


class Clock:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)


def gt_pool(mint, liq, age_h, addr):
    return {"attributes": {"address": addr, "name": f"{mint[:4]} / SOL", "reserve_in_usd": str(liq),
                           "pool_created_at": __import__("datetime").datetime.fromtimestamp(
                               NOW - age_h * 3600, __import__("datetime").timezone.utc).isoformat()},
            "relationships": {"base_token": {"data": {"id": f"solana_{mint}"}}}}


class TestFeedProbe(unittest.TestCase):
    def test_stock_flow_and_new_vs_current(self):
        clock, poll = Clock(), {"n": 0}

        def get(url):
            if "/tokens/v1/solana/" in url:
                ms = url.rsplit("/", 1)[1].split(",")
                return [{"baseToken": {"address": m}, "liquidity": {"usd": 50000},
                         "pairCreatedAt": (NOW - 10 * 3600) * 1000} for m in ms if m != "THIN"]
            if "boosts/top" in url:
                poll["n"] += 1
                return [{"chainId": "solana", "tokenAddress": "OLD"}] + (
                    [{"chainId": "solana", "tokenAddress": "LATE"}] if poll["n"] > 1 else [])
            if "new_pools" in url:
                return {"data": [gt_pool("OLD", 50000, 10, "p1")]}
            if "jup.ag" in url and "recent" in url:
                raise fp.urllib.error.HTTPError(url, 401, "x", None, None)
            return [] if "dexscreener" in url or "jup" in url else {"data": []}
        seen, status, _ = fp.probe(3, getter=get, sleep=clock.sleep, clock=clock)
        info = fp.enrich(set().union(*[set(v) for v in seen.values()]), getter=get, sleep=clock.sleep)
        r = {x["feed"]: x for x in fp.summarize(seen, status, info, 3)["feeds"]}
        b = r["ds_boosts_top"]
        self.assertEqual((b["stock_first_poll"], b["flow_after_first_poll"], b["eligible_new_vs_current"]), (1, 1, 1))
        self.assertEqual(b["flow_per_hour"], 30.0)
        self.assertEqual(r["jup_recent_api"]["http"], {"401": 3})


class TestFillTest(unittest.TestCase):
    def test_divergence_math(self):
        clock = Clock()
        mints = ["TOKA", "TOKB"]

        def get(url):
            if "pools" in url and "ohlcv" not in url:
                return {"data": [gt_pool(m, 40000, 12, f"pool{m}") for m in mints] +
                        [gt_pool("YOUNG", 40000, 1, "py")]}
            if "tokens/v2/search" in url:
                return [{"id": m, "decimals": 6} for m in mints]
            if "swap/v1/quote" in url:
                if f"inputMint={USDC}" in url:      # buy $50 at $0.50 -> 100 tokens (6 decimals)
                    return {"outAmount": str(100 * 10 ** 6), "priceImpactPct": "0.01"}
                return {"outAmount": str(48 * 10 ** 6), "priceImpactPct": "0.01"}   # sell back -> $48
            if "ohlcv" in url:
                t = int(NOW + 120)
                return {"data": {"attributes": {"ohlcv_list": [[t, 0.51, 0.55, 0.50, 0.52, 1]]}}}
            raise AssertionError(url)
        r = ft.run(n=5, seed=1, get=get, sleep=clock.sleep, clock=clock)
        self.assertEqual((r["eligible_pool"], r["picked"], r["complete"]), (2, 2, 2))
        self.assertEqual(r["entry_div_pct"]["median"], 10.0)        # paper 0.55 vs quote 0.50
        self.assertEqual(r["open_div_pct"]["median"], 2.0)
        self.assertEqual(r["quoted_rt_loss_pct"]["median"], 4.0)


if __name__ == "__main__":
    unittest.main()
