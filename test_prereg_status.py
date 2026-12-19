"""Tripwires from PREREG_STATUS.json: a rejected arm must stay off, and the live rules hash must not equal its parked hash."""
import json, os, unittest

import nexus_v15 as nx

HERE = os.path.dirname(os.path.abspath(__file__))


class PreregStatus(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(HERE, "PREREG_STATUS.json")) as fh:
            self.entries = json.load(fh)["entries"]

    def test_rejected_arms_stay_off(self):
        for e in self.entries:
            if e["status"] != "rejected":
                continue
            with self.subTest(e["id"]):
                self.assertEqual(getattr(nx, e["flag"]), e["flag_required_value"],
                                 f"{e['flag']} re-enabled while {e['id']} is rejected")
                self.assertNotEqual(nx.rules_version(), e["parked_rules_hash"],
                                    f"live rules hash equals the parked hash of rejected {e['id']}")

    def test_front_b_parked_record_matches(self):
        e = next(x for x in self.entries if x["id"] == "eval5-a5-front-b")
        self.assertEqual(nx.FRONT_B_PARKED["rules_hash"], e["parked_rules_hash"])
        self.assertEqual(nx.FRONT_B_PARKED["forensic_commit"], e["forensic_commit"])
        self.assertEqual(nx.rules_version(), e["off_rules_hash"])
        p = e["parked_parameters"]
        self.assertEqual([list(x) for x in nx.FRONT_B_SPLIT], p["FRONT_B_SPLIT"])
        self.assertEqual((nx.FRONT_B_GOVERNOR_S, nx.FRONT_B_API_KILL, nx.DEEP_CHECKS_PER_RUN),
                         (p["FRONT_B_GOVERNOR_S"], p["FRONT_B_API_KILL"], p["DEEP_CHECKS_PER_RUN"]))

    def test_parked_hash_reproduces_when_flag_restored(self):
        old = nx.FRONT_B
        try:
            nx.FRONT_B = True
            e = next(x for x in self.entries if x["id"] == "eval5-a5-front-b")
            self.assertEqual(nx.rules_version(), e["parked_rules_hash"])
        finally:
            nx.FRONT_B = old


if __name__ == "__main__":
    unittest.main()
