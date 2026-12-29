import math
import unittest

from modules.blender.traffic.traffic import lane, pose


class TrafficTest(unittest.TestCase):
    def test_clockwise_forward(self):
        for angle in lane(42, 5, 20, 10):
            x, y, yaw = pose((0, 0), 42, 5, angle, 0)
            u, v, _ = pose((0, 0), 42, 5, angle, 0.01)
            self.assertLess(x * v - y * u, 0)
            self.assertAlmostEqual((u - x) * -math.sin(yaw) + (v - y) * math.cos(yaw), 0.05, places=5)

    def test_spacing_and_wrap(self):
        for seed in range(40):
            phases = lane(45, 7, 17, seed)
            self.assertEqual(phases, lane(45, 7, 17, seed))
            for a, b in zip(phases, phases[1:] + [phases[0] + math.tau]):
                self.assertGreater((b - a) * 45, 6.6)
        with self.assertRaises(ValueError):
            lane(10, 3, 30, 0)

    def test_temporal_anomalies(self):
        import subprocess
        import tempfile
        from pathlib import Path

        from filmkit.temporal import scan

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blink.mkv"
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "gray",
                    "-video_size",
                    "90x160",
                    "-i",
                    "-",
                    "-c:v",
                    "ffv1",
                    path,
                ],
                input=bytes(28800) + bytes([255]) * 14400,
                check=True,
            )
            result = scan(path)
            self.assertEqual(result["possible_freezes"], [1])
            self.assertEqual(result["exposure_jumps"], [2])
