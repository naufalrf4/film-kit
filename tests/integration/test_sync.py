import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.media import video_format
from filmkit.programme import compare_programme
from filmkit.sync import sync


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=str(self.root / "cache")))
        self.video = self.root / "motion.mp4"
        self.stem = self.root / "voice.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=96x64:r=24:d=1",
                "-f",
                "lavfi",
                "-i",
                "anoisesrc=s=47:d=0.022:r=48000,adelay=504,apad=whole_len=48000",
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                self.video,
                "-map",
                "1:a",
                "-c:a",
                "pcm_s16le",
                self.stem,
            ],
            check=True,
        )

    def test_programme_has_identical_duration_but_late_sound(self):
        spec = dict(
            width=96,
            height=64,
            fps=24,
            shots=[{"id": "quiet", "in": 0, "out": 7}, {"id": "hit", "in": 9, "out": 26}],
        )
        normal = compare_programme(self.video, self.stem, spec)
        self.assertEqual([r["status"] for r in normal["windows"]], ["no_signal"] * 2 + ["near_zero"] * 2)
        late = self.root / "late.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                self.video,
                "-i",
                self.stem,
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "copy",
                "-af",
                "adelay=48,atrim=end_sample=48000",
                "-c:a",
                "aac",
                late,
            ],
            check=True,
        )
        result = compare_programme(late, self.stem, spec)
        self.assertEqual(result["container_offset_ms"], dict(start=0.0, end=0.0))
        self.assertFalse(normal["findings"])
        self.assertEqual({row["code"] for row in result["findings"]}, {"shift"})
        self.assertEqual(result["artistic"], "HUMAN_REVIEW_REQUIRED")
        for row in result["windows"][2:]:
            self.assertEqual((row["shot"], row["frame"], row["stop"]), ("hit", 7, 24))
            self.assertEqual(row["status"], "shift")
            self.assertAlmostEqual(row["delay_ms"], 48, delta=0.25)
        short = self.root / "brief.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-i", self.stem, "-t", "0.9", short], check=True)
        with self.assertRaisesRegex(ValueError, "span"):
            compare_programme(late, short, spec)

    def test_isolated_impact_under_corresponding_frame(self):
        for name, stem in (("mix", None), ("voice", self.stem)):
            path = self.root / f"{name}.png"
            report = sync(self.video, path, 12, stem=stem, rect=[10, 4, 48, 56])
            self.assertEqual(report["selected"], list(range(9, 17)))
            self.assertEqual(video_format(path)[2:], (1600, 338))
            raw = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    path,
                    "-vf",
                    "crop=1600:76:0:262,format=gray",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            energy = [
                sum(sum(raw[y * 1600 + i * 200 + 4 : y * 1600 + (i + 1) * 200 - 4]) for y in range(76))
                for i in range(8)
            ]
            self.assertEqual(energy.index(max(energy)), 3)
            self.assertGreater(energy[3], 1.5 * max(energy[:3] + energy[4:]))
            self.assertFalse(report["cached"])
        again = sync(self.video, self.root / "cached.png", 12, stem=self.stem, rect=[10, 4, 48, 56])
        self.assertTrue(again["cached"])

    def test_window_stays_in_clip_and_requires_matching_audio(self):
        for anchor, first in ((0, 0), (23, 16)):
            report = sync(self.video, self.root / f"{anchor}.png", anchor)
            self.assertEqual(report["selected"], list(range(first, first + 8)))
        bad = self.root / "bad.png"
        for anchor in (-1, 24):
            with self.assertRaisesRegex(ValueError, "frame"):
                sync(self.video, bad, anchor)
        with self.assertRaisesRegex(ValueError, "ROI"):
            sync(self.video, bad, 10, rect=[20, 10, 93, 32])
        short = self.root / "short.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-i", self.stem, "-t", "0.4", short], check=True)
        with self.assertRaisesRegex(ValueError, "audio"):
            sync(self.video, bad, 12, stem=short)
        self.assertFalse(bad.exists())
