"""Front B phase 1: the deep_a/deep_b split must leave deep_check's combined output unchanged, and must time both parts."""
import importlib.util, itertools, subprocess, sys, types, unittest

import nexus_v15 as nx


def _old_module():
    src = subprocess.run(["git", "show", "origin/main:nexus_v15.py"], capture_output=True, text=True, check=True).stdout
    mod = types.ModuleType("nexus_v15_old")
    mod.__file__ = nx.__file__
    exec(compile(src, "nexus_v15_old.py", "exec"), mod.__dict__)
    return mod


OLD = _old_module()

RPC = [None, {"decimals": 6, "holders_read": True}, {"decimals": 6, "holders_read": False}]
RUG = [None, {"score": 100, "risks": []}]
SELL = [None, {"ok": True, "loss_pct": 2.0}, {"ok": True, "loss_pct": 40.0}, {"ok": False}]
POOL = [None, {"top_share": 0.1}]


def _checks(rpc, rug, sell, pool):
    def mk(v, name):
        def f(*a):
            if v is None:
                raise RuntimeError(f"{name} down")
            return dict(v)
        return f
    return {"rpc": mk(rpc, "rpc"), "rug": mk(rug, "rug"), "sell": mk(sell, "sell"), "pool": mk(pool, "pool")}


def _judge(rpc_d, rug_d, pool_d, sell_d):          # deterministic stand-in covering all three legacy verdicts
    if rpc_d is None or rug_d is None:
        return "UNVERIFIED", ["holder concentration could not be read - verify on Solscan/RugCheck by hand"], []
    if pool_d is None:
        return "WATCH", [], ["pool unread"]
    return "REJECT" if sell_d and sell_d.get("ok") is False else "WATCH", [], []


class SplitEquivalence(unittest.TestCase):
    def setUp(self):
        self._saved = (nx.legacy.judge, OLD.legacy.judge)

    def tearDown(self):
        nx.legacy.judge, OLD.legacy.judge = self._saved

    def test_all_outcome_combinations_identical(self):
        n = 0
        for rpc, rug, sell, pool, pair in itertools.product(RPC, RUG, SELL, POOL, ["PAIR1", None]):
            p = {"baseToken": {"address": "MINT"}, "pairAddress": pair, "priceUsd": "0.01"}
            for m in (nx, OLD):
                m.legacy.judge = _judge
            new = nx.deep_check(p, _checks(rpc, rug, sell, pool), {})
            old = OLD.deep_check(p, _checks(rpc, rug, sell, pool))
            self.assertEqual(new, old, (rpc, rug, sell, pool, pair))
            n += 1
        self.assertEqual(n, 3 * 2 * 4 * 2 * 2)

    def test_timing_filled_ms_precision(self):
        nx.legacy.judge = _judge
        t = {}
        nx.deep_check({"baseToken": {"address": "M"}, "pairAddress": "P"}, _checks(*[x[1] for x in (RPC, RUG, SELL, POOL)]), t)
        self.assertEqual(set(t), {"deep_a_s", "deep_b_s", "holder_reason"})
        for v in (t["deep_a_s"], t["deep_b_s"]):
            self.assertGreaterEqual(v, 0)
            self.assertEqual(v, round(v, 3))

    def test_age_band(self):
        self.assertEqual([nx.age_band(x) for x in ("2.99", "3", "23.99", "24", "", None, "x")],
                         ["young", "mature", "mature", "old", "unknown", "unknown", "unknown"])


import csv, os, urllib.error
from unittest import mock
from test_nexus_v15 import Base, pair, passing_checks, T0


def _rows(name):
    with open(os.path.join(nx.DATA_DIR, name), newline="") as f:
        return list(csv.DictReader(f))


class Phase2Allocation(unittest.TestCase):
    def test_split_slots_sums_and_8_is_2_4_2(self):
        for b in range(1, 33):
            self.assertEqual(sum(nx.split_slots(b).values()), b)
        self.assertEqual(nx.split_slots(8), {"young": 2, "mature": 4, "old": 2})

    def test_select_quotas_and_rollover(self):
        mk = lambda i, a: {"sighting_id": f"s{i}", "age_h": str(a)}
        order = [mk(i, 1000 - i) for i in range(10)] + [mk(20 + i, 10) for i in range(2)]   # 10 old, 2 mature
        real, young = nx.front_b_select(order, [mk(90, 1)], 8)
        self.assertEqual([s["sighting_id"] for s in young], ["s90"])          # 1 young: 1 slot rolls over
        self.assertEqual(sum(1 for s in real if nx.age_band(s["age_h"]) == "mature"), 2)  # only 2 exist (quota 4)
        self.assertEqual(len(real) + len(young), 8)                           # unfilled slots go to real checks
        self.assertEqual(real, sorted(real, key=order.index))                 # standard order kept inside picks


