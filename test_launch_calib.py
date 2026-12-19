"""launch_calib v1 with stubbed GeckoTerminal / DexScreener / Jupiter responses (no network)."""
import csv, os, tempfile, unittest, urllib.error

import launch_calib as LC

WSOL = LC.WSOL
NOW = 1_800_000_000


def gt_page(pools):
    data, inc = [], []
    for i, (dex, mint, created) in enumerate(pools):
        data.append({"attributes": {"address": f"POOL{i}", "pool_created_at": created, "base_token_price_usd": "0.0001",
                                    "quote_token_price_usd": "200", "reserve_in_usd": "10000"},
                     "relationships": {"dex": {"data": {"id": dex}},
                                       "base_token": {"data": {"id": f"solana_{mint}"}},
                                       "quote_token": {"data": {"id": f"solana_{WSOL}"}}}})
        inc.append({"type": "token", "id": f"solana_{mint}", "attributes": {"decimals": 6}})
    return {"data": data, "included": inc}


def make_get(pools, no_route=(), exit_fail=(), gt_fail=False, ds=None):
    def get(url):
        if "new_pools" in url:
            if gt_fail:
                raise urllib.error.URLError("down")
            return gt_page(pools)
        if "dexscreener" in url:
            return ds or []
        if "/swap/v1/quote" in url:
            inp = url.split("inputMint=")[1].split("&")[0]
            out = url.split("outputMint=")[1].split("&")[0]
            if inp == WSOL and out in no_route:
                raise urllib.error.HTTPError(url, 400, "no route", {}, None)
            if inp == WSOL:                                  # $50 at $0.0001 spot, 2% worse -> 490,196 tokens
                return {"outAmount": str(int(50 / 0.000102 * 1e6)), "priceImpactPct": "0.019",
                        "routePlan": [{"swapInfo": {"label": "Pump.fun"}}]}
            if inp in exit_fail:
                raise urllib.error.URLError("x")
            return {"outAmount": str(int(0.24 * 1e9))}       # $48 back at SOL $200
        raise AssertionError(url)
    return get


class LaunchCalib(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def run_(self, get):
        return LC.run(self.d, get=get, sleep=lambda s: None, clock=lambda: NOW)

    def test_ok_row_and_only_pump_fun(self):
        rows = self.run_(make_get([("pump-fun", "M1", "2027-01-15T07:59:00Z"), ("raydium", "M2", "2027-01-15T08:00:00Z")]))
        self.assertEqual([r["mint"] for r in rows], ["M1"])
        r = rows[0]
        self.assertEqual(r["status"], "ok")
        self.assertAlmostEqual(r["actual_cost_pct"], 2.0, places=2)          # eff 0.000102 vs spot 0.0001
        self.assertEqual((r["impact_src"], r["implied_impact_pct"]), ("gt_half_reserve", round(100 * 50 / 5050, 4)))
        self.assertAlmostEqual(r["exit_cost_pct"], 2.08, places=2)           # $48 back on $49.02 worth at spot
        self.assertEqual(r["route"], "Pump.fun")
        self.assertEqual(r["lamports_in"], int(50 / 200 * 1e9))

    def test_ds_quote_reserve_preferred(self):
        ds = [{"pairAddress": "POOL0", "quoteToken": {"address": WSOL}, "liquidity": {"quote": 100}}]
        r = self.run_(make_get([("pump-fun", "M1", "2027-01-15T07:59:00Z")], ds=ds))[0]
        self.assertEqual((r["impact_src"], r["implied_impact_pct"]), ("ds_quote", round(100 * 50 / 20050, 4)))

    def test_no_route_exit_fail_and_dedupe(self):
        pools = [("pump-fun", "M1", "2027-01-15T07:59:00Z"), ("pump-fun", "M2", "2027-01-15T07:58:00Z")]
        rows = self.run_(make_get(pools, no_route={"M1"}, exit_fail={"M2"}))
        self.assertEqual({r["mint"]: r["status"] for r in rows}, {"M1": "no_route", "M2": "ok_no_exit"})
        self.assertEqual(self.run_(make_get(pools)), [])                     # same pools are never quoted twice
        with open(os.path.join(self.d, "launch_calib.csv")) as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 2)

    def test_feed_down_is_a_row_not_a_crash(self):
        rows = self.run_(make_get([], gt_fail=True))
        self.assertEqual(rows[0]["status"], "error")


if __name__ == "__main__":
    unittest.main()
