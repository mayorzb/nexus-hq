"""Offline tests for candles24.py (24h archive). Fake GeckoTerminal, no network. python -m unittest test_candles24 -v"""
import csv, gzip, json, os, shutil, tempfile, unittest, urllib.error
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import candles24 as c24

T0 = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
NOW = T0 + timedelta(days=2)


def fake_gt(first_min=-60, last_min=1452, calls=None):
    """1-minute candles from t0+first_min to t0+last_min; honours limit and before_timestamp like the API."""
    allc = [[int(T0.timestamp()) + 60 * m, 1.0, 1.1, 0.9, 1.0, 5.0] for m in range(first_min, last_min + 1)]

    def get(url):
        q = parse_qs(urlparse(url).query)
        before, lim = int(q["before_timestamp"][0]), int(q["limit"][0])
        if calls is not None:
            calls.append(before)
        rows = [c for c in allc if c[0] <= before][-lim:]
        return {"data": {"attributes": {"ohlcv_list": list(reversed(rows))}}}
    return get


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.data = os.path.join(self.root, "data_v15")
        os.makedirs(self.data)
        with open(os.path.join(self.data, "sightings.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["sighting_id", "seen_at", "mint", "pool", "label_this", "protocol",
                                              "age_h", "b0_liquid"])
            w.writeheader()
            row = {"label_this": "0", "protocol": "eval-2", "b0_liquid": "1", "age_h": "5"}
            w.writerow(dict(row, sighting_id="S1", seen_at=T0.isoformat(), mint="M1", pool="P1"))
            w.writerow(dict(row, sighting_id="S2", seen_at=(NOW - timedelta(hours=1)).isoformat(), mint="M2", pool="P2"))  # not due
            w.writerow(dict(row, sighting_id="S3", seen_at=T0.isoformat(), mint="M3", pool="P3", age_h="1"))   # young
            w.writerow(dict(row, sighting_id="S4", seen_at=(T0 + timedelta(minutes=1)).isoformat(), mint="M1", pool="P1"))  # repeat mint

    def tearDown(self):
        shutil.rmtree(self.root)

    def manifest(self):
        with open(os.path.join(self.root, "candles24", "manifest.csv")) as f:
            return list(csv.DictReader(f))


class TestFetch(Base):
    def test_pages_back_and_covers_the_window(self):
        calls = []
        cs, pages = c24.fetch_window("P1", T0.timestamp(), fake_gt(calls=calls))
        self.assertEqual(pages, 2)
        self.assertEqual(cs[0][0], int(T0.timestamp()) - 15 * 60)
        self.assertEqual(cs[-1][0], int(T0.timestamp()) + 1452 * 60)
        self.assertEqual(len(cs), 15 + 1452 + 1)
        self.assertEqual(calls[1], calls[0] - 999 * 60 - 1)   # page 2 starts at page 1's oldest candle minus 1 s

    def test_first_candidate_sighting_is_queued_too(self):
        import csv as _csv
        p = os.path.join(self.data, "sightings.csv")
        rows = list(_csv.DictReader(open(p)))
        rows.append({"sighting_id": "C1", "seen_at": (T0 + timedelta(hours=2)).isoformat(), "mint": "M1", "pool": "P1",
                     "label_this": "1", "protocol": "eval-2", "age_h": "7", "b0_liquid": "1", "decision": "CANDIDATE"})
        with open(p, "w", newline="") as f:
            w = _csv.DictWriter(f, fieldnames=list(rows[-1]))
            w.writeheader()
            w.writerows([dict({"decision": ""}, **r) for r in rows])
        q = [sid for _, sid, _ in c24.queue(self.data, NOW)]
        self.assertIn("C1", q)
        self.assertIn("S1", q)

    def test_only_due_labelled_sightings_are_queued(self):
        s, rows = c24.run(self.data, now=NOW, get=fake_gt())
        self.assertEqual([r["sighting_id"] for r in rows], ["S1"])
        self.assertEqual(rows[0]["status"], "ok")

    def test_write_once_and_deterministic_bytes(self):
        c24.run(self.data, now=NOW, get=fake_gt())
        path = os.path.join(self.root, "candles24", "202611", "S1.json.gz")
        b1 = open(path, "rb").read()
        with self.assertRaises(FileExistsError):
            c24.write_once(path, b"x")
        self.assertEqual(open(path, "rb").read(), b1)
        self.assertEqual(c24.blob(json.loads(gzip.decompress(b1))), b1)
        s, rows = c24.run(self.data, now=NOW, get=fake_gt())             # final rows are not fetched again
        self.assertEqual(rows, [])
        self.assertEqual(s["already_final"], 1)

    def test_volume_kept_and_fields_named(self):                       # 17 Dec 2026: volume archived from now on
        c24.run(self.data, now=NOW, get=fake_gt())
        d = json.loads(gzip.decompress(open(os.path.join(self.root, "candles24", "202611", "S1.json.gz"), "rb").read()))
        self.assertEqual(d["fields"], ["ts", "o", "h", "l", "c", "v_usd"])
        self.assertTrue(all(len(c) == 6 and c[5] == 5.0 for c in d["candles"]))

    def test_rows_without_volume_still_archived(self):
        def no_vol(url):
            r = fake_gt()(url)
            r["data"]["attributes"]["ohlcv_list"] = [x[:5] for x in r["data"]["attributes"]["ohlcv_list"]]
            return r
        cs, _ = c24.fetch_window("P1", T0.timestamp(), no_vol)
        self.assertTrue(cs and all(len(c) == 5 for c in cs))

    def test_partial_and_empty(self):
        c24.run(self.data, now=NOW, get=fake_gt(last_min=300))
        self.assertEqual(self.manifest()[0]["status"], "partial")

    def test_empty_window(self):
        c24.run(self.data, now=NOW, get=fake_gt(first_min=5000, last_min=5001))
        self.assertEqual(self.manifest()[0]["status"], "empty")


class TestFailures(Base):
    def failing(self, code):
        def get(url):
            raise urllib.error.HTTPError(url, code, "x", None, None)
        return c24.paced(get, pace_s=0, sleep=lambda s: None)

    def test_429_retries_then_stays_queued(self):
        c24.run(self.data, now=NOW, get=self.failing(429))
        r = self.manifest()[0]
        self.assertEqual((r["status"], r["detail"][:8]), ("failed", "gave up "))

    def test_untestable_after_max_attempts(self):
        for _ in range(c24.MAX_ATTEMPTS):
            c24.run(self.data, now=NOW, get=self.failing(503))
        self.assertEqual([r["status"] for r in self.manifest()][-1], "untestable")
        s, rows = c24.run(self.data, now=NOW, get=self.failing(503))
        self.assertEqual(rows, [])

    def test_404_is_empty_not_failure(self):
        c24.run(self.data, now=NOW, get=self.failing(404))
        self.assertEqual(self.manifest()[0]["status"], "empty")

    def test_too_old_is_untestable_without_a_call(self):
        def boom(url):
            raise AssertionError("must not call the API")
        c24.run(self.data, now=T0 + timedelta(days=c24.HISTORY_DAYS + 10), get=boom)
        self.assertEqual(self.manifest()[0]["status"], "untestable")


if __name__ == "__main__":
    unittest.main()
