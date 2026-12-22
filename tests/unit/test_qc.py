"""Decoded image checks answer technical questions while preserving human judgement."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.qc import analyze, picture, timebase


class DeliveryReview(unittest.TestCase):
    def setUp(self):
        self.spec = dict(
            fps=24,
            width=16,
            height=16,
            shots=[{"id": "look", "in": 33, "out": 36}, {"id": "reply", "in": 0, "out": 3}],
        )
        self.data = [bytes([v, v, v]) * 20 for v in (3, 3, 3, 195, 231, 195)]
        self.hashes = ["a", "a", "a", "b", "c", "b"]

    def test_shot_boundaries_and_flicker_use_edit_frames(self):
        hold, reaction = picture(self.spec, self.data, self.hashes)
        self.assertEqual(hold["still"], [(1, 2)])
        self.assertEqual(reaction["exposure"], [(4, 5)])
        self.assertEqual(reaction["flicker"], [(4, 4)])
        self.assertFalse(reaction["still"])
        before = timebase(self.spec)
        self.spec["shots"].reverse()
        self.assertNotEqual(before, timebase(self.spec))

    def test_small_one_frame_flash_has_a_location_and_respects_cuts(self):
        neutral = bytes([64, 64, 64]) * (96 * 54)

        def highlight(col, row, value):
            image = bytearray(neutral)
            for y in range(row * 6, row * 6 + 6):
                start = (y * 96 + col * 8) * 3
                image[start : start + 24] = bytes([value] * 24)
            return bytes(image)

        glint = highlight(2, 5, 164)
        # At the cut, even a large difference must not refer to the preceding shot.
        sample = [neutral, glint, neutral, glint, neutral, neutral]
        a, b = picture(self.spec, sample, list("ababaa"))
        self.assertFalse(a["exposure"] or a["flicker"])
        self.assertEqual(a["local_flash"], [dict(frame=1, cell=[2, 5], delta=100.0)])
        self.assertEqual(b["local_flash"], [])
        # A progressive change and a slow transition are not one-frame flashes.
        a, b = picture(
            self.spec,
            [neutral, highlight(2, 5, 107), glint, glint, neutral, highlight(2, 5, 94)],
            list("abcabd"),
        )
        self.assertFalse(a["local_flash"] or b["local_flash"])

    def test_equal_patch_average_with_different_shapes_is_not_a_flash(self):
        blank = bytes([20] * 96 * 54 * 3)

        def digit(x):
            frame = bytearray(blank)
            for y in range(6):
                offset = (y * 96 + x) * 3
                frame[offset : offset + 12] = bytes([225] * 12)
            return bytes(frame)

        shot, _ = picture(self.spec, [digit(0), blank, digit(4), blank, blank, blank], list("abcbdd"))
        self.assertFalse(shot["local_flash"])
        # A block can retain its mean as two moderately lit surfaces trade places.
        changed = bytes([27, 27, 27, 13, 13, 13]) * (96 * 54 // 2)
        shot, _ = picture(self.spec, [changed, digit(0), blank, blank, blank, blank], list("abcddd"))
        self.assertFalse(shot["local_flash"])

    def test_cannot_treat_thumbnail_as_exact_hold(self):
        frames = self.data[:]
        frames[1] = bytes([72, 0, 0]) * 20
        look, reply = picture(self.spec, frames, list("abcdef"))
        self.assertFalse(look["still"])
        self.assertEqual(look["color_shift"], [(1, 2)])
        self.assertFalse(reply["color_shift"])

    def test_incomplete_and_extra_frames_or_digests(self):
        for delta in (-1, 1):
            for images in (False, True):
                frames, hashes = list(self.data), self.hashes[:]
                extra = frames if images else hashes
                if delta < 0:
                    extra.pop()
                else:
                    extra.append(extra[-1])
                with self.assertRaises(ValueError):
                    picture(self.spec, frames, hashes)

    def test_qc_never_approves_the_film(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = root / "trial.mp4"
        path.write_bytes(b"sample")
        with patch("filmkit.qc.verify_video", side_effect=ValueError("off rate")):
            failed = analyze(path, self.spec)
        self.assertFalse(failed["technical_ok"])
        self.assertEqual(failed["findings"][0]["severity"], "CRITICAL")
        with (
            patch("filmkit.qc.verify_video"),
            patch("filmkit.qc.probe", return_value={"streams": [{"codec_type": "video"}]}),
            patch("filmkit.qc._frames", return_value=self.data),
            patch("filmkit.qc._hashes", return_value=self.hashes),
        ):
            result = analyze(path, self.spec)
        self.assertTrue(result["technical_ok"])
        self.assertEqual(result["artistic"], "HUMAN_REVIEW_REQUIRED")
        self.assertTrue(result["findings"])
        for issue in result["findings"]:
            self.assertLessEqual(
                {"evidence", "frame", "severity", "cause", "impact", "recommendation"}, issue.keys()
            )
