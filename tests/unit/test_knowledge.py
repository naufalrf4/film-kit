"""Knowledge routing must remain independent of private production data."""

import tempfile
import unittest
from pathlib import Path

from filmkit.knowledge import library, select


class Retrieval(unittest.TestCase):
    def test_decision_language_bounded_context(self):
        for query, topic in [
            ("facial expression lips", "facial-performance"),
            ("lens focus angle", "camera-editing"),
            ("eye trace", "staging"),
            ("motion typography", "motion-design"),
            ("profile coffee", "acting"),
            ("ekspresi bibir Sunda", "facial-performance"),
            ("kamera lensa sudut", "camera-editing"),
            ("waktu suara foley", "sound"),
            ("judul overlay font", "motion-design"),
            ("peta lokasi kota", "environment-gis"),
            ("rig tangan bahu", "rig-animation"),
            ("hubungan produser wewenang", "operating-model"),
            ("profil kedai", "acting"),
        ]:
            found = select(library(), query, limit=1, budget=512, read=True)
            self.assertTrue(found.startswith("knowledge/"), found)
            self.assertIn(topic + ".md", found)
            self.assertLessEqual(len(found), 512)
        self.assertIn("No match", select(library(), "../../secret-sequence"))

    def test_only_targeted_documents_are_loaded(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        base = root / "knowledge"
        base.mkdir()
        (base / "README.md").write_text(
            "| [Shot](a.md) | lens | Choose? |\n| [Location](b.md) | map | Test? |\n"
        )
        (base / "a.md").write_text("# Intro\n\n## Lens\nSubject distance")
        self.assertIn("Subject distance", select(root, "lens", read=True))
        with self.assertRaises(ValueError):
            select(root, "map")
        (root / "other").write_text("keep out")
        (base / "b.md").symlink_to(root / "other")
        with self.assertRaises(ValueError):
            select(root, "map", read=True)
        with self.assertRaises(ValueError):
            select(root, "lens", budget=-3)
