"""A cue must read as a reaction. Different actors may vary, never the endpoints."""

import random
import unittest

from modules.blender.characters.performance import Performance, stride_time


class PerformanceTest(unittest.TestCase):
    def test_eye_head_body_order_and_pose_repeatability(self):
        args = dict(seed=32, gaze=[(12, 1, 0.2)], shifts=[(14, 0.8)], nods=[(34, 0.8)], blinks=[29])
        cue = Performance(0, 50, 24, **args)
        self.assertEqual(cue.pose(9)["look"], (0, 0))
        self.assertGreater(cue.pose(13)["look"][0], 0.4)
        self.assertEqual(cue.pose(13)["head"][2], 0)
        self.assertGreater(cue.pose(16)["head"][2], 0)
        self.assertEqual(cue.pose(16)["torso"][2], 0)
        self.assertGreater(cue.pose(23)["torso"][2], 0)
        self.assertLess(cue.pose(23)["look"][0], cue.pose(14)["look"][0])
        self.assertEqual(cue.pose(29)["blink"], 1)
        self.assertAlmostEqual(cue.pose(30)["weight"], 0.8)
        other = Performance(0, 50, 24, **args)
        self.assertEqual([cue.pose(f) for f in range(50)], [other.pose(f) for f in range(50)])

    def test_eye_darts_never_move_the_pelvis(self):
        common = dict(first=0, stop=46, fps=24, seed=4, shifts=[(6, 0.28)])
        plain = Performance(**common)
        alert = Performance(**common, darts=[(13, -0.56, 0.3), (31, 0.43, 0.4)])
        for frame in range(46):
            first, second = plain.pose(frame), alert.pose(frame)
            if frame == 32:
                self.assertNotEqual(first["look"], second["look"])
            first.pop("look")
            second.pop("look")
            self.assertEqual(first, second)

    def test_gesture_arcs_stay_in_control(self):
        import math

        from modules.blender.characters.gesture import Gesture

        keys = [
            (0, (0, 0, 0.8), (0, 0, -1), 0, 0.4, 0),
            (9, (0.1, -0.3, 1.15), (0, -1, 0), 0.25, 0.12, 0.17),
            (13, (0.1, -0.3, 1.15), (-0.1, -1, 0), 0.32, 0.12, 0.10),
            (24, (0, 0, 0.9), (0, 0, -1), 0, 0.4, 0),
        ]
        path = Gesture(keys)
        for f in range(-4, 29):
            wrist, aim, roll, curl, lift = path.sample(f)
            self.assertAlmostEqual(math.hypot(*aim), 1)
            self.assertTrue(0.8 <= wrist[-1] <= 1.15 and 0.12 <= curl <= 0.4)
            if 9 <= f <= 13:
                self.assertEqual(wrist, keys[1][1])
        for bad in (keys[:1], keys[::-1], [keys[0], (5, (0, 0, 0), (0, 0, 1), 0, 0.2, 0)]):
            with self.assertRaises(ValueError):
                Gesture(bad)

    def test_stride_clock_preserves_foot_order_and_distance(self):
        rng = random.Random(172)
        for seed in range(100):
            stop = rng.randint(2, 250)
            fps = rng.choice([12, 24, 25, 30, 48, 60])
            cue = Performance(0, stop, fps, seed=seed)
            duration = (stop - 1) / fps
            clock = [stride_time(i / fps, duration, cue.phase) for i in range(stop)]
            self.assertEqual((clock[0], clock[-1]), (0, duration))
            self.assertTrue(all(0.85 < (b - a) * fps < 1.15 for a, b in zip(clock, clock[1:])))

    def test_invalid_performance(self):
        for kwargs in (
            dict(gaze=[(5, 2, 1)]),
            dict(gaze=[(5, 1, 0), (3, 0, 0)]),
            dict(blinks=[24]),
            dict(nods=[(1, float("nan"))]),
            dict(shifts=[(1, True)]),
        ):
            with self.assertRaises(ValueError):
                Performance(0, 24, 24, **kwargs)
