"""Timing and discovery stay usable without starting a renderer."""

import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.graphics import dependencies

from modules.motion2d.motion import Clock, blend, ease, sample
from modules.motion2d.scene import Design
from modules.motion2d.vector import Canvas, contrast


class GraphicsClockTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.shot = {
            "id": "map",
            "in": 22,
            "out": 46,
            "story": {"reveal": 7},
            "design": {"file": "art.json", "mode": "overlay"},
        }
        self.spec = dict(shots=[self.shot], width=360, height=640, fps=24)
        self.clock = Clock(self.root, self.spec, self.shot)

    def art(self, **kwargs):
        (self.root / "art.json").write_text(json.dumps(dict(version=1, **kwargs)))

    def test_random_keyframes_bounds_morph_and_easing(self):
        rng = random.Random(412)
        for curve in ("linear", "smooth", "in", "out", "hold", "spring", "anticipate", "overshoot"):
            self.assertAlmostEqual(ease(0, curve), 0)
            self.assertAlmostEqual(ease(1, curve), 1)
            for _ in range(15):
                a, b = sorted(rng.sample(range(1, 24), 2))
                motion = self.clock.compile({"points": {"keys": [[a, [[10, 11]]], [b, [[17, 20]], curve]]}})
                self.assertEqual(sample(motion, 0)["points"], [[10, 11]])
                self.assertEqual(sample(motion, b)["points"], [[17, 20]])
                t = rng.uniform(a, b)
                self.assertAlmostEqual(
                    sample(motion, t)["points"][0][0], 10 + ease((t - a) / (b - a), curve) * 7
                )
        self.assertEqual(blend("#000000", "#ffffff", 0.5), "#808080")
        self.assertEqual(blend("20%", "50%", 0.5), "35.0%")
        self.assertEqual(contrast("#ffffff", "#000000"), 21)

    def test_bad_keyframes_and_references_fail_before_export(self):
        for keys in (
            [],
            [[1, 1]],
            [[-1, 0], [2, 1]],
            [[0, 0], [25, 1]],
            [[0, 0], [0, 1]],
            [[2, 2], [1, 3]],
            [[True, 2], [3, 4]],
            [[0, 1], [1, 2, "bouncy"]],
            [[0, [1, 2]], [1, [1]]],
            [[0, 1], [1, float("nan")]],
        ):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                self.clock.compile(dict(keys=keys))
        for value in ({"cue": "missing"}, {"mark": "bad"}, {"mark": "end", "offset": 0.5}):
            with self.assertRaises(ValueError):
                self.clock.time(value)
        self.assertEqual(self.clock.time({"mark": "reveal", "offset": -2}), 5)
        self.assertEqual(self.clock.time({"mark": "end", "offset": -1}), 23)

    def test_missing_design_token_data_and_assets_are_discoverable(self):
        args = self.root, self.spec, self.shot
        self.assertEqual(dependencies(*args), ["art.json"])
        nodes = [
            dict(id="icon", type="image", file="marker.png", w=80, h=80),
            dict(id="title", type="title", font="$font", text="@heading"),
        ]
        self.art(tokens="theme.json", data="pages.json", nodes=nodes)
        self.assertEqual(set(dependencies(*args)), {"art.json", "theme.json", "pages.json", "marker.png"})

    def test_layout_after_crop_hierarchy_and_local_time(self):
        self.shot["crop"] = [20, 0, 320, 400]
        moves = {"keys": [[0, 10], [{"mark": "reveal"}, 20]]}
        point = dict(id="dot", type="shape", x=10, depth=2, w=30, h=20, fill="#ff1100")
        group = {"id": "map", "type": "group", "children": [point], "in": 2, "out": 10}
        self.art(camera=[2, 5], nodes=[group], layouts={"4:5": {"map": {"x": "50%", "y": moves}}})
        scene = Design(self.root, self.spec, self.shot)
        self.assertNotIn("<rect", Canvas(scene, 1).markup())
        svg = Canvas(scene, 7).markup()
        self.assertIn('width="320" height="400"', svg)
        self.assertIn("translate(500.0 20.0)", svg)
        self.assertIn("translate(6.0 -10.0)", svg)
        self.assertNotIn("<rect", Canvas(scene, 10).markup())

    def test_validate_node_intervals_ids_and_required_background(self):
        node = dict(id="pin", type="shape", w=50, h=50, fill="#bb1100")
        for nodes in (
            [node, node],
            [dict(node, id="")],
            [dict(node, type="unknown")],
            [dict(node, out=25)],
            [dict(node, **{"in": 2, "out": 2})],
        ):
            self.art(nodes=nodes)
            with self.assertRaises(ValueError):
                Design(self.root, self.spec, self.shot)
        self.art(nodes=[node], background="#fffaaa")
        with self.assertRaisesRegex(ValueError, "background"):
            Design(self.root, self.spec, self.shot)

    def test_missing_renderer_identifies_tool(self):
        from filmkit.graphics import doctor

        with (
            patch("subprocess.check_output", side_effect=FileNotFoundError),
            self.assertRaisesRegex(ValueError, "rsvg-convert"),
        ):
            doctor()
