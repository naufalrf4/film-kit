import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from filmkit.media import probe
from filmkit.plan import changes, read, snapshot
from filmkit.preview import preview


class FilmTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "short"
        shutil.copytree("starter", self.root)
        self.spec = read(self.root)
        self.base = snapshot(self.root, self.spec)

    def diff(self):
        return changes(snapshot(self.root, self.spec), self.base)

    def test_audio_and_reorder(self):
        self.spec["shots"].reverse()
        self.spec["audio"] = "README.md"
        self.spec["graphics"] = ["assets/SOURCES.md"]
        result = self.diff()
        self.assertEqual(result["frames"], 0)
        for flag in ("audio_changed", "graphics_changed", "edit_changed"):
            self.assertTrue(result[flag])

    def test_edit(self):
        self.spec["shots"][0].update({"in": 12, "out": 83})
        self.assertEqual(self.diff()["visual_ranges"], [("platform", 75, 83)])
        self.spec["shots"][0].update({"in": 94, "out": 100})
        self.assertEqual(self.diff()["visual_ranges"], [("platform", 94, 100)])

    def test_content(self):
        (self.root / "shots/ticket/brief.md").write_text("Lens 50mm")
        self.assertEqual(self.diff()["frames"], 45)
        self.spec["render"]["samples"] = 48
        self.assertEqual(self.diff()["frames"], 120)

    def test_sampling_budget_only_invalidates_effective_changes(self):
        first = self.spec["shots"][0]
        first["render"] = {"samples": self.spec["render"]["samples"]}
        self.assertEqual(self.diff()["frames"], 0)
        self.spec["render"]["samples"] = 48
        self.assertEqual(self.diff()["visual_ranges"], [("ticket", 0, 45)])
        self.spec["render"]["samples"] = first["render"]["samples"]
        first["render"]["threshold"] = 0.008
        self.assertEqual(self.diff()["visual_ranges"], [("platform", 0, 75)])
        for bad in (
            {"samples": 0},
            {"samples": True},
            {"threshold": -1},
            {"threshold": float("nan")},
            {"device": "CPU"},
            "fast",
        ):
            first["render"] = bad
            with self.assertRaises(ValueError):
                self.diff()

    def test_reject_inconsistent_or_out_of_bounds_windows(self):
        path = self.root / "film.json"
        for crop in (
            [0, 0, 100, 100],
            [-1, 0, 10, 10],
            [0, 0, 15, 16],
            [0, 0, 16, 0],
            [5000, 0, 10, 10],
            [0, 0, True, 6],
            None,
            "100:100",
            [0, 0],
        ):
            self.spec["shots"][0]["crop"] = crop
            path.write_text(json.dumps(self.spec))
            with self.assertRaisesRegex(ValueError, "crop"):
                read(self.root)
        for i, shot in enumerate(self.spec["shots"]):
            shot["crop"] = [0, i * 4, 100, 100]
        path.write_text(json.dumps(self.spec))
        self.assertEqual(read(self.root), self.spec)

    def test_invalid(self):
        for patch in ({"id": "ticket"}, {"out": 0}, {"in": -1}, {"id": "../bad"}):
            raw = read(self.root)
            raw["shots"][0].update(patch)
            bad = self.root / "bad"
            bad.mkdir(exist_ok=True)
            (bad / "film.json").write_text(json.dumps(raw))
            with self.assertRaises(ValueError):
                read(bad)

    def test_standalone(self):
        folder = self.root / "example"
        cmd = [sys.executable, "-m", "filmkit"]
        subprocess.run(cmd + ["new", folder], check=True)
        self.assertNotEqual(subprocess.run(cmd + ["new", folder], capture_output=True).returncode, 0)
        subprocess.run(cmd + ["snapshot", "v1.json"], cwd=folder, check=True)
        data = subprocess.check_output(cmd + ["plan", "--since", "v1.json"], cwd=folder)
        self.assertEqual(json.loads(data)["frames"], 0)

    def test_named_cut_shares_plates_without_overwriting_the_main_edit(self):
        folder = self.root / "episode"
        cmd = [sys.executable, "-m", "filmkit"]
        subprocess.run(cmd + ["new", folder], check=True)
        original = (folder / "film.json").read_bytes()
        (folder / "cuts").mkdir()
        edit = read(folder)
        edit["shots"].reverse()
        (folder / "cuts/alt-4s.json").write_text(json.dumps(edit))
        subprocess.run(cmd + ["snapshot", "v1.json"], cwd=folder, check=True)
        delta = json.loads(
            subprocess.check_output(cmd + ["plan", "--since", "v1.json", "--cut", "alt-4s"], cwd=folder)
        )
        self.assertTrue(delta["edit_changed"])
        self.assertEqual(delta["frames"], 0)
        self.assertEqual((folder / "film.json").read_bytes(), original)
        for name in ("../film", "", "a:b", "/tmp/test", "alt.json"):
            with self.assertRaisesRegex(ValueError, "kebab-case"):
                read(folder, name)
        with self.assertRaises(FileNotFoundError):
            read(folder, "missing")

    def test_animatic(self):
        path = self.root / "test.mp4"
        self.spec["audio"] = "mix.wav"
        with wave.open(str(self.root / "mix.wav"), "wb") as f:
            f.setparams((1, 2, 48000, 0, "NONE", ""))
            f.writeframes(bytes(48000 * 2 * 4))
        preview(self.root, self.spec, path)
        streams = probe(path, "-show_streams")["streams"]
        self.assertEqual([s["codec_type"] for s in streams], ["video", "audio"])
        self.assertEqual(int(streams[0]["nb_frames"]), 120)
        with self.assertRaises(ValueError):
            preview(self.root, self.spec, path)
        self.spec["shots"][0]["proxy"] = "test.mp4"
        self.spec["shots"][0].update({"in": 110, "out": 185})
        with self.assertRaises(ValueError):
            preview(self.root, self.spec, self.root / "short.mp4")
