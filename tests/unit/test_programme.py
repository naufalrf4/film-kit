"""A measured shift, a repeated sound and silence must remain distinguishable offline."""

import random
import unittest

from filmkit.programme import RATE, correlation


class DelayTest(unittest.TestCase):
    def test_positive_means_late_and_dc_and_gain_do_not_move_the_peak(self):
        rng = random.Random(188)
        x = [rng.randint(-1000, 1000) for _ in range(1200)]
        for shift in (0, 4, 5, 27, -94):
            y = [x[i - shift] * 3 + 45 if 0 <= i - shift < len(x) else 45 for i in range(len(x))]
            result = correlation(x, y, 24)
            self.assertEqual(result["delay_ms"], 1000 * shift / RATE)
            self.assertEqual(result["status"], "near_zero" if abs(shift) <= 4 else "shift")
        self.assertEqual(correlation(x, list(reversed(x)), 24)["status"], "low_match")
        self.assertEqual(correlation(x, [0] * len(x), 24)["status"], "one_silent")
        self.assertEqual(correlation([1] * len(x), [3] * len(x), 24)["status"], "no_signal")

    def test_tone_cannot_prove_timing(self):
        repeated = [500, -250, -500, 250] * 320
        result = correlation(repeated, repeated, 25)
        self.assertEqual(result["status"], "ambiguous")
        self.assertIsNone(result["delay_ms"])
