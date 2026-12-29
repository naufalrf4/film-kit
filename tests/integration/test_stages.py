import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.media import video_format

from filmkit.qa import stage_sheet


class StageSheetTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=str(self.root / "cache")))
        spec = json.loads(Path("starter/film.json").read_text())
        spec.update(width=256, height=384)
        spec["shots"][0].update({"in": 7, "out": 12})
        (self.root / "film.json").write_text(json.dumps(spec))
        lock = dict(shot="platform", size=[256, 384], fps=spec["fps"], track=[[i] for i in range(7, 12)])
        self.clay = self.root / "shape-v1"
        self.clay.mkdir()
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=64x96:r=1:d=3",
                "-vf",
                "setpts=2*PTS+7",
                "-fps_mode",
                "passthrough",
                "-frame_pts",
                "1",
                self.clay / "%06d.png",
            ],
            check=True,
        )
        self.passes = []
        for stage in ("clay", "wire", "material", "wear", "surfaces", "scatter", "sky", "lighting"):
            if stage == "clay":
                folder = self.clay
            else:
                folder = shutil.copytree(self.clay, self.root / f"{stage}-v2")
                self.passes.append(folder)
            report = dict(lock=lock, stage=stage, frames=[7, 9, 11])
            (folder / "review.json").write_text(json.dumps(report))

    def test_limited_grid_uses_matching_local_frame_and_cached_checks(self):
        image = self.root / "stages.png"
        info = stage_sheet(self.root, self.passes, self.clay, image)
        self.assertEqual((info["shot"], info["frame"]), ("platform", 9))
        self.assertEqual(len(info["stages"]), 8)
        self.assertEqual(info["warnings"], [])
        self.assertFalse(info["cached"])
        self.assertEqual(video_format(image)[2:], (1080, 1012))
        hit = stage_sheet(self.root, self.passes, self.clay, self.root / "again.png", frame=9)
        self.assertTrue(hit["cached"])
        self.assertEqual(image.read_bytes(), (self.root / "again.png").read_bytes())
        with self.assertRaises(ValueError):
            stage_sheet(self.root, self.passes, self.clay, image)
        # Even an off-sheet frame must invalidate cached findings.
        (self.passes[-1] / "000011.png").write_bytes(b"damaged")
        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
            stage_sheet(self.root, self.passes, self.clay, self.root / "bad.png")
        self.assertFalse((self.root / "bad.png").exists())

    def test_mismatch_repetition_and_missing_sample(self):
        output = self.root / "close.png"
        for bad in ([], self.passes * 2, self.passes[:1] * 2, [self.clay]):
            with self.assertRaises(ValueError):
                stage_sheet(self.root, bad, self.clay, output)
        with self.assertRaisesRegex(ValueError, "frame"):
            stage_sheet(self.root, self.passes, self.clay, output, frame=8)
        wire = self.passes[0]
        shutil.copyfile(wire / "000007.png", wire / "000009.png")
        data = stage_sheet(self.root, [wire], self.clay, output, moving=True)
        self.assertTrue(any("wire" in item and "repeated" in item for item in data["warnings"]))
        metadata = wire / "review.json"
        changed = json.loads(metadata.read_text())
        changed["lock"]["track"][1].append(35)
        metadata.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            stage_sheet(self.root, [wire], self.clay, self.root / "drift.png", moving=True)