class Phase2Run(Base):
    def setUp(self):
        super().setUp()
        self.env = mock.patch.dict(os.environ, {"GITHUB_RUN_ID": "run1"})
        self.env.start()
        self.fb = mock.patch.object(nx, "FRONT_B", True)    # parked code stays tested so it can be restored exactly
        self.fb.start()

    def tearDown(self):
        self.fb.stop()
        self.env.stop()
        nx.API_NON200.clear()
        super().tearDown()

    def test_young_explored_in_shadow_never_candidate(self):
        pairs = [pair(f"old{i}", age_h=500 + i) for i in range(10)] + [pair(f"mat{i}", age_h=10) for i in range(6)] \
            + [pair("young1", age_h=1.0), pair("young2", age_h=2.0), pair("young3", age_h=2.5)]
        scan = self.run_scan(pairs)
        sh = {r["sighting_id"].split("-")[1]: r for r in _rows(nx.SHADOW_DEEP)}
        self.assertEqual(sorted(k[:6] for k in sh), ["young2", "young3"])     # 2 young slots, oldest young first
        self.assertTrue(all(r["shadow_reason"] == "young_explore" and r["age_band"] == "young" for r in sh.values()))
        dec = {r["symbol"]: r["decision"] for r in _rows(nx.SIGHTINGS)}
        self.assertTrue(all(dec[y] == "REJECT" for y in ("YOUNG1", "YOUNG2", "YOUNG3")))
        bands = [r["age_band"] for r in _rows(nx.DEEP_RESULTS)]
        self.assertEqual((bands.count("mature"), bands.count("old")), (4, 2))
        self.assertEqual((scan["deep_budget"], scan["front_b"], scan["budget_degraded"]), (8, "on", "0"))

    def test_holder_reason_recorded(self):
        def checks(p):
            c = passing_checks(p)
            def rpc(m):
                print(f"  (holder read failed for {m[:6]}...: owner program unreadable for 2 of 20 owners)")
                return dict(c["rpc"](m), holders_read=False)
            return dict(c, rpc=rpc)
        deps = {"gather": lambda: ([pair("mat1", age_h=10)], {}), "weather": lambda: "NEUTRAL", "deep_checks": checks,
                "candles_getter": lambda url: {"data": {"attributes": {"ohlcv_list": []}}},
                "dead_lookup": lambda r, d, t: False, "reserves_getter": lambda url: []}
        nx.run(now=T0, deps=deps, sender=self.sender)
        self.assertEqual(_rows(nx.DEEP_RESULTS)[0]["holder_reason"], "owner program unreadable for 2 of 20 owners")

    def test_governor_halves_budget_for_rest_of_session(self):
        clock = iter(range(0, 10**6, 100))
        pairs = [pair(f"old{i}", age_h=500 + i) for i in range(12)]
        with mock.patch.object(nx.time, "monotonic", lambda: next(clock)):
            s1 = self.run_scan(pairs)                       # 8 checks x 200 s = 1600 s > 600
            s2 = self.run_scan(pairs, now=T0 + timedelta(minutes=30))
        self.assertEqual((s1["deep_budget"], s1["budget_degraded"]), (8, "1"))
        self.assertEqual((s2["deep_budget"], s2["budget_degraded"], s2["n_deep"]), (4, "1", 4))

    def test_api_kill_closes_front_b(self):
        def rug_down(p):
            c = passing_checks(p)
            def rug(m):
                nx.API_NON200["api.rugcheck.xyz"] = nx.API_NON200.get("api.rugcheck.xyz", 0) + 1
                raise RuntimeError("HTTP Error 429")
            return dict(c, rug=rug)
        pairs = [pair(f"old{i}", age_h=500 + i) for i in range(4)] + [pair("young1", age_h=1.0)]
        deps = {"gather": lambda: (pairs, {}), "weather": lambda: "NEUTRAL", "deep_checks": rug_down,
                "candles_getter": lambda url: {"data": {"attributes": {"ohlcv_list": []}}},
                "dead_lookup": lambda r, d, t: False, "reserves_getter": lambda url: []}
        s1 = nx.run(now=T0, deps=deps, sender=self.sender)
        self.assertEqual(s1["non200_rugcheck"], 5)
        self.assertEqual(s1["front_b"], "closed")
        self.assertTrue(any("Front B closed" in m for m in self.sent))
        s2 = self.run_scan(pairs, now=T0 + timedelta(minutes=30))
        self.assertEqual((s2["front_b"], s2["deep_budget"]), ("closed", 8))
        self.assertFalse(any(r["shadow_reason"] == "young_explore" for r in _rows(nx.SHADOW_DEEP)
                             if r["sighting_id"].startswith(s2["scan_id"])))

    def test_counting_urlopen_counts_http_errors(self):
        def boom(req, *a, **k):
            raise urllib.error.HTTPError(req, 400, "Bad Request", {}, None)
        nx.API_NON200.clear()
        with mock.patch.object(nx, "_URLOPEN", boom):
            with self.assertRaises(urllib.error.HTTPError):
                nx._counting_urlopen("https://api.rugcheck.xyz/v1/tokens/x/report")
        self.assertEqual(nx.API_NON200, {"api.rugcheck.xyz": 1})


class FrontBOff(Base):
    """19 Dec 2026, addendum 7: with Front B parked the scan uses the pre-addendum order and no young exploration."""
    def test_off_means_standard_order(self):
        self.assertFalse(nx.FRONT_B)
        pairs = [pair(f"old{i}", age_h=500 + i) for i in range(10)] + [pair(f"mat{i}", age_h=10) for i in range(6)] \
            + [pair("young1", age_h=1.0), pair("young2", age_h=2.0)]
        scan = self.run_scan(pairs)
        self.assertEqual((scan["front_b"], scan["deep_budget"], scan["n_deep"]), ("off", 8, 8))
        self.assertFalse(any(r["shadow_reason"] == "young_explore" for r in _rows(nx.SHADOW_DEEP)))
        bands = [r["age_band"] for r in _rows(nx.DEEP_RESULTS)]
        self.assertEqual(bands.count("old"), 8)                   # oldest first, as before addendum 5


from datetime import timedelta

if __name__ == "__main__":
    unittest.main()
