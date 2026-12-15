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
        self.assertEqual(set(t), {"deep_a_s", "deep_b_s"})
        for v in t.values():
            self.assertGreaterEqual(v, 0)
            self.assertEqual(v, round(v, 3))

    def test_age_band(self):
        self.assertEqual([nx.age_band(x) for x in ("2.99", "3", "23.99", "24", "", None, "x")],
                         ["young", "mature", "mature", "old", "unknown", "unknown", "unknown"])


if __name__ == "__main__":
    unittest.main()
