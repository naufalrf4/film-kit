import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.brief import missing
from filmkit.farm.bundle import stage
from filmkit.media import verify_video
from filmkit.plan import changes, read, snapshot
from filmkit.plates import ingest
from filmkit.preview import preview
from filmkit.production import signatures

from filmkit.delivery import finish


class PlateTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=str(self.root / "cache")))
        self.first = self.root / "shot A-0098.png"
        self.output = self.root / "plates/scene"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=96x64:r=8:d=1",
                "-start_number",
                "98",
                self.root / "shot A-%04d.png",
            ],
            check=True,
        )
        self.shot = {"id": "take", "in": 1, "out": 7, "beat": "Muncul", "plate": "plates/scene"}
        self.spec = dict(version=1, fps=8, width=96, height=64, shots=[self.shot])
        self.manifest = self.root / "film.json"
        self.manifest.write_text(json.dumps(self.spec))

    def test_numbered_input_never_requires_blender_or_the_original(self):
        spec = read(self.root)
        self.assertEqual(missing(self.root, spec), ["plates/scene/plate.json"])
        info = ingest(self.first, self.output, 8, 8)
        self.assertEqual(info["frames"], 8)
        self.assertEqual(missing(self.root, spec), [])
        self.first.unlink()
        old = snapshot(self.root, spec)
        self.assertEqual(changes(old, {})["frames"], 0)
        self.assertEqual(changes(old, {})["composite_shots"], ["take"])
        with self.assertRaises(ValueError):
            stage(self.root, "take", self.root / "test.blend", self.root / "jobs/take")
        target = self.root / "review.mp4"
        with patch("filmkit.delivery.inspect", side_effect=AssertionError("Unexpected Blender job")):
            finish(self.root, spec, self.root / "jobs", None, target)
        verify_video(target, spec, True)
        # Cached video must never hide a changed input.
        (self.output / "000004.png").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "frame 4"):
            finish(self.root, spec, self.root / "jobs", None, self.root / "corrupt.mp4")
        self.assertFalse((self.root / "corrupt.mp4").exists())

    def test_sources_never_partially_import_or_replace_a_directory(self):
        for first, count, fps in (
            (self.first, 9, 8),
            (self.first, 0, 8),
            (self.first, 8, 0),
            (self.root / "x.png", 1, 8),
        ):
            with self.assertRaises((ValueError, FileNotFoundError)):
                ingest(first, self.output, count, fps)
            self.assertFalse(self.output.exists())
        last = self.root / "shot A-0105.png"
        last.unlink()
        last.symlink_to(self.first)
        with self.assertRaises(ValueError):
            ingest(self.first, self.output, 8, 8)
        last.unlink()
        last.write_bytes(b"not a frame")
        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
            ingest(self.first, self.output, 8, 8)
        self.assertFalse(self.output.exists())
        ingest(self.first, self.output, 7, 8)
        with self.assertRaises(ValueError):
            ingest(self.first, self.output, 6, 8)

    def test_changed_resolution_inside_sequence_is_rejected(self):
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                self.first,
                "-vf",
                "scale=80:60,setsar=1",
                "-frames:v",
                "1",
                self.root / "shot A-0102.png",
            ],
            check=True,
        )
        with self.assertRaisesRegex(ValueError, "format"):
            ingest(self.first, self.output, 8, 8)
        self.assertFalse(self.output.exists())

    def test_invalid_dimensions_fps_interval_and_ambiguous_jobs(self):
        ingest(self.first, self.output, 8, 8)
        for spec in (
            dict(self.spec, fps=12),
            dict(self.spec, width=128),
            dict(self.spec, shots=[dict(self.shot, out=9)]),
        ):
            with self.assertRaises(ValueError):
                finish(self.root, spec, self.root / "jobs", None, self.root / "wrong.mp4")
        for fields in (dict(inputs=["shot.blend"]), dict(render={"samples": 1}), dict(plate="")):
            self.manifest.write_text(json.dumps(dict(self.spec, shots=[dict(self.shot, **fields)])))
            with self.assertRaises(ValueError):
                read(self.root)

    def test_animatic_uses_actual_motion_and_invalidates_on_source_change(self):
        ingest(self.first, self.output, 8, 8)
        old = signatures(self.root, self.spec, snapshot(self.root, self.spec))["animatic"]
        preview(self.root, self.spec, self.root / "motion.mp4")

        def decode(index):
            return subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    self.root / "motion.mp4",
                    "-vf",
                    f"select=eq(n\\,{index}),crop=400:180:0:130",
                    "-frames:v",
                    "1",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )

        left, right = decode(0), decode(4)
        self.assertGreater(sum(abs(a - b) for a, b in zip(left, right)) / len(left), 2)
        self.shot["plate"] = "plates/revised"
        ingest(self.root / "shot A-0099.png", self.root / self.shot["plate"], 7, 8)
        updated = signatures(self.root, self.spec, snapshot(self.root, self.spec))["animatic"]
        self.assertNotEqual(old, updated)
        (self.root / self.shot["plate"] / "000003.png").unlink()
        self.assertEqual(missing(self.root, self.spec), ["plates/revised/000003.png"])
        with self.assertRaisesRegex(ValueError, "frame 3"):
            preview(self.root, self.spec, self.root / "corrupt.mp4")

    def test_mixed_project_only_schedules_real_3d(self):
        ingest(self.first, self.output, 8, 8)
        (self.root / "mesh.md").write_text("A")
        self.spec["shots"].append(dict(id="hero", beat="Pergi", inputs=["mesh.md"], **{"in": 0, "out": 5}))
        self.spec["render"] = {"samples": 8}
        old = snapshot(self.root, self.spec)
        self.assertEqual(changes(old, {})["frames"], 5)
        self.spec["render"]["samples"] = 16
        self.assertEqual(changes(snapshot(self.root, self.spec), old)["visual_ranges"], [("hero", 0, 5)])
        self.shot["in"] = 0
        delta = changes(snapshot(self.root, self.spec), old)
        self.assertEqual(delta["composite_shots"], ["take"])
        self.assertEqual(delta["frames"], 5)
