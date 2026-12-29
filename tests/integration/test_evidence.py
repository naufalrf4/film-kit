import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.compare import compare
from filmkit.crops import crops, windows
from filmkit.media import probe
from filmkit.production import cache
from filmkit.sheet import sheet


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=self.tmp))
        self.root = Path(self.tmp)
        self.a = self.root / "old.mp4"
        self.b = self.root / "new.mp4"
        self.still = self.root / "ref.png"
        for target, effect in ((self.a, "null"), (self.b, "hflip"), (self.still, "null")):
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=s=96x64:r=10:d=1",
                    "-vf",
                    effect,
                    "-frames:v",
                    "1" if target == self.still else "10",
                    target,
                ],
                check=True,
            )

    def test_detail_strip_preserves_range_crop_pixels_and_cache(self):
        from filmkit.sheet import sequence

        target = self.root / "eyes.png"
        args = (2, 8, [3, 5, 79, 31])
        first = sequence(self.a, target, *args)
        self.assertEqual(first["selected"], list(range(2, 8)))
        self.assertEqual(first["crop"], args[-1])
        self.assertFalse(first["cached"])
        self.assertTrue(sequence(self.a, self.root / "same.png", *args)["cached"])
        self.assertFalse(sequence(self.a, self.root / "moved.png", 2, 8, [4, 5, 79, 31])["cached"])
        self.assertFalse(sequence(self.a, self.root / "shifted.png", 3, 9, args[-1])["cached"])

        # Compare decoded pixels before the label, including an odd origin in 4:2:0.
        def pixels(source, selector):
            return subprocess.check_output(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    source,
                    "-vf",
                    selector,
                    "-frames:v",
                    "1",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )

        x, y, w, h = first["image_in_cell"]
        cw, ch = first["cell"]
        for i, frame in enumerate([2, 7]):
            col, row = (0, 0) if i == 0 else (2, 1)
            left = x + col * (cw + 2)
            top = y + row * (ch + 2)
            expected = pixels(self.a, f"select=eq(n\\,{frame}),format=rgb24,crop=79:31:3:5:exact=1")
            actual = pixels(target, f"crop={w}:{h}:{left}:{top}:exact=1")
            self.assertEqual(expected, actual)
        self.assertEqual(sequence(self.a, self.root / "last.png", 9, 10)["selected"], [9])
        for start, stop, box in [
            (-1, 1, None),
            (4, 4, None),
            (0, 11, None),
            (5, 3, None),
            (0, 37, None),
            (2, 4, [3, 0, 94, 10]),
            (True, 2, None),
        ]:
            out = self.root / "not-written.png"
            with self.subTest(start=start, stop=stop), self.assertRaises(ValueError):
                sequence(self.a, out, start, stop, box)
            self.assertFalse(out.exists())
        with self.assertRaises(ValueError):
            sequence(self.a, target, *args)

    def test_sheet_uses_the_same_stream_as_the_reference_crop(self):
        from filmkit.sheet import sequence

        multi = self.root / "two.mkv"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                self.a,
                "-f",
                "lavfi",
                "-i",
                "color=blue:s=192x128:r=10:d=0.5",
                "-map",
                "0:v:0",
                "-map",
                "1:v:0",
                "-c:v:0",
                "copy",
                "-c:v:1",
                "ffv1",
                "-disposition:v:0",
                "0",
                "-disposition:v:1",
                "default",
                multi,
            ],
            check=True,
        )
        data = sheet(multi, self.root / "sample.png")
        self.assertEqual(data["frames"], 10)
        for source in (self.a, multi):
            sequence(source, self.root / f"{source.stem}-tail.png", 7, 10, [5, 6, 45, 35])
        self.assertEqual((self.root / "old-tail.png").read_bytes(), (self.root / "two-tail.png").read_bytes())

    def test_final_crops(self):
        boxes = windows(1080, 1920, ["3:4", "1:1"])
        self.assertEqual(boxes["3:4"], [0, 240, 1080, 1440])
        self.assertEqual(boxes["1:1"], [0, 420, 1080, 1080])
        for invalid in ([], ["0:1"], ["-1:3"], ["1:1", "2:2"], ["9:16"], ["1:2,format=gbrp"]):
            with self.assertRaises(ValueError):
                windows(1080, 1920, invalid)
        out = self.root / "variants.png"
        data = crops(self.a, out, [9, 1, 1])
        self.assertEqual(data["selected"], [1, 9])
        self.assertEqual(data["rectangles"]["1:1"], [16, 0, 64, 64])
        stream = probe(out, "-show_streams")["streams"][0]
        self.assertEqual((stream["width"], stream["height"]), (864, 768))
        self.assertTrue(crops(self.a, self.root / "cached.png", [1, 9])["cached"])
        self.assertEqual(crops(self.still, self.root / "still.png")["selected"], [0])
        for invalid in ([-1], [10], [0, 2, 3, 5, 7]):
            with self.assertRaisesRegex(ValueError, "frames"):
                crops(self.a, self.root / "invalid.png", invalid)
        self.assertFalse((self.root / "invalid.png").exists())

    def test_crop_and_alignment(self):
        out = self.root / "diff.png"
        report = compare(self.a, self.b, out, rect=[10, 10, 50, 50], reference=self.still)
        self.assertEqual(report["selected"], [0, 4, 9])
        stream = probe(out, "-show_streams")["streams"][0]
        self.assertEqual((stream["width"], stream["height"]), (1152, 1152))
        with self.assertRaises(ValueError):
            compare(self.a, self.b, out)
        for opts in (dict(rect=[-1, 0, 5, 5]), dict(marks=[10]), dict(rect=[0, 0, 99, 9])):
            with self.assertRaises(ValueError):
                compare(self.a, self.b, self.root / "failed.png", **opts)
        with self.assertRaises(ValueError):
            compare(self.a, self.still, self.root / "failed.png")
        self.assertFalse((self.root / "failed.png").exists())

    def test_cache_guard(self):
        first = sheet(self.a, self.root / "a.png", [3])
        again = sheet(self.a, self.root / "b.png", [3])
        self.assertFalse(first["cached"])
        self.assertTrue(again["cached"])
        self.assertEqual(first["selected"], again["selected"])
        (self.root / "a.png").write_bytes(b"changed copy")
        folder = cache(Path.cwd()) / "evidence"
        image = next(folder.glob("*/preview.png"))
        self.assertNotEqual(image.read_bytes(), b"changed copy")
        image.write_bytes(b"bad")
        self.assertFalse(sheet(self.a, self.root / "c.png", [3])["cached"])
        self.assertFalse(sheet(self.a, self.root / "d.png", [2])["cached"])
        second = next(p for p in folder.glob("*/preview.png") if p != image)
        for name in ("preview.png", "receipt.json"):
            (image.parent / name).write_bytes((second.parent / name).read_bytes())
        fixed = sheet(self.a, self.root / "repaired.png", [3])
        self.assertFalse(fixed["cached"])
        self.assertEqual(fixed["selected"], first["selected"])
        self.a.write_bytes(self.b.read_bytes())
        self.assertFalse(sheet(self.a, self.root / "e.png", [3])["cached"])

    def test_still_identity(self):
        out = self.root / "same.png"
        self.assertEqual(compare(self.still, self.still, out)["selected"], [0])
        pixels = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                out,
                "-vf",
                "crop=280:320:580:20",
                "-pix_fmt",
                "gray",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        self.assertEqual(max(pixels), 0)
