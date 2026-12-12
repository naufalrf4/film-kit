"""Protect cached products from path redirection, interrupted writers and foreign receipts."""

import tempfile
import unittest
from pathlib import Path

from filmkit.artifacts import location, media


class CacheArtifactTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.args = self.root, "graphics", "video.mov", {"frame": 37}

    def test_links_and_unknown_children_do_not_redirect_writes(self):
        folder = location(self.root, "graphics", self.args[3])
        folder.mkdir(parents=True)
        other = self.root / "kept"
        other.write_bytes(b"previous")
        for file in ("video.mov", "sha256"):
            with self.subTest(file=file):
                link = folder / file
                link.symlink_to(other)
                with self.assertRaisesRegex(ValueError, "symlink"):
                    media(*self.args, lambda _: self.fail("write"))
                self.assertEqual(other.read_bytes(), b"previous")
                link.unlink()
        with self.assertRaises(ValueError):
            media(*self.args[:2], "../kept", {}, lambda _: self.fail("write"))
        with self.assertRaises(ValueError):
            location(self.root, "..", {})

    def test_failed_rebuild_keeps_previous_file_and_never_reuses_damaged_entry(self):
        expected = media(*self.args, lambda p: p.write_bytes(b"valid"))
        self.assertEqual(media(*self.args, lambda _: self.fail("miss")), expected)
        expected.with_name("sha256").write_bytes(b"wrong")

        def interrupted(path):
            path.write_bytes(b"partial")
            raise OSError("decoder interrupted")

        with self.assertRaisesRegex(OSError, "interrupted"):
            media(*self.args, interrupted)
        self.assertEqual(expected.read_bytes(), b"valid")
        with self.assertRaises(ValueError):
            media(*self.args, lambda p: p.touch())
        self.assertEqual(expected.read_bytes(), b"valid")
