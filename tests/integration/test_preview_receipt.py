"""Exercise the Creator preview evidence contract with disposable, local media."""

import json
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from filmkit.media import probe
from filmkit.plan import fingerprint
from filmkit.plates import ingest
from filmkit.preview import preview, validate_preview


def encode(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", *args], check=True)


class PreviewReceiptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        encode(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=96x64:r=8:d=1",
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=seed=23:r=48000:d=1:a=0.1",
            "-map",
            "0:v",
            "-c:v",
            "libx264",
            "-threads",
            "1",
            cls.inputs / "p.mp4",
            "-map",
            "1:a",
            "-c:a",
            "pcm_s16le",
            cls.inputs / "s.wav",
        )

    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = folder / "film"
        shutil.copytree(self.inputs, self.root)
        self.shot = {"id": "train", "in": 0, "out": 8, "beat": "Kereta lewat.", "proxy": "p.mp4"}
        self.spec = dict(width=96, height=64, fps=8, shots=[self.shot])
        self.movie = self.root / "renders/previews/view.mp4"
        self.receipt = self.movie.with_suffix(".preview.json")
        self.sound = self.root / "s.wav"

    def make(self, spec=None):
        preview(self.root, spec or self.spec, self.movie, review_key="edit-a")
        return json.loads(self.receipt.read_text())

    def check(self, audio=None, spec=None):
        return validate_preview(self.root, spec or self.spec, self.movie, self.receipt, "edit-a", audio)

    def test_resolved_audio_and_original_edit_are_bound_to_the_picture(self):
        sha = fingerprint(self.sound)
        data = self.make(dict(self.spec, audio=str(self.sound)))
        self.assertEqual(data["audio_sha256"], sha)
        self.assertEqual(data["sha256"], fingerprint(self.movie))
        self.assertEqual(data["shots"], [{"id": "train", "in": 0, "out": 8, "source": "proxy"}])
        self.assertEqual([data[k] for k in ("fps", "frames", "width", "height")], [8, 8, 540, 360])
        report = self.check(sha)
        self.assertTrue(report["technical_ok"])
        self.assertEqual(report["artistic"], "HUMAN_REVIEW_REQUIRED")
        for audio in (None, "0" * 64):
            with self.assertRaises(ValueError):
                self.check(audio)
        with self.assertRaises(ValueError):
            validate_preview(self.root, self.spec, self.movie, self.receipt, "edit-b", sha)
        shifted = dict(self.spec, shots=[dict(self.shot, **{"in": 1, "out": 9})])
        with self.assertRaises(ValueError):
            self.check(sha, shifted)
        for change in (dict(version=True), dict(extra=True), dict(sha256="0" * 64)):
            self.receipt.write_text(json.dumps(dict(data, **change)))
            with self.assertRaises(ValueError):
                self.check(sha)

    def test_plate_and_design_use_real_pictures(self):
        encode("-i", self.root / "p.mp4", "-frames:v", "4", "-threads", "1", self.root / "image-%02d.png")
        ingest(self.root / "image-01.png", self.root / "plate", 4, 8)
        shots = [
            dict(id="plate", beat="Plate", plate="plate", **{"in": 1, "out": 4}),
            dict(
                id="title", beat="Title", design=dict(mode="base", file="title.json"), **{"in": 0, "out": 5}
            ),
        ]
        self.spec["shots"] = shots
        # Substitute an already encoded clip to keep this integration test independent of SVG tools.
        with patch("filmkit.graphics.render", return_value=self.root / "p.mp4"):
            data = self.make()
        self.assertEqual([s["source"] for s in data["shots"]], ["plate", "design"])
        self.assertTrue(self.check()["technical_ok"])

    def test_text_cards_still_work_for_drafts_but_block_even_one_missing_proxy(self):
        card = {"id": "stop", "in": 0, "out": 4, "beat": "Kartu sementara."}
        draft = self.root / "draft.mp4"
        preview(self.root, dict(self.spec, shots=[card]), draft)
        self.assertTrue(draft.is_file())
        self.assertFalse(draft.with_suffix(".preview.json").exists())
        self.spec["shots"].append(card)
        data = self.make()
        self.assertEqual(data["shots"][-1]["source"], "card")
        with self.assertRaisesRegex(ValueError, "card"):
            self.check()
        with self.assertRaisesRegex(ValueError, "card"):
            self.check(spec=dict(self.spec, shots=[card]))
        card["proxy"] = "p.mp4"
        data["shots"][-1]["source"] = "proxy"
        self.receipt.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "labelled"):
            self.check()

    def test_replaced_picture_cannot_reuse_copied_tags_and_updated_file_hash(self):
        data = self.make()
        wrong = self.movie.with_name("wrong.mp4")
        encode(
            "-i", self.movie, "-map_metadata", "0", "-vf", "hflip", "-c:v", "libx264", "-threads", "1", wrong
        )
        for clip in (self.movie, wrong):
            tags = probe(clip, "-show_format")["format"]["tags"]
            self.assertEqual(tags["comment"], "filmkit-animatic")
            self.assertIn("description", tags)
        forged = wrong.with_suffix(".preview.json")
        forged.write_text(json.dumps(dict(data, sha256=fingerprint(wrong))))
        with self.assertRaisesRegex(ValueError, "labelled"):
            validate_preview(self.root, self.spec, wrong, forged, "edit-a", None)

    def test_unexpected_track_and_silent_audio_fail_technical_review(self):
        with wave.open(str(self.root / "silence.wav"), "wb") as wav:
            wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(96000))
        data = self.make(dict(self.spec, audio="silence.wav"))
        with self.assertRaisesRegex(ValueError, "technical"):
            self.check(fingerprint(self.root / "silence.wav"), dict(self.spec, mix="mix.json"))
        data["audio_sha256"] = None
        self.receipt.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "technical"):
            self.check()

    def test_refuses_outside_paths_and_previous_receipts(self):
        with self.assertRaises(ValueError):
            preview(self.root, self.spec, self.root.parent / "outside.mp4", review_key="a")
        self.receipt.parent.mkdir(parents=True)
        self.receipt.write_text("earlier work")
        with self.assertRaises(ValueError):
            self.make()
        self.assertEqual(self.receipt.read_text(), "earlier work")
        self.assertFalse(self.movie.exists())

    def test_publication_race_preserves_other_writers_receipt(self):
        def competing_writer(root, name, data):
            (root / name).write_text("other")
            raise FileExistsError(name)

        with patch("filmkit.preview.put", side_effect=competing_writer), self.assertRaises(FileExistsError):
            self.make()
        self.assertFalse(self.movie.exists())
        self.assertEqual(self.receipt.read_text(), "other")

    def test_rejects_audio_changed_while_muxing(self):
        with patch("filmkit.preview.fingerprint", side_effect=["a" * 64, "b" * 64]):
            with self.assertRaisesRegex(ValueError, "Audio changed"):
                self.make(dict(self.spec, audio=self.sound.name))
        self.assertFalse(self.movie.exists())
        self.assertFalse(self.receipt.exists())
