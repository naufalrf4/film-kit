"""Save only declared material, reopen independently and detect corruption offline."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.archive import create, inventory, verify
from filmkit.template import create as project

KIT = Path(__file__).resolve().parents[2]


class RecoveryCopy(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.home / "study"
        self.copy = self.home / "sealed"
        project(KIT, self.root, study=True)

    def test_archive_reopens_without_the_original_directory(self):
        for name in (".env", "scratch.py", "render.blend", "audio/take.local.json", ".cache/draft.txt"):
            (self.root / name).write_text("do not include")
        item = "reviews/decision.md"
        (self.root / item).write_text("keep me")
        result = create(self.root, self.copy, include=[item])
        self.root.rename(self.home / "hidden")
        self.assertEqual((self.copy / item).read_text(), "keep me")
        manifest = json.loads((self.copy / ".filmkit/archive.json").read_text())
        self.assertFalse(
            any(
                "scratch" in p or ".local." in p or p.startswith((".env", ".cache"))
                for p in manifest["files"]
            )
        )
        self.assertEqual(verify(self.copy, expected=result["seal"]), result)
        with self.assertRaisesRegex(ValueError, "identity"):
            verify(self.copy, expected="wrong")
        out = subprocess.check_output(
            [sys.executable, "-B", "-m", "filmkit", "plan"], cwd=self.copy, text=True
        )
        self.assertGreater(json.loads(out)["frames"], 0)
        (self.copy / "story/brief.md").write_text("changed")
        with self.assertRaisesRegex(ValueError, "checksum"):
            verify(self.copy)

    def test_named_edit_brings_its_own_config_to_a_clean_machine(self):
        from filmkit.plan import read

        raw = json.loads((self.root / "film.json").read_text())
        raw["shots"] = raw["shots"][:1]
        raw["config"]["visual"] = "config/small.json"
        raw.pop("direction")
        (self.root / "config/small.json").write_text('{"fps":24,"width":96,"height":72}')
        edit = self.root / "edits/mobile.json"
        edit.write_text(json.dumps(raw))
        original = read(self.root, "mobile")
        create(self.root, self.copy, cut="mobile")
        self.assertEqual(read(self.copy, "mobile"), original)
        self.assertEqual(json.loads((self.copy / ".filmkit/archive.json").read_text())["cut"], "mobile")
        created = self.home / "legacy"
        (self.root / "cuts").mkdir()
        edit.rename(self.root / "cuts/mobile.json")
        create(self.root, created, cut="mobile")
        self.assertEqual(read(created, "mobile"), original)
        edit.write_text(json.dumps(raw))
        with self.assertRaisesRegex(ValueError, "Duplicate edit"):
            inventory(self.root, cut="mobile")

    def test_no_new_destinations_or_credentials_by_accident(self):
        for name in (".env.production", "credentials.json", ".cache/receipt", "voice.local.json"):
            (self.root / name).write_text("fixture")
            with self.assertRaises(ValueError):
                inventory(self.root, include=[name])
        self.assertIn(
            "voice.local.json", inventory(self.root, include=["voice.local.json"], private=True)["files"]
        )
        for dest in (self.root / "nested", self.home):
            with self.assertRaises(ValueError):
                create(self.root, dest)
        (self.root / "ref.txt").symlink_to(self.root / "film.json")
        with self.assertRaises(ValueError):
            inventory(self.root, include=["ref.txt"])
        create(self.root, self.copy)
        (self.copy / "dependency").symlink_to(self.root)
        with self.assertRaises(ValueError):
            verify(self.copy)

    def test_production_requires_complete_delivery(self):
        project(KIT, self.home / "strict")
        with self.assertRaisesRegex(ValueError, "delivery"):
            create(self.home / "strict", self.copy)
        self.assertFalse(self.copy.exists())
