"""Offline project creation, installed capability checks and safe cleanup."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.cleanup import prune
from filmkit.doctor import check_listener

from filmkit.__main__ import template_ignore


class PortabilityTest(unittest.TestCase):
    def test_never_copy_local_voice_data_or_files_through_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ignored = {"private.json", "voices.local.json", ".env", "log.wav", "copy.md", "__pycache__"}
            for name in {"film.json", "voices.example.json", "notes.md", *ignored} - {"copy.md"}:
                (root / name).touch()
            (root / "copy.md").symlink_to(root / "private.json")
            self.assertEqual(set(template_ignore(tmp, os.listdir(tmp))), ignored)

    def test_author_notes_stale_builders_and_legacy_folders_are_not_published(self):
        from filmkit.template import create

        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        base = tmp / "source"
        kit = Path(__file__).resolve().parents[2]
        for group in ("filmkit", "starter"):
            shutil.copytree(kit / group, base / group)
        for name in (".gitignore", ".python-version", "pyproject.toml"):
            shutil.copyfile(kit / name, base / name)
        extra = (
            "scene/old.py",
            "notes.md",
            "assets/unused.md",
            "story/take.md",
            "shots/platform/build.py",
            "shots/shelved/brief.md",
        )
        for name in extra:
            path = base / "starter" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("not intended for a new film")
        dest = tmp / "new-film"
        create(base, dest, study=True)
        self.assertFalse((dest / "scene").exists())
        self.assertFalse((dest / "shots/shelved").exists())
        self.assertFalse(any((dest / name).exists() for name in extra))
        self.assertTrue((dest / "shots/platform/brief.md").is_file())
        self.assertTrue((dest / "config/voices.example.json").is_file())
        # The import entry point travels with full projects and minimal render workers.
        notice = "\n".join(("# " + line).rstrip() for line in (kit / "LICENSE").read_text().splitlines())
        self.assertTrue((dest / "filmkit/__init__.py").read_text().startswith(notice))
        brief = base / "starter/shots/platform/brief.md"
        brief.rename(base / "unsent.md")
        brief.symlink_to(base / "unsent.md")
        with self.assertRaisesRegex(ValueError, "linked"):
            create(base, tmp / "unsafe")
        self.assertFalse((tmp / "unsafe").exists())

    def test_listener_checks_both_cached_models_offline(self):
        data = {
            "clap_model": "clap",
            "ast_model": "ast",
            "extras": {"listen": True},
            "models_cached": {"clap": True, "ast": False},
        }
        with patch("filmkit.doctor.subprocess.run") as run:
            run.return_value.stdout = json.dumps(data)
            self.assertIn("unavailable", check_listener())
            self.assertEqual(run.call_args.kwargs["env"]["HF_HUB_OFFLINE"], "1")
            data["models_cached"]["ast"] = True
            run.return_value.stdout = json.dumps(data)
            self.assertIn("ready offline", check_listener())
            run.side_effect = FileNotFoundError()
            self.assertIn("unavailable", check_listener())

    def test_pruning_preserves_retained_unknown_and_linked_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for branch, names in [
                ("composite", ["video.mp4", "sha256"]),
                ("evidence", ["preview.png", "receipt.json"]),
            ]:
                for i in range(4):
                    item = root / branch / (str(i) * 64)
                    item.mkdir(parents=True)
                    for name in names:
                        path = item / name
                        path.write_text("media")
                        if i != 1:
                            os.utime(path, (0, 0))
                    if i == 2:
                        (item / "unknown").touch()
                    if i == 3:
                        path.unlink()
                        path.symlink_to(item / names[0])
            forecast = prune(root, 1)
            self.assertEqual(forecast["artifacts"], 2)
            self.assertEqual(forecast["video_bytes"], 5)
            self.assertEqual(forecast["review_bytes"], 5)
            self.assertEqual(prune(root, 1, True)["artifacts"], 2)
            self.assertEqual(prune(root, 1)["artifacts"], 0)
            self.assertEqual(len(list(root.rglob("video.mp4"))), 3)
            self.assertEqual(len(list(root.rglob("preview.png"))), 3)
