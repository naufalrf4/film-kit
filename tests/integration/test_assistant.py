import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.effects import command
from filmkit.qc import analyze
from filmkit.sheet import edit_marks, sample, select, sheet
from filmkit.specification import COLOR_FILTER

from filmkit.assets import find


class AssistantTest(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(select([0] * 47), [0, 47])
        chosen = select([1] * 47, [15, 16])
        self.assertTrue({0, 15, 16, 47} <= set(chosen))
        self.assertEqual(len(chosen), 8)
        with self.assertRaises(ValueError):
            select([1], [2])

    def test_edit_sampling(self):
        shots = [
            {"id": "one", "in": 5, "out": 25},
            {"id": "two", "in": 100, "out": 120, "story": {"reveal": 3}},
            {"id": "three", "in": 0, "out": 10},
        ]
        spans = edit_marks(shots)
        flags = dict(exposure_jumps=[20, 40], possible_freezes=[33])
        chosen = sample([0] * 49, flags, [6], spans)
        self.assertTrue({0, 6, 10, 23, 32, 33, 45, 49}.issubset(chosen))
        self.assertEqual(flags["exposure_jumps"], [])
        with self.assertRaisesRegex(ValueError, "length"):
            sample([0] * 48, flags, [], spans)
        shots[1]["story"]["reveal"] = 20
        with self.assertRaisesRegex(ValueError, "reveal"):
            edit_marks(shots)

    def test_small_flash_is_visible_in_decoded_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "local.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=0x202020:s=192x108:r=24:d=1",
                    "-vf",
                    "drawbox=x=32:y=60:w=16:h=12:c=white:t=fill:enable='eq(n,12)'," + COLOR_FILTER,
                    "-c:v",
                    "libx264",
                    video,
                ],
                check=True,
            )
            report = analyze(
                video, dict(width=192, height=108, fps=24, shots=[{"id": "glass", "in": 0, "out": 24}])
            )
            self.assertTrue(report["technical_ok"], report["findings"])
            (peak,) = report["shots"][0]["local_flash"]
            self.assertEqual((peak["frame"], peak["cell"]), (12, [2, 5]))
            self.assertFalse(report["shots"][0]["flicker"])
            (finding,) = [item for item in report["findings"] if item["code"] == "local_flash"]
            self.assertIn("column 3/12, row 6/9", finding["cause"])
            self.assertEqual((finding["severity"], finding["frame"], finding["stop"]), ("MEDIUM", 12, 13))

    def test_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "clip.mp4"
            png = Path(tmp) / "sample.png"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=128x72:rate=12:duration=1",
                    video,
                ],
                check=True,
            )
            report = sheet(video, png, [3])
            self.assertEqual(report["frames"], 12)
            self.assertIn(3, report["selected"])
            with self.assertRaises(ValueError):
                sheet(video, png)

    def test_sound(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "Click.wav"
            self.assertIn("--seed", command("earshot", "click", path))
            self.assertIn("text-to-sound-effects", command("elevenlabs", "click", root / "fx.mp3"))
            path.touch()
            (root / ".click.wav").touch()
            (root / "click-link.wav").symlink_to(path)
            self.assertEqual(list(find(root, "sound", "click")), ["Click.wav"])
            with self.assertRaises(ValueError):
                command("earshot", "click", path)

    def test_standalone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "example"
            subprocess.run([sys.executable, "-m", "filmkit", "new", "--study", root], check=True)
            self.assertTrue((root / "docs/getting-started/start.md").is_file())
            self.assertTrue((root / "knowledge/story.md").is_file())
            data = subprocess.check_output([sys.executable, "-m", "filmkit", "brief"], cwd=root)
            report = json.loads(data)
            self.assertEqual((report["next"], report["frames"]), ("story", 120))
            spec = json.loads((root / "film.json").read_text())
            spec["shots"][0]["proxy"] = "proxy.mp4"
            spec["mix"] = "config/mix.example.json"
            (root / "film.json").write_text(json.dumps(spec))
            data = subprocess.check_output([sys.executable, "-m", "filmkit", "brief"], cwd=root)
            report = json.loads(data)
            self.assertEqual(report["next"], "inputs")
            self.assertIn("voice.wav", report["first"])
            self.assertIn("proxy.mp4", report["first"])
            self.assertNotIn("stages", report)
