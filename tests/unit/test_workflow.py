import json
import os
import tempfile
import unittest
from pathlib import Path

from filmkit.cleanup import prune
from filmkit.voices import plan


class WorkflowTest(unittest.TestCase):
    def test_voice_rules(self):
        script = json.loads(Path("starter/config/voices.example.json").read_text())
        self.assertEqual(len(plan(script)), 3)
        script["cast"]["narrator"] = script["cast"]["attendant"]
        with self.assertRaises(ValueError):
            plan(script)
        script["cast"]["narrator"] = "other"
        script["lines"][0]["text"] = '<break time="1s"/>'
        with self.assertRaises(ValueError):
            plan(script)

    def test_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for group in ("render", "vo", "reviews", "other"):
                entry = root / group / ("a" * 64)
                entry.mkdir(parents=True)
                for filename in ("audio.wav", "sha256"):
                    (entry / filename).write_bytes(b"test")
                    os.utime(entry / filename, (0, 0))
            self.assertEqual(prune(root, 30)["artifacts"], 1)
            self.assertEqual(prune(root, 30, True)["artifacts"], 1)
            self.assertEqual(len(list(root.rglob("audio.wav"))), 3)
            self.assertEqual(prune(root, 30, True)["artifacts"], 0)
