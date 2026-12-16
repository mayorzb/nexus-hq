"""eval-5 addendum 6: entry-trigger logic on synthetic candles (no real data)."""
import unittest
import entry_trigger as ET

T0 = 1_800_000_000


def flat(t_from_min, t_to_min, px=1.0, every=1, hi_bump=0.0):
    return [(T0 + m * 60, px, px * (1 + hi_bump), px * 0.999, px) for m in range(t_from_min, t_to_min, every)]


class Triggers(unittest.TestCase):
    def test_bo_ignores_breakouts_before_watch_window(self):
        cs = flat(-15, 30) + [(T0 + 30 * 60, 1, 1.5, 1, 1.4)] + flat(31, 200, 1.2)
        self.assertIsNone(ET.trigger_bo(cs, T0))          # 1.4 high at 30 min sets the bar; 1.2 never beats it

    def test_bo_fires_first_close_above_running_high(self):
        cs = flat(-15, 90) + [(T0 + 90 * 60, 1, 1.05, 1, 1.02)] + flat(91, 200, 1.02)
        self.assertEqual(ET.trigger_bo(cs, T0), T0 + 90 * 60)

    def test_as_needs_surge_and_up_move(self):
        quiet = flat(-15, 120, every=4)                    # ~3.75 active minutes per 15
        burst_up = [(T0 + m * 60, 1, 1.01, 1, 1.0 + 0.001 * (m - 119)) for m in range(120, 135)]
        self.assertEqual(ET.trigger_as(quiet + burst_up, T0), T0 + 130 * 60)   # 11 burst minutes + quiet minute 117 = 12 active
        burst_down = [(T0 + m * 60, 1, 1.0, 0.98, 0.99 - 0.001 * (m - 120)) for m in range(120, 135)]
        self.assertIsNone(ET.trigger_as(quiet + burst_down, T0))

    def test_as_no_fire_when_always_busy(self):
        self.assertIsNone(ET.trigger_as(flat(-15, 400), T0))   # 15/15 active vs a 15/15 average: not 2x


class Trade(unittest.TestCase):
    def test_entry_delay_and_time_exit(self):
        cs = flat(0, 400)
        self.assertAlmostEqual(ET.trade(cs, T0 + 120, 2.0), 100 * (1.0 / 1.0 - 1) - 2.0, places=6)

    def test_trailing_stop(self):
        cs = [(T0 + 120, 1, 1, 1, 1), (T0 + 180, 1, 2.0, 1.9, 2.0), (T0 + 240, 2, 2, 1.6, 1.6)] + flat(5, 300, 1.6)
        self.assertAlmostEqual(ET.trade(cs, T0 + 120, 0.0), 60.0, places=6)   # LOW 1.6 <= 2.0 * 0.85

    def test_rug(self):
        cs = [(T0 + 120, 1, 1, 1, 1), (T0 + 180, 1, 1, 0.05, 0.05)]
        self.assertEqual(ET.trade(cs, T0 + 120, 2.0), -100.0)

    def test_no_entry_and_unscorable_end(self):
        self.assertIsNone(ET.trade(flat(10, 300), T0 + 120, 2.0))            # first candle 8 min late
        self.assertIsNone(ET.trade(flat(2, 100), T0 + 120, 2.0))             # data stops long before 240 min


if __name__ == "__main__":
    unittest.main()
