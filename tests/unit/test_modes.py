"""Production choices are project-wide, independent of image quality and the worker."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.farm.bundle import recipe
from filmkit.plan import read
from filmkit.template import create

from filmkit.pipeline.policy import MODES, choose_mode, resolve_mode

KIT = Path(__file__).resolve().parents[2]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ProjectModes(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.home / "film"
        self.main = self.root / "film.json"
        self.marker = self.root / ".filmkit/project.json"
        self.cut = self.root / "edits/short.json"
        self.legacy = load(KIT / "starter/film.json")

    def test_selection_and_study_alias(self):
        self.assertEqual(MODES, ("quick", "creator", "studio"))
        self.assertEqual(choose_mode(), "creator")
        self.assertEqual(choose_mode(study=True), "quick")
        self.assertEqual(choose_mode(study=True, mode="quick"), "quick")
        for mode in MODES:
            self.assertEqual(choose_mode(mode=mode), mode)
        for mode in ("creator", "studio"):
            with self.assertRaisesRegex(ValueError, "study"):
                create(KIT, self.root, study=True, mode=mode)
            self.assertFalse(self.root.exists())
        for invalid in ("", "study", "Creator", True, []):
            with self.assertRaisesRegex(ValueError, "mode"):
                choose_mode(mode=invalid)

    def test_both_starters_keep_their_image_settings(self):
        for motion in (False, True):
            original = load(KIT / "examples/motion/film.json") if motion else self.legacy
            for options, mode in (
                ({}, "creator"),
                ({"study": True}, "quick"),
                ({"mode": "studio"}, "studio"),
            ):
                with self.subTest(motion=motion, mode=mode):
                    root = self.home / f"{mode}-{'motion' if motion else 'film'}"
                    create(KIT, root, motion=motion, **options)
                    spec = read(root)
                    marker = load(root / ".filmkit/project.json")
                    for document in (spec, load(root / "film.json"), marker):
                        self.assertEqual(document["mode"], mode)
                        self.assertEqual(document["purpose"], "study" if mode == "quick" else "production")
                    self.assertNotIn("silent", spec)
                    self.assertEqual(resolve_mode(root, spec), mode)
                    self.assertEqual(marker["template"], "motion" if motion else "3d")
                    self.assertIn(".filmkit/engine/pipeline/policy.py", marker["kit"])
                    for setting in ("render", "fps", "width", "height"):
                        self.assertEqual(spec.get(setting), original.get(setting))

    def test_legacy_production_evidence_cannot_be_downgraded(self):
        study = dict(self.legacy, purpose="study")
        write(self.main, self.legacy)
        self.assertEqual(resolve_mode(self.root, read(self.root)), "quick")
        self.assertEqual(read(self.root), self.legacy)
        write(self.main, dict(self.legacy, purpose="production"))
        write(self.cut, study)
        self.assertEqual(resolve_mode(self.root, read(self.root, "short")), "studio")
        write(self.main, study)
        for path, content in (
            (self.marker, {"version": 1, "purpose": "production"}),
            (self.root / "reviews/authority.json", {"version": 1, "team": {}}),
            (self.root / "reviews/decisions/00000001.json", {}),
        ):
            with self.subTest(path=path):
                write(path, content)
                self.assertEqual(resolve_mode(self.root, read(self.root)), "studio")
                self.assertEqual(read(self.root, "short"), study)
                self.assertEqual(load(self.main), study)
                path.unlink()
        self.assertEqual(resolve_mode(self.root, study), "studio")  # Empty history folder also counts.

    def test_mode_is_locked_in_both_directions(self):
        for mode in MODES:
            purpose = "study" if mode == "quick" else "production"
            base = dict(self.legacy, mode=mode, purpose=purpose)
            marker = dict(version=1, mode=mode, purpose=purpose)
            write(self.main, base)
            write(self.marker, marker)
            for path, original in ((self.main, base), (self.marker, marker)):
                for other in MODES:
                    if other != mode:
                        with self.subTest(mode=mode, path=path, other=other):
                            write(
                                path,
                                dict(
                                    original,
                                    mode=other,
                                    purpose="study" if other == "quick" else "production",
                                ),
                            )
                            with self.assertRaisesRegex(ValueError, "mode"):
                                read(self.root)
                for field in ("mode", "purpose"):
                    write(path, {k: v for k, v in original.items() if k != field})
                    with self.assertRaises(ValueError):
                        read(self.root)
                write(path, original)
            self.marker.unlink()
            with self.assertRaisesRegex(ValueError, "mode"):
                read(self.root)

    def test_edits_inherit_without_rewriting_or_switching_mode(self):
        for mode in MODES:
            purpose = "study" if mode == "quick" else "production"
            write(self.main, dict(self.legacy, mode=mode, purpose=purpose))
            write(self.marker, dict(version=1, mode=mode, purpose=purpose))
            write(self.cut, self.legacy)
            inherited = read(self.root, "short")
            self.assertEqual((inherited["mode"], inherited["purpose"]), (mode, purpose))
            self.assertEqual(load(self.cut), self.legacy)
            for other in MODES:
                if other != mode:
                    write(self.cut, dict(self.legacy, mode=other))
                    with self.assertRaisesRegex(ValueError, "mode"):
                        read(self.root, "short")
            write(self.cut, dict(self.legacy, purpose="production" if mode == "quick" else "study"))
            with self.assertRaises(ValueError):
                read(self.root, "short")

    def test_quick_accepts_old_cache_but_never_reuses_production_reviews(self):
        create(KIT, self.root, mode="quick")
        write(self.root / ".cache/previous.json", {})
        self.assertEqual(resolve_mode(self.root, read(self.root)), "quick")
        for path in ("reviews/authority.json", "reviews/decisions/00000001.json"):
            write(self.root / path, {})
            with self.assertRaisesRegex(ValueError, "mode"):
                read(self.root)
            (self.root / path).unlink()

    def test_malformed_or_injected_modes_are_rejected(self):
        write(self.main, dict(self.legacy, purpose="production"))
        write(self.cut, dict(self.legacy, mode="quick", purpose="study"))
        with self.assertRaisesRegex(ValueError, "mode"):
            read(self.root, "short")
        for invalid in ("fast", "Creator", None, False, {}):
            write(self.main, dict(self.legacy, mode=invalid, purpose="production"))
            write(self.marker, dict(mode=invalid, purpose="production"))
            with self.assertRaisesRegex(ValueError, "mode"):
                read(self.root)
        write(self.main, self.legacy)
        write(self.marker, {"version": 1})
        with self.assertRaisesRegex(ValueError, "purpose"):
            read(self.root)

    def test_silence_is_explicit_and_excludes_sound_and_speech(self):
        for invalid in (None, 0, 1, "false"):
            write(self.main, dict(self.legacy, silent=invalid))
            with self.assertRaisesRegex(ValueError, "silent"):
                read(self.root)
        speaking = dict(self.legacy["shots"][0], speech=[{"role": "A"}])
        for patch in ({"audio": "track.wav"}, {"mix": "mix.json"}, {"shots": [speaking]}):
            write(self.main, dict(self.legacy, silent=True, **patch))
            with self.assertRaisesRegex(ValueError, "silent"):
                read(self.root)
        write(self.main, dict(self.legacy, silent=False, audio="track.wav"))
        self.assertFalse(read(self.root)["silent"])

    def test_edits_can_add_sound_to_a_silent_film(self):
        write(self.main, dict(self.legacy, silent=True))
        write(self.cut, self.legacy)
        self.assertTrue(read(self.root, "short")["silent"])
        write(self.cut, dict(self.legacy, silent=False))
        self.assertFalse(read(self.root, "short")["silent"])
        for patch in ({"audio": "master.wav"}, {"mix": "mix.json"}):
            write(self.cut, dict(self.legacy, **patch))
            self.assertNotIn("silent", read(self.root, "short"))
            write(self.cut, dict(self.legacy, silent=True, **patch))
            with self.assertRaisesRegex(ValueError, "silent"):
                read(self.root, "short")

    def test_worker_reads_the_actual_recipe_without_pipeline(self):
        create(KIT, self.root)
        spec = read(self.root)
        package = self.home / "job"
        public = recipe(self.root, spec, spec["shots"][0], None)
        write(package / "film.json", public)
        (package / "filmkit").mkdir()
        shutil.copyfile(self.root / "filmkit/__init__.py", package / "filmkit/__init__.py")
        shutil.copyfile(self.root / ".filmkit/engine/project/plan.py", package / "filmkit/plan.py")
        code = (
            "import json, pathlib, sys\n"
            "sys.path.insert(0, '.')\n"
            "from filmkit.plan import read\n"
            "print(json.dumps(read(pathlib.Path('.'))))"
        )
        output = subprocess.check_output([sys.executable, "-I", "-B", "-S", "-c", code], cwd=package)
        self.assertEqual(json.loads(output), public)
