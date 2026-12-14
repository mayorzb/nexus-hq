"""Offline tests for the eval-3 research instrument and exit lab. No network.
Run: python -m unittest test_eval3 -v"""
import contextlib, csv, io, os, shutil, tempfile, unittest

import nexus_eval as ev
import nexus_eval3 as e3

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_v15")
HAVE_DATA = os.path.exists(os.path.join(DATA, "sightings.csv"))


def run(mod, argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.main(argv)
    return buf.getvalue()


class TestProtocolPins(unittest.TestCase):
    def test_eval3_protocol_matches_pin(self):
        import hashlib
        with open(os.path.join(HERE, e3.PROTOCOL3_FILE), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), e3.PROTOCOL3_SHA256)

    def test_eval4_protocol_matches_pin(self):
        import hashlib
        with open(os.path.join(HERE, e3.PROTOCOL4_FILE), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), e3.PROTOCOL4_SHA256)

    def test_eval5_protocol_matches_pin(self):
        import hashlib
        with open(os.path.join(HERE, e3.PROTOCOL5_FILE), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), e3.PROTOCOL5_SHA256)

    def test_eval2_files_untouched(self):
        import hashlib, nexus_v15 as nx
        with open(os.path.join(HERE, "PROTOCOL_EVAL2.md"), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), nx.PROTOCOL_SHA256)


class TestGroupOf(unittest.TestCase):
    def row(self, age, reasons):
        return {"age_h": str(age), "decision": "REJECT", "reasons": reasons}

    def test_regex_matches_any_threshold(self):
        self.assertEqual(e3.group_of(self.row(1, "younger than 3h (H1 maturity rule)")), "young")
        self.assertEqual(e3.group_of(self.row(1, "younger than 2.5h (H1 maturity rule)")), "young")

    def test_regex_rejects_lookalikes(self):
        self.assertEqual(e3.group_of(self.row(1, "younger than average liquidity")), "other")
        self.assertEqual(e3.group_of(self.row(1, "liquidity $3,577 under $15,000; younger than 3h")), "other")

    def test_regime_abstain_is_not_own_fail(self):
        self.assertEqual(e3.group_of(self.row(5, "market regime RED: abstain")), "mature")


@unittest.skipUnless(HAVE_DATA, "needs data_v15")
class TestAgainstRecords(unittest.TestCase):
    def test_reproduces_eval2_headline_exactly(self):
        r2 = ev.build(DATA)
        r3 = e3.build(DATA)[0]
        self.assertEqual(r3["effect"]["mean"], r2["effect"]["scan_level_mean_diff"])
        self.assertEqual(tuple(r3["effect"]["ci95"]), tuple(r2["effect"]["scan_level_ci95"]))
        self.assertEqual(r3["funnel"]["complete"], r2["funnel"]["complete pairs (both 60m outcomes labelled)"])

    def test_report_is_byte_identical_across_runs(self):
        for argv in (["--data", DATA], ["--data", DATA, "--json"], ["--data", DATA, "--cap", "global"]):
            self.assertEqual(run(e3, argv), run(e3, argv))

    def test_eval2_report_is_byte_identical_across_runs(self):
        self.assertEqual(run(ev, ["--data", DATA]), run(ev, ["--data", DATA]))

    def test_exit_lab_replay_reproduces_recorded_labels(self):
        import exit_lab
        r = exit_lab.run(DATA, policies=exit_lab.POLICIES[:1])
        a, b = r["replay_agrees_with_recorded_60m"].split("/")
        self.assertEqual(a, b)
        self.assertEqual(run(exit_lab, ["--data", DATA]), run(exit_lab, ["--data", DATA]))

    def test_global_cap_is_keyed_by_mint(self):
        _, first, raw, _ = e3.build(DATA, cap_scope="global")
        uses = {}
        for _, m, _ in raw:
            if m:
                uses[m["mint"]] = uses.get(m["mint"], 0) + 1
        self.assertLessEqual(max(uses.values()), 2)


