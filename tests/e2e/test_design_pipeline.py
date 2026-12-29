"""Motion only, hybrid and ordinary Blender shots share one edit clock."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.brief import missing
from filmkit.media import verify_video
from filmkit.plan import changes, read, snapshot
from filmkit.preview import preview

from filmkit.delivery import finish
from filmkit.pipeline.stages import graph


class DesignPipeline(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict("os.environ", XDG_CACHE_HOME=str(self.root / "cache")))
        self.file = self.root / "film.json"
        self.shot = {
            "id": "010-opening",
            "in": 3,
            "out": 8,
            "beat": "Kilatan",
            "design": {"file": "title.json", "mode": "base"},
        }
        self.spec = dict(version=1, width=128, height=192, fps=24, shots=[self.shot])
        self.title = self.root / "title.json"
        self.art = {
            "version": 1,
            "background": "#071527",
            "nodes": [
                {
                    "id": "disc",
                    "type": "shape",
                    "ellipse": True,
                    "fill": "#eeab53",
                    "x": "50%",
                    "y": "50%",
                    "w": 150,
                    "h": 150,
                }
            ],
        }
        self.write()

    def write(self):
        self.file.write_text(json.dumps(self.spec))
        self.title.write_text(json.dumps(self.art))

    def test_incompatible_base(self):
        self.shot["inputs"] = ["unused"]
        self.write()
        with self.assertRaisesRegex(ValueError, "Base designs"):
            read(self.root)
        self.shot.pop("inputs")
        self.shot["design"]["mode"] = "bad"
        self.write()
        with self.assertRaisesRegex(ValueError, "mode"):
            read(self.root)

    @unittest.skipUnless(
        all(shutil.which(x) for x in ("rsvg-convert", "fc-match", "ffprobe", "ffmpeg")), "graphics tools"
    )
    def test_a_swapped_cache_pair_never_changes_the_export(self):
        from filmkit.graphics import render
        from filmkit.plan import fingerprint
        from filmkit.production import cache

        spec = read(self.root)

        def export(name):
            output = self.root / f"{name}.mp4"
            finish(self.root, spec, self.root / "unused", None, output)
            return fingerprint(output)

        original = export("original")
        graphics = render(self.root, spec, self.shot)
        art = fingerprint(graphics)
        composites = cache(self.root) / "composite"
        (comp,) = composites.glob("*/video.mp4")
        self.art["background"] = "#af5341"
        self.write()
        other = export("other")
        self.assertNotEqual(original, other)
        second = render(self.root, spec, self.shot)
        (swap,) = [p for p in composites.glob("*/video.mp4") if p != comp]
        self.art["background"] = "#071527"
        self.write()
        for src, dst in ((second, graphics), (swap, comp)):
            with self.subTest(cache=dst.suffix):
                shutil.copyfile(src, dst)
                shutil.copyfile(src.with_name("sha256"), dst.with_name("sha256"))
                if dst == graphics:
                    self.assertEqual(fingerprint(render(self.root, spec, self.shot)), art)
                else:
                    self.assertEqual(export("recovered"), original)

    def test_missing_design(self):
        self.title.unlink()
        self.assertEqual(missing(self.root, read(self.root)), ["title.json"])

    @unittest.skipUnless(
        all(shutil.which(x) for x in ("rsvg-convert", "fc-match", "ffprobe", "ffmpeg")), "graphics tools"
    )
    def test_motion_to_preview_and_export(self):
        root = self.root
        spec = read(root)
        (root / "assets").mkdir()
        (root / "assets/manifest.json").write_text('{"version":1,"assets":[]}')

        def signature(settings, stage):
            return graph(root, settings)[stage + "/010-opening"]["inputs"]

        render_key = signature(spec, "render")
        old = snapshot(root, spec)
        self.assertEqual(changes(old, {})["frames"], 0)
        preview(root, spec, root / "preview.mp4")
        finish(root, spec, root / "unused", None, root / "test.mp4")
        verify_video(root / "test.mp4", spec, True)
        self.art["background"] = "#051729"
        self.write()
        self.assertNotEqual(render_key, signature(spec, "render"))
        changed = changes(snapshot(root, spec), old)
        self.assertEqual(changed["composite_shots"], ["010-opening"])
        self.assertEqual(changed["frames"], 0)
        self.shot.update(inputs=["model.py"])
        self.spec["render"] = {"engine": "CYCLES", "samples": 4, "seed": 17}
        self.shot["design"]["mode"] = "overlay"
        self.art.pop("background")
        (root / "model.py").write_text("1")
        self.write()
        hybrid = read(root)
        render_key = signature(hybrid, "render")
        post_key = signature(hybrid, "compositing")
        before = snapshot(root, hybrid)
        self.art["nodes"][0]["fill"] = "#decade"
        self.write()
        self.assertEqual(render_key, signature(hybrid, "render"))
        self.assertNotEqual(post_key, signature(hybrid, "compositing"))
        after = snapshot(root, hybrid)
        self.assertEqual(changes(after, before)["frames"], 0)
        self.assertEqual(changes(after, before)["composite_shots"], ["010-opening"])
        self.assertEqual(changes(after, {})["frames"], 5)
        preview(root, hybrid, root / "hybrid.mp4")
        (root / "model.py").write_text("2")
        self.assertEqual(changes(snapshot(root, hybrid), after)["frames"], 5)
