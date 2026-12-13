"""No network access or synthesis provider is needed to exercise billing safeguards."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.effects import generate as sound
from filmkit.plan import fingerprint
from filmkit.voices import generate as speech


class TakeTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("filmkit.takes.shutil.which", return_value="fixture"))
        self.run = self.enterContext(patch("filmkit.takes.subprocess.run"))
        self.probe = self.enterContext(
            patch("filmkit.takes.probe", return_value={"format": {"duration": "1.2"}, "streams": [{}]})
        )
        self.script = dict(model="eleven_v4", voice="exampleVoice000", text="Private words")

    def fixture(self, args, check):
        self.assertTrue(check)
        Path(args[-1]).write_bytes(b"fixture")

    def test_voice_receipt_hides_script(self):
        self.run.side_effect = self.fixture
        target = self.root / "take.mp3"
        self.assertAlmostEqual(speech(self.script, target), 1.2)
        self.assertIn("eleven_v4", self.run.call_args.args[0])
        receipt = (self.root / "take.mp3.local.json").read_text()
        self.assertNotIn(self.script["voice"], receipt)
        self.assertNotIn(self.script["text"], receipt)
        self.assertEqual(json.loads(receipt)["sha256"], fingerprint(target))
        self.assertFalse((self.root / "take.mp3.pending").exists())
        target.unlink()
        with self.assertRaisesRegex(ValueError, "history"):
            speech(self.script, target)
        self.assertEqual(self.run.call_count, 1)

    def test_incomplete_response_preserves_audio_and_blocks_repeat(self):
        target = self.root / "door.mp3"
        self.run.side_effect = self.fixture
        self.probe.return_value = {"format": {"duration": "nan"}, "streams": []}
        with self.assertRaisesRegex(RuntimeError, "unconfirmed"):
            sound("elevenlabs", "door close", target)
        self.assertFalse(target.exists())
        self.assertTrue((self.root / "door.mp3.pending/door.mp3").is_file())
        with self.assertRaisesRegex(ValueError, "history"):
            sound("elevenlabs", "door close", target)
        self.assertEqual(self.run.call_count, 1)

    def test_failure_and_existing_reservation(self):
        target = self.root / "output.mp3"
        self.run.side_effect = subprocess.CalledProcessError(1, ["private"])
        with self.assertRaisesRegex(RuntimeError, "history"):
            speech(self.script, target)
        with self.assertRaisesRegex(ValueError, "history"):
            speech(self.script, target)
        self.assertEqual(self.run.call_count, 1)

    def test_local_sfx_needs_no_paid_receipt(self):
        self.run.side_effect = self.fixture
        target = self.root / "click.wav"
        self.assertEqual(sound("earshot", "click", target), 1.2)
        self.assertEqual(list(self.root.iterdir()), [target])

    def test_placeholder_and_dangling_link_never_dispatch(self):
        target = self.root / "output.mp3"
        with self.assertRaisesRegex(ValueError, "voice ID"):
            speech(dict(self.script, voice="PLACEHOLDER01"), target)
        target.symlink_to(self.root / "missing")
        with self.assertRaises(ValueError):
            speech(self.script, target)
        self.run.assert_not_called()
