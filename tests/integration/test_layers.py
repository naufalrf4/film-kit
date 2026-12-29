import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.layers import layers
from filmkit.media import probe, verify_video
from filmkit.plan import changes, fingerprint, snapshot
from filmkit.preview import preview
from filmkit.production import cache

from filmkit.delivery import _composite


class LayerTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=str(self.root)))
        self.shot = {"id": "sign", "in": 4, "out": 12, "beat": "Open shop", "inputs": ["art.md"]}
        self.spec = dict(fps=8, width=96, height=64, render={}, shots=[self.shot])
        (self.root / "art.md").write_text("night")
        self.item = {"id": "neon", "in": 6, "out": 11, "at": [2, 4], "to": [50, 4], "file": "sign.png"}

    def sample(self, name, color, alpha=True):
        path = self.root / name
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"color=c={color}:s=32x32,format={'rgba' if alpha else 'rgb24'}",
                "-frames:v",
                "1",
                path,
            ],
            check=True,
        )
        return path

    def test_reject_bad_intervals_and_duplicates(self):
        for fields in ({"in": 3}, {"out": 20}, {"at": [0.1, 1]}, {"fade": [1, 4]}, {"id": "ABC"}):
            self.shot["layers"] = [dict(self.item, **fields)]
            with self.assertRaises(ValueError):
                list(layers(self.shot))
        self.shot["layers"] = [self.item, self.item]
        with self.assertRaises(ValueError):
            list(layers(self.shot))

    def test_composite_and_preview(self):
        self.sample("sign.png", "red")
        background = self.root / "still.png"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=black:s=96x64",
                "-frames:v",
                "1",
                background,
            ],
            check=True,
        )
        self.shot["proxy"] = "still.png"
        sha = fingerprint(background)
        for i in range(4, 12):
            path = self.root / f"{i:06}.png"
            path.hardlink_to(background)
            path.with_suffix(".sha256").write_text(sha)
        before = snapshot(self.root, self.spec)
        self.shot["layers"] = [self.item]
        after = snapshot(self.root, self.spec)
        delta = changes(after, before)
        self.assertEqual(delta["frames"], 0)
        self.assertEqual(delta["composite_shots"], ["sign"])
        self.assertEqual(changes(after, json.loads(json.dumps(after)))["composite_shots"], [])
        preview(self.root, self.spec, self.root / "proxy.mp4")
        output = _composite(self.root, self.spec, self.shot, self.root)
        pixels = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", output, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        )

        def red(frame, x):
            return pixels[((frame * 64 + 16) * 96 + x) * 3]

        self.assertLess(red(1, 12), 12)
        self.assertGreater(red(2, 12), 220)
        self.assertLess(red(2, 62), 12)
        self.assertGreater(red(6, 62), 220)
        self.assertLess(red(7, 62), 12)
        with patch("filmkit.delivery.compose", side_effect=AssertionError("unexpected re-encode")):
            self.assertEqual(_composite(self.root, self.spec, self.shot, self.root), output)
        self.item["fade"] = [1, 2]
        self.assertNotEqual(_composite(self.root, self.spec, self.shot, self.root), output)
        self.sample("opaque.png", "blue", False)
        self.item["file"] = "opaque.png"
        with self.assertRaisesRegex(ValueError, "alpha"):
            _composite(self.root, self.spec, self.shot, self.root)
        self.assertEqual(len(list((cache(self.root) / "composite").glob("*/video.mp4"))), 2)

    @unittest.skipUnless(hasattr(os, "sched_getaffinity"), "Linux CPU affinity required")
    def test_rebuild_with_fewer_cpus(self):
        available = os.sched_getaffinity(0)
        if len(available) < 2:
            self.skipTest("Requires two schedulable cores")
        self.spec.update(width=192, height=288)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=192x288:r=8:d=1",
                "-start_number",
                "4",
                self.root / "%06d.png",
            ],
            check=True,
        )
        for frame in self.root.glob("*.png"):
            frame.with_suffix(".sha256").write_text(fingerprint(frame))
        initial = _composite(self.root, self.spec, self.shot, self.root)
        with patch.dict(os.environ, XDG_CACHE_HOME=str(self.root / "fresh")):
            try:
                os.sched_setaffinity(0, {min(available)})
                rebuilt = _composite(self.root, self.spec, self.shot, self.root)
            finally:
                os.sched_setaffinity(0, available)
        self.assertNotEqual(initial, rebuilt)
        self.assertEqual(fingerprint(initial), fingerprint(rebuilt))

    def test_reframe_before_titles_without_revisiting_3d(self):
        source = self.root / "chart.png"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=blue:s=96x64,drawbox=x=32:y=0:w=64:h=64:c=green:t=fill",
                "-frames:v",
                "1",
                source,
            ],
            check=True,
        )
        self.shot["proxy"] = source.name
        for i in range(4, 12):
            frame = self.root / f"{i:06}.png"
            frame.hardlink_to(source)
            frame.with_suffix(".sha256").write_text(fingerprint(source))
        before = snapshot(self.root, self.spec)
        self.shot["crop"] = [32, 0, 64, 64]
        delta = changes(snapshot(self.root, self.spec), before)
        self.assertEqual(delta["frames"], 0)
        self.assertEqual(delta["composite_shots"], ["sign"])
        unlabelled = _composite(self.root, self.spec, self.shot, self.root)
        self.assertEqual(probe(unlabelled, "-show_streams")["streams"][0]["width"], 64)
        self.sample("sign.png", "red")
        self.shot["layers"] = [{"id": "badge", "file": "sign.png", "at": [0, 0]}]
        labelled = _composite(self.root, self.spec, self.shot, self.root)
        self.assertNotEqual(labelled, unlabelled)
        pixels = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                labelled,
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
        self.assertEqual(len(pixels), 64 * 64 * 3)
        self.assertGreater(pixels[(64 * 8 + 8) * 3], 225)
        self.assertGreater(pixels[(64 * 56 + 8) * 3 + 1], 100)
        proxy = self.root / "square.mp4"
        preview(self.root, self.spec, proxy)
        stream = probe(proxy, "-show_streams")["streams"][0]
        self.assertEqual((stream["width"], stream["height"]), (540, 540))
        self.shot.pop("crop")
        with self.assertRaisesRegex(ValueError, "aspect"):
            verify_video(proxy, self.spec, final=False)

    def test_post_only_costs_no_cycles_frames(self):
        before = snapshot(self.root, self.spec)
        self.shot["grade"] = {
            "bloom": 0.5,
            "radius": 3,
            "threshold": 0.42,
            "saturation": 0.84,
            "contrast": 1.1,
        }
        after = snapshot(self.root, self.spec)
        self.assertEqual(changes(after, before)["frames"], 0)
        self.assertEqual(changes(after, before)["composite_shots"], ["sign"])
        proxy = self.root / "light.png"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=black:s=96x64,drawbox=x=34:y=23:w=28:h=18:c=white:t=fill",
                "-frames:v",
                "1",
                proxy,
            ],
            check=True,
        )
        self.shot["proxy"] = "light.png"
        for i in range(4, 12):
            frame = self.root / f"{i:06}.png"
            frame.hardlink_to(proxy)
            frame.with_suffix(".sha256").write_text(fingerprint(proxy))
        preview(self.root, self.spec, self.root / "graded.mp4")
        path = _composite(self.root, self.spec, self.shot, self.root)
        pixels = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
        )
        self.assertGreater(pixels[32 * 96 + 32], pixels[32 * 96 + 12] + 6)
        self.assertGreater(pixels[32 * 96 + 42], 245)
        for error in (
            {"contrast": True},
            {"bloom": -1},
            {"radius": 15},
            {"filter": "raw"},
            {"saturation": float("nan")},
            [12],
        ):
            self.shot["grade"] = error
            with self.assertRaises(ValueError):
                snapshot(self.root, self.spec)
