import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class RehearsalTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_offline_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project with spaces" / "demo"
            command = [sys.executable, "benchmarks/rehearse.py", root]
            result = json.loads(subprocess.check_output(command))
            self.assertEqual(result["sample"]["frames"], 12)
            self.assertIn(6, result["sample"]["selected"])
            self.assertEqual(result["review"], "story")
            self.assertEqual(result["reused"], 12)
            self.assertEqual(result["regrade_frames"], 0)
            self.assertNotEqual((root / "clean.mp4").read_bytes(), (root / "final.mp4").read_bytes())
            for name in ("sample.png", "difference.png", "animatic.mp4"):
                self.assertGreater((root / name).stat().st_size, 100)
