"""launch_calib v3 against an exact simulated Pump.fun curve (no network): measurement, eligibility, stop lock."""
import contextlib, csv, io, math, os, tempfile, unittest, urllib.error

import launch_calib as LC

WSOL, SOL_USD, DEC = LC.WSOL, 200.0, 6
NOW = 1_800_000_000


def gt_page(mints):
    data, inc = [], []
    for i, m in enumerate(mints):
        data.append({"attributes": {"address": f"POOL{i}", "pool_created_at": "2027-01-15T07:59:30Z",
                                    "base_token_price_usd": "0.00001", "quote_token_price_usd": str(SOL_USD),
                                    "reserve_in_usd": "1000"},
                     "relationships": {"dex": {"data": {"id": "pump-fun"}}, "base_token": {"data": {"id": f"solana_{m}"}},
                                       "quote_token": {"data": {"id": f"solana_{WSOL}"}}}})
        inc.append({"type": "token", "id": f"solana_{m}", "attributes": {"decimals": DEC}})
    return {"data": data, "included": inc}


class Curve:
    """Exact constant product on virtual reserves (30 SOL + real SOL)."""
    def __init__(self, real_sol=5.0):
        self.x = 30.0 + real_sol
        self.y = LC.K_PUMP / self.x

    def buy(self, sol):
        return int((self.y - LC.K_PUMP / (self.x + sol)) * 10 ** DEC)

    def sell(self, raw):
        t = raw / 10 ** DEC
        return int((self.x - LC.K_PUMP / (self.y + t)) * 1e9)


def make_get(mints, curve, exit_codes=(), buy_fail=None, slots=(100, 100), ref_label="Pump.fun"):
    exit_codes = list(exit_codes)
    calls = {"n": 0}
    def get(url):
        if "new_pools" in url:
            return gt_page(mints)
        inp = url.split("inputMint=")[1].split("&")[0]
        amt = int(url.split("amount=")[1].split("&")[0])
        if inp == WSOL:
            if buy_fail:
                raise urllib.error.HTTPError(url, buy_fail, "x", {}, None)
            calls["n"] += 1
            is_ref = calls["n"] % 2 == 1
            return {"outAmount": str(curve.buy(amt / 1e9)), "contextSlot": slots[0] if is_ref else slots[1],
                    "priceImpactPct": "0",
                    "routePlan": [{"swapInfo": {"label": ref_label if is_ref else "Pump.fun"}}]}
        if exit_codes:
            c = exit_codes.pop(0)
            if c != 200:
                raise urllib.error.HTTPError(url, c, "x", {}, None)
        return {"outAmount": str(curve.sell(amt)), "contextSlot": 101}
    return get


class V2(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.sleeps = []

    def run_(self, get, mono_step=0.3):
        t = iter([i * mono_step for i in range(1000)])
        return LC.run(self.d, get=get, sleep=self.sleeps.append, clock=lambda: NOW, mono=lambda: next(t))

    def test_actual_impact_matches_curve_model(self):
        r = self.run_(make_get(["M1"], Curve()))[0]
        self.assertEqual(r["status"], "ok")
        d = (50 / SOL_USD)
        self.assertAlmostEqual(r["virt_sol"], 35.0, delta=0.02)                 # recovered from the $1 quote alone
        self.assertAlmostEqual(r["model_impact_pct"], 100 * d / (35 + d), delta=0.01)
        self.assertAlmostEqual(r["actual_impact_pct"], r["model_impact_pct"], delta=0.02)   # exact curve: tax ~ 0
        self.assertEqual(r["virt_sol_alt"], 35.0)                                 # 30 + $1000 / $200 (cross-check only)
        self.assertEqual(r["route"], "Pump.fun")
        self.assertGreater(r["exit_cost_pct"], 0)

    def test_pair_drift_guard(self):
        r = self.run_(make_get(["M1"], Curve()), mono_step=1.2)[0]
        self.assertEqual((r["status"], r["pair_delta_ms"]), ("pair_drift", 1200))

    def test_exit_retry_then_ok(self):
        r = self.run_(make_get(["M1"], Curve(), exit_codes=[429, 200]))[0]
        self.assertEqual((r["status"], r["exit_attempts"], r["exit_http"]), ("ok", 2, 200))
        self.assertIn(LC.RETRY_WAIT_S, self.sleeps)

    def test_exit_failure_is_kept_not_dropped(self):
        rows = self.run_(make_get(["M1", "M2"], Curve(), exit_codes=[429, 429, 400]))
        self.assertEqual([(r["status"], r["exit_http"], r["exit_attempts"]) for r in rows],
                         [("exit_uncalibrated", 429, 2), ("exit_uncalibrated", 400, 1)])
        self.assertTrue(all(r["actual_impact_pct"] != "" for r in rows))   # entry measurement survives exit failure

    def test_no_route_and_dedupe(self):
        self.assertEqual(self.run_(make_get(["M1"], Curve(), buy_fail=400))[0]["status"], "no_route")
        self.assertEqual(self.run_(make_get(["M1"], Curve())), [])
        with open(os.path.join(self.d, LC.OUT)) as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 1)


class Eligibility(V2):
    def test_clean_row_eligible_for_all_jobs(self):
        r = self.run_(make_get(["M1"], Curve()))[0]
        self.assertEqual((r["jobs"], r["excluded_because"]), ("haircut;formula;exit", ""))
        self.assertAlmostEqual(r["slippage_tax_pct"], r["actual_impact_pct"] - r["model_impact_pct"], places=3)
        self.assertEqual(r["tax_material"], 0)

    def test_slot_gap_drops_formula_only(self):
        r = self.run_(make_get(["M1"], Curve(), slots=(100, 103)))[0]
        self.assertEqual(r["jobs"], "haircut;exit")
        self.assertIn("formula:slot_delta", r["excluded_because"])

    def test_route_mismatch_excluded_everywhere(self):
        r = self.run_(make_get(["M1"], Curve(), ref_label="Raydium"))[0]
        self.assertEqual(r["jobs"], "")
        self.assertIn("route_mismatch", r["excluded_because"])

    def test_exit_failure_keeps_haircut_and_formula(self):
        r = self.run_(make_get(["M1"], Curve(), exit_codes=[400]))[0]
        self.assertEqual((r["status"], r["jobs"]), ("exit_uncalibrated", "haircut;formula"))

    def test_negative_impact_unreliable(self):
        r = LC.classify({"buy_tokens": 1, "ref_tokens": 1, "pair_delta_ms": 200, "route": "Pump.fun",
                         "ref_route": "Pump.fun", "actual_impact_pct": -2.0, "slot_delta": 0, "model_impact_pct": 1})
        self.assertEqual(r["jobs"], "")
        self.assertIn("impact_unreliable", r["excluded_because"])

    def test_verdict_locked_until_stop_then_reports(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("v", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                         "scripts", "launch_calib_verdict.py"))
        V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
        mints = [f"M{i}" for i in range(39)]
        self.run_(make_get(mints, Curve()))           # MAX_PER_SCAN = 8 per call
        while True:
            if not self.run_(make_get(mints, Curve())):
                break
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            V.main(["--data", self.d])
        self.assertIn("haircut: 39 / 40 eligible  (locked)", out.getvalue())
        self.assertNotIn("HAIRCUT (", out.getvalue())
        self.run_(make_get(mints + ["M39"], Curve()))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            V.main(["--data", self.d])
        self.assertIn("STOP REACHED", out.getvalue())
        self.assertIn("HAIRCUT (n=40)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