class TestDuplicatesAndMilestone(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def write(self, name, rows):
        with open(os.path.join(self.d, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def test_duplicate_label_rows_fail_loudly(self):
        row = {"sighting_id": "a", "horizon_min": "60", "status": "labelled", "net_pct": "1", "protocol": "eval-2"}
        self.write("labels.csv", [row, dict(row, net_pct="2")])
        with self.assertRaises(e3.DuplicateLabelError):
            e3.load_labels(self.d, "eval-2")

    def test_review_string_needs_all_four_conditions(self):
        eff = {"mean": -27.0, "ci95": (-37.0, -17.0)}
        lo = {"holds": True, "max": -26.0}
        reg_bad = {"NEUTRAL": {"powered": True, "mean": -20.0}, "RED": {"powered": True, "mean": 4.0}}
        s7 = e3.section7(eff, 72.0, lo, reg_bad)
        self.assertFalse(all(s7.values()))
        self.assertFalse(s7["4 direction holds in every regime with >= 10 pairs"])


class TestHeartbeat(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, "scans.csv"), "w") as f:
            f.write("scan_id,started_at\na,2026-12-04T12:00:00+00:00\n")

    def tearDown(self):
        shutil.rmtree(self.d)

    def beat(self, now):
        import importlib.util
        spec = importlib.util.spec_from_file_location("hb", os.path.join(HERE, "scripts", "heartbeat_check.py"))
        hb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hb)
        with contextlib.redirect_stdout(io.StringIO()):
            return hb.main(["--data", self.d, "--now", now])

    def test_fresh_missed_paused(self):
        self.assertEqual(self.beat("2026-12-04T13:00:00+00:00"), 0)
        self.assertEqual(self.beat("2026-12-04T14:00:00+00:00"), 2)
        open(os.path.join(self.d, "PAUSED"), "w").close()
        self.assertEqual(self.beat("2026-12-04T14:00:00+00:00"), 0)


if __name__ == "__main__":
    unittest.main()


class TestPoolState(unittest.TestCase):
    def test_native_reserves_and_k_are_price_invariant(self):
        import nexus_v15 as nx
        p = {"pairAddress": "P1", "dexId": "pumpswap", "liquidity": {"usd": 40000, "base": 1_000_000, "quote": 100.0},
             "priceNative": "0.0001", "quoteToken": {"symbol": "SOL"}, "_source": "dexscreener"}
        a = nx.pool_state(p)
        self.assertEqual((a["dex_id"], a["liq_base"], a["liq_quote"], a["quote_symbol"]), ("pumpswap", 1e6, 100.0, "SOL"))
        b = nx.pool_state(dict(p, liquidity={"base": 500_000, "quote": 200.0}))      # a swap doubling price: k unchanged
        self.assertAlmostEqual(a["liq_base"] * a["liq_quote"], b["liq_base"] * b["liq_quote"])
        self.assertEqual(nx.pool_state({"liquidity": {"base": "x"}})["liq_base"], "")


class TestEnrichReserves(unittest.TestCase):
    def test_fills_only_pinned_pool_and_reports_errors(self):
        import urllib.error
        import nexus_v15 as nx
        blank = {"pair_address": "", "dex_id": "", "liq_base": "", "liq_quote": "", "price_native": "", "quote_symbol": "",
                 "source": "gecko"}
        a = {"mint": "MA", "pool": "PA", "_pool_state": dict(blank)}
        b = {"mint": "MB", "pool": "PB", "_pool_state": dict(blank)}
        urls = []

        def get(url):
            urls.append(url)
            return [{"baseToken": {"address": "MA"}, "pairAddress": "PA", "dexId": "pumpswap",
                     "liquidity": {"base": 1e6, "quote": 90.0}, "priceNative": "0.00009", "quoteToken": {"symbol": "SOL"}},
                    {"baseToken": {"address": "MB"}, "pairAddress": "OTHER", "dexId": "raydium",
                     "liquidity": {"base": 5e5, "quote": 40.0}}]                 # not the pinned pool: ignored
        self.assertEqual(nx.enrich_reserves([a, b], get), "")
        self.assertEqual(len(urls), 1)                                          # one batched call
        self.assertEqual((a["_pool_state"]["liq_quote"], a["_pool_state"]["source"]), (90.0, "dexscreener-batch"))
        self.assertEqual(b["_pool_state"]["liq_base"], "")

        def boom(url):
            raise urllib.error.URLError("down")
        c = {"mint": "MC", "pool": "PC", "_pool_state": dict(blank)}
        self.assertTrue(nx.enrich_reserves([c], boom).startswith("pool reserves lookup failed"))
        self.assertEqual(c["_pool_state"]["liq_base"], "")


class TestJupiterFeeds(unittest.TestCase):
    def test_new_mints_resolved_tagged_and_logged(self):
        import nexus_v15 as nx

        def get(url):
            if "toptraded" in url:
                return [{"id": "OLD"}, {"id": "NEW1"}, {"id": "NEW2"}]
            if "toporganic" in url:
                return [{"id": "NEW2"}, {"id": "NEW3"}]
            if "/latest/dex/tokens/" in url:
                return {"pairs": [
                    {"chainId": "solana", "baseToken": {"address": "NEW1"}, "pairAddress": "a", "liquidity": {"usd": 9e3}},
                    {"chainId": "solana", "baseToken": {"address": "NEW1"}, "pairAddress": "b", "liquidity": {"usd": 5e4}},
                    {"chainId": "solana", "baseToken": {"address": "NEW3"}, "pairAddress": "c", "liquidity": {"usd": 2e4}},
                    {"chainId": "solana", "quoteToken": {"address": "NEW2"}, "baseToken": {"address": "SOLX"},
                     "pairAddress": "d", "liquidity": {"usd": 9e9}}]}                 # NEW2 only as quote: dropped
            raise AssertionError(url)
        out = nx.fetch_jupiter({"OLD"}, getter=get)
        got = {p["baseToken"]["address"]: (p["pairAddress"], p["_source"]) for p in out}
        self.assertEqual(got, {"NEW1": ("b", "jup_toptraded"), "NEW3": ("c", "jup_toporganic")})
        st = {r["feed"]: (r["status"], r["n_mints"], r["n_added"]) for r in nx.LAST_FEED_STATUS}
        self.assertEqual(st, {"jup_toptraded": ("ok", 3, 2), "jup_toporganic": ("ok", 2, 1)})

    def test_feed_error_is_logged_not_raised(self):
        import urllib.error
        import nexus_v15 as nx

        def get(url):
            raise urllib.error.URLError("down")
        self.assertEqual(nx.fetch_jupiter(set(), getter=get), [])
        self.assertTrue(all(r["status"] == "error" for r in nx.LAST_FEED_STATUS))

    def test_jupiter_tokens_get_no_short_labels_and_deep_slots_last(self):
        from test_nexus_v15 import Base as NxBase, pair
        import nexus_v15 as nx

        class T(NxBase):
            def runTest(inner):
                a, b = pair("aaa"), pair("bbb")
                b["_source"] = "jup_toptraded"
                inner.run_scan([a, b])
                rows = {r["mint"][:3]: r for r in nx.load_rows(nx.SIGHTINGS)}
                inner.assertEqual(rows["bbb"]["source"], "jup_toptraded")
                if rows["bbb"]["decision"] != "CANDIDATE":
                    inner.assertEqual(rows["bbb"]["label_this"], "0")
                inner.assertEqual(rows["aaa"]["label_this"], "1")
        r = unittest.TextTestRunner(stream=io.StringIO()).run(T())
        self.assertTrue(r.wasSuccessful(), r.failures + r.errors)


class TestDec14Changes(unittest.TestCase):
    def test_minute_vwap(self):
        import fill_log as fl
        mk = lambda ts, to, amt, usd, anom=False: {"attributes": {"block_timestamp": ts, "to_token_address": to,
                     "from_token_address": "SOL" if to == "M" else "M", "to_token_amount": amt, "from_token_amount": amt,
                     "volume_in_usd": usd, "is_anomalous": anom}}
        ms = __import__("datetime").datetime(2026, 12, 14, 9, 0, tzinfo=__import__("datetime").timezone.utc).timestamp()
        tr = [mk("2026-12-14T09:00:10Z", "M", "100", "50"), mk("2026-12-14T09:00:40Z", "SOL", "100", "60"),
              mk("2026-12-14T09:00:50Z", "M", "100", "999", anom=True), mk("2026-12-14T09:01:05Z", "M", "100", "80")]
        v, n, amt, usd = fl.minute_vwap(tr, "M", ms)
        self.assertEqual((round(v, 3), n), (0.55, 2))

    def test_one_candidate_label_per_mint_per_24h_and_bucket_counts_tokens(self):
        from test_nexus_v15 import Base as NxBase, pair, T0
        import nexus_v15 as nx
        from datetime import timedelta

        class T(NxBase):
            def runTest(inner):
                for k in range(3):                                   # same candidate in three scans, 30 min apart
                    inner.run_scan([pair("aaa", liq=60_000)], now=T0 + timedelta(minutes=30 * k))
                rows = [r for r in nx.load_rows(nx.SIGHTINGS) if r["decision"] == "CANDIDATE"]
                if rows:
                    inner.assertEqual(sum(r["label_this"] == "1" for r in rows), 1)
                inner.run_scan([pair("aaa", liq=60_000)], now=T0 + timedelta(hours=25))
                rows = [r for r in nx.load_rows(nx.SIGHTINGS) if r["decision"] == "CANDIDATE"]
                if rows:
                    inner.assertEqual(sum(r["label_this"] == "1" for r in rows), 2)   # new 24h window
        r = unittest.TextTestRunner(stream=io.StringIO()).run(T())
        self.assertTrue(r.wasSuccessful(), r.failures + r.errors)

    def test_shadow_deep_checks_in_red_go_to_their_own_file(self):
        from test_nexus_v15 import Base as NxBase, pair
        import nexus_v15 as nx

        class T(NxBase):
            def runTest(inner):
                inner.run_scan([pair("aaa", liq=60_000)], weather="RED")
                rows = nx.load_rows(nx.SIGHTINGS)
                inner.assertTrue(all(r["decision"] == "REJECT" and r["deep_checked"] == "0" for r in rows))
                inner.assertEqual(len(nx.load_rows(nx.SHADOW_DEEP)), 1)
        r = unittest.TextTestRunner(stream=io.StringIO()).run(T())
        self.assertTrue(r.wasSuccessful(), r.failures + r.errors)


class TestScoreInputsLog(unittest.TestCase):
    """eval-4 Phase 1 CUT: score inputs go to their own append-only file; sightings.csv keeps its exact schema."""
    def test_scan_logs_inputs_without_touching_sightings_schema(self):
        from test_nexus_v15 import Base as NxBase, pair
        import nexus_v15 as nx

        class T(NxBase):
            def runTest(inner):
                inner.run_scan([pair("aaa")])
                rows = nx.load_rows(nx.SCORE_INPUTS)
                inner.assertEqual(len(rows), 1)
                inner.assertEqual(set(rows[0]), set(nx.SCORE_INPUT_COLS))
                inner.assertNotIn("narrative", rows[0])
                ps = nx.load_rows(nx.POOL_STATE)
                inner.assertEqual(len(ps), 1)
                inner.assertEqual(set(ps[0]), set(nx.POOL_STATE_COLS))
                inner.assertEqual(ps[0]["liq_base"], "")              # fixture has no reserves: blank, never guessed
                inner.assertTrue(os.path.exists(nx.path(nx.DEEP_RESULTS)))
                with open(nx.path(nx.DEEP_RESULTS)) as f:
                    inner.assertEqual(f.readline().strip().split(","), nx.DEEP_RESULT_COLS)
                with open(nx.path(nx.SIGHTINGS)) as f:
                    inner.assertEqual(f.readline().strip().split(","), nx.SIGHT_COLS)
        r = unittest.TextTestRunner(stream=io.StringIO()).run(T())
        self.assertTrue(r.wasSuccessful(), r.failures + r.errors)
