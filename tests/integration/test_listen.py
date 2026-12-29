"""Synthetic test signals only. No private media, network or commercial service."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from array import array
from pathlib import Path
from unittest.mock import patch

from filmkit.listen import compare, measure


class ListenTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def signal(self, name, levels=(0.2,), seconds=1, lead=0, tail=0, rate=44100):
        path = self.root / (name + ".wav")
        samples = array("h", [0]) * round(lead * rate) * len(levels)
        for i in range(round(seconds * rate)):
            value = math.sin(2 * math.pi * 500 * i / rate)
            samples.extend(max(-32768, min(32767, round(l * value * 32767))) for l in levels)
        samples.extend(array("h", [0]) * round(tail * rate) * len(levels))
        if sys.byteorder == "big":
            samples.byteswap()
        with wave.open(str(path), "wb") as out:
            out.setparams((len(levels), 2, rate, 0, "NONE", ""))
            out.writeframes(samples.tobytes())
        return path

    def test_duration_loudness_and_silence(self):
        path = self.signal("voice with pauses", lead=0.1, tail=0.5)
        row = measure(path)
        self.assertEqual(row["seconds"], 1.6)
        self.assertEqual(row["sample_rate"], 44100)
        self.assertAlmostEqual(row["silence"]["leading"], 0.1, places=3)
        self.assertAlmostEqual(row["silence"]["trailing"], 0.5, places=3)
        self.assertAlmostEqual(row["true_peak_db"], -13.98, places=1)
        self.assertIsNotNone(row["lufs"])
        self.assertEqual(row["mono_loss_db"], 0)

    def test_technical_ranking_and_cancellation(self):
        normal = self.signal("normal", (0.2, 0.2))
        inverted = self.signal("cancel", (0.2, -0.2))
        partial = self.signal("partial", (0.2, -0.15))
        clipping = self.signal("clipped", (2,))
        silent = self.signal("empty", (0,))
        result = compare("vo", [silent, inverted, clipping, partial, normal], seconds=1)
        rows = result["ranking"]
        self.assertEqual(Path(rows[0]["path"]), normal)
        self.assertFalse(rows[0]["flags"])
        flags = {Path(row["path"]): row["flags"] for row in rows}
        self.assertIn("no_signal", flags[silent])
        self.assertIn("clip_risk", flags[clipping])
        self.assertIn("mono_cancellation", flags[inverted])
        self.assertIn("mono_loss", flags[partial])
        json.dumps(result, allow_nan=False)

    def test_short_effect_and_explicit_targets(self):
        click = self.signal("contact", seconds=0.1, rate=48000)
        row = compare("sfx", [click], seconds=0.15)["ranking"][0]
        self.assertIsNone(row["lufs"])
        self.assertEqual(row["flags"], [])
        row = compare("sfx", [click], seconds=0.3, target_lufs=-16, peak_db=-20)["ranking"][0]
        self.assertCountEqual(row["flags"], ["duration", "loudness_unavailable", "peak_limit"])

    def test_encoded_master_offsets_and_strict_exit(self):
        voice = self.signal("voice", seconds=0.6, rate=48000)
        video = self.root / "test.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=black:s=64x64:r=24:d=1",
                "-i",
                voice,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                video,
            ],
            check=True,
        )
        command = [sys.executable, "-m", "filmkit.listen", "master", video, "--strict"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        row = json.loads(result.stdout)["ranking"][0]
        self.assertIn("av_timing", row["flags"])
        self.assertAlmostEqual(row["av_offset_ms"]["end"], -400, delta=25)

    def test_reject_invalid_request(self):
        for args in (dict(seconds=float("nan")), dict(target_lufs=1), dict(peak_db=1), dict(match="click")):
            with self.assertRaises(ValueError):
                compare("master", [self.root], **args)
        with self.assertRaises(ValueError):
            measure(self.root)

    @patch("filmkit.listen.measure")
    @patch("filmkit.listen.subprocess.run")
    def test_optional_earshot_is_offline_and_separate(self, run, meter):
        meter.return_value = dict(path="/tmp/fx.wav", true_peak_db=-3, mono_loss_db=0)
        run.return_value.stdout = '{"results":[{"path":"/tmp/fx.wav","verdict":"weak","z":0.1}]}'
        report = compare("sfx", [Path("/tmp/fx.wav")], match="metal impact")
        self.assertEqual(report["ranking"][0]["flags"], [])
        self.assertEqual(report["semantic"]["matches"][0]["verdict"], "weak")
        self.assertEqual(run.call_args.kwargs["env"]["EARSHOT_OFFLINE"], "1")
        run.side_effect = subprocess.CalledProcessError(1, "earshot", stderr="missing listen extra")
        report = compare("sfx", [Path("/tmp/fx.wav")], match="metal impact")
        self.assertFalse(report["semantic"]["available"])
        self.assertEqual(len(report["ranking"]), 1)
