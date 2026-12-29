"""End-to-end checks use the local optional graphics binaries, never Blender."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from filmkit.graphics import audit, dependencies, render, signature
from filmkit.media import video_format
from filmkit.plan import fingerprint

from modules import motion2d as graphics
from modules.motion2d.__main__ import main
from modules.motion2d.scene import Design
from modules.motion2d.vector import Canvas

TOOLS = ("fc-match", "rsvg-convert", "ffmpeg", "ffprobe")


@unittest.skipUnless(all(shutil.which(tool) for tool in TOOLS), "Optional graphics tools unavailable")
class GraphicsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=str(self.root / "cache")))
        self.shot = {
            "id": "sign",
            "in": 8,
            "out": 12,
            "beat": "The sign is legible",
            "inputs": ["mark.md"],
            "design": {"file": "art.json", "mode": "overlay"},
        }
        self.spec = dict(version=1, fps=25, width=192, height=120, shots=[self.shot])
        self.args = self.root, self.spec, self.shot
        self.source = self.root / "art.json"

    def art(self, *nodes, **kwargs):
        self.source.write_text(json.dumps(dict(version=1, nodes=list(nodes), **kwargs)))

    def pixels(self, clip):
        return subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", clip, "-pix_fmt", "rgba", "-f", "rawvideo", "-"]
        )

    def test_starter_text_fits_at_reveal_and_hold_in_all_layouts(self):
        root = Path(__file__).resolve().parents[2] / "examples/motion"
        spec = json.loads((root / "film.json").read_text())
        for width, height in ((540, 960), (480, 600), (540, 540), (960, 540)):
            for shot in spec["shots"]:
                with self.subTest(size=(width, height), shot=shot["id"]):
                    scene = Design(root, dict(spec, width=width, height=height), shot)
                    findings = {}
                    for frame in (8, 45):
                        Canvas(scene, frame, findings).markup()
                    self.assertFalse(findings)

    def test_english_compass_lines_have_a_visible_gap_after_the_reveal(self):
        # Both lines can fit the safe area while the ascender on the h touches the question.
        class TitleProbe(Canvas):
            def _text_check(self, node, box, size, fill):
                bounds[node["id"]] = [
                    (self.origin + self.factor * complex(x, y)).imag * self.design.scale
                    for x in box[::2]
                    for y in box[1::2]
                ]

        root = Path(__file__).resolve().parents[2] / "examples/motion"
        spec = json.loads((root / "film.json").read_text())
        for width, height in ((540, 960), (480, 600), (540, 540), (960, 540)):
            scene = Design(root, dict(spec, width=width, height=height), spec["shots"][0])
            for frame in (23, 45):
                with self.subTest(size=(width, height), frame=frame):
                    bounds = {}
                    TitleProbe(scene, frame, {}).markup()
                    self.assertGreater(min(bounds["answer"]) - max(bounds["question"]), 1)

    def test_crop_exact_duration_straight_alpha_and_cache_repair(self):
        self.shot["crop"] = [22, 0, 144, 112]
        self.art(
            {
                "id": "box",
                "type": "shape",
                "in": 1,
                "out": 3,
                "w": "50%",
                "h": "100%",
                "opacity": 0.5,
                "fill": "#ff0000",
            }
        )
        clip = render(*self.args)
        self.assertEqual(video_format(clip), (4, 25, 144, 112))
        raw = self.pixels(clip)
        step = 144 * 112 * 4
        self.assertFalse(any(raw[:step]))
        self.assertFalse(any(raw[-step:]))
        self.assertEqual(raw[step : step + 4], bytes([255, 0, 0, 128]))
        self.assertEqual(raw[step + 80 * 4 + 3], 0)
        expected = fingerprint(clip)
        with patch.object(graphics, "_encode", side_effect=AssertionError("cache missed")):
            self.assertEqual(render(*self.args), clip)
        clip.write_bytes(b"partial")
        self.assertEqual(fingerprint(render(*self.args)), expected)

    def test_single_frame_base_and_svg_sprite_matte(self):
        self.shot.update(out=9)
        self.shot["design"]["mode"] = "base"
        self.shot.pop("inputs")
        self.spec.update(width=120)
        atlas = self.root / "atlas.svg"
        atlas.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="10">'
            '<rect width="10" height="10" fill="red"/><rect x="10" width="10" height="10" fill="lime"/></svg>'
        )
        self.art(
            dict(
                id="sprite",
                type="sprite",
                w=1000,
                h=1000,
                file="atlas.svg",
                grid=[2, 1],
                index=1,
                matte=dict(d="M0 0 H500 V1000 H0Z"),
                clip=[0, 0, 1000, 500],
            ),
            background="#0000ff",
        )
        clip = render(*self.args)
        self.assertEqual(video_format(clip), (1, None, 120, 120))
        raw = self.pixels(clip)
        for x, y, rgba in (
            (20, 20, [0, 255, 0, 255]),
            (70, 20, [0, 0, 255, 255]),
            (20, 70, [0, 0, 255, 255]),
        ):
            i = (y * 120 + x) * 4
            self.assertEqual(raw[i : i + 4], bytes(rgba))
        atlas.write_text('<svg xmlns="http://www.w3.org/2000/svg"><image href="outside.png"/></svg>')
        with self.assertRaisesRegex(ValueError, "self-contained SVG"):
            Design(*self.args)

    def test_overflow_contrast_font_and_escaped_text(self):
        title = dict(
            type="title",
            id="heading",
            text="M<&>",
            x="50%",
            y="50%",
            size=100,
            anchor="middle",
            fill="#ffffff",
        )
        self.art(title, against="#111111")
        self.assertFalse(audit(*self.args)["findings"])
        self.assertIn("M&lt;&amp;&gt;", Canvas(Design(*self.args), 0).markup())
        self.art(dict(id="holder", type="group", x="50%", rotate=5, children=[title]), against="#fdfdfd")
        self.assertEqual({row["issue"] for row in audit(*self.args)["findings"]}, {"contrast", "overflow"})
        self.art(dict(title, font="FilmKit Missing Face 958237"))
        with self.assertRaisesRegex(ValueError, "Missing font"):
            Design(*self.args)
        self.art(dict(title, text="\U0010ffff"))
        with self.assertRaisesRegex(ValueError, "missing glyph"):
            audit(*self.args)

    def test_dynamic_dependencies_include_face_data_tokens_and_renderer(self):
        theme, copy = self.root / "style.json", self.root / "page.json"
        theme.write_text(json.dumps({"paper": "#ffffff"}))
        copy.write_text(json.dumps({"name": "Solo"}))
        self.art(
            dict(id="title", type="title", text="@name", fill="$paper"), tokens=theme.name, data=copy.name
        )
        version = signature(*self.args)
        self.assertIn("rsvg-convert", version["renderer"])
        font = Path(next(iter(version["fonts"].values()))["file"])
        self.assertEqual(version["files"][str(font)], fingerprint(font))
        self.assertEqual(set(dependencies(*self.args)), {theme.name, copy.name, self.source.name, str(font)})
        copy.write_text(json.dumps({"name": "Kediri"}))
        self.assertNotEqual(version, signature(*self.args))

    def test_only_referenced_cue_boundaries_invalidate_graphics(self):
        first = {"id": "lead", "in": 13, "out": 17}
        self.spec["shots"].insert(0, first)
        self.spec["mix"] = "mix.json"
        self.spec["audio"] = "already-mixed.wav"
        with wave.open(str(self.root / "dry.wav"), "wb") as audio:
            audio.setparams((1, 2, 48000, 0, "NONE", ""))
            audio.writeframes(bytes(4800 * 2))
        cues = [
            dict(id="word", bus="vo", file="dry.wav", shot="sign", frame=0, offset_ms=40, length_ms=40),
            dict(id="beat", bus="sfx", file="dry.wav", shot="sign", frame=3, length_ms=40),
            dict(id="other", bus="sfx", file="dry.wav", frame=0, length_ms=40),
        ]

        def read_times():
            (self.root / "mix.json").write_text(json.dumps(dict(cues=cues)))
            return Design(*self.args).identity({})

        self.art(
            {
                "id": "tick",
                "type": "shape",
                "w": 24,
                "h": 24,
                "fill": "#cc1100",
                "in": {"cue": "word"},
                "out": {"cue": "beat"},
                "x": {"keys": [[0, 0], [{"cue": "word", "edge": "end"}, 99]]},
            }
        )
        version = read_times()
        self.assertEqual(version["times"], {"word.start": 1, "word.end": 2, "beat.start": 3})
        cues[-1].update(frame=2)
        cues[0].update(gain_db=-2)
        self.assertEqual(read_times(), version)
        cues[0].update(offset_ms=0)
        self.assertNotEqual(read_times(), version)
        cues[0].update(id="renamed")
        with self.assertRaisesRegex(ValueError, "Unknown cue"):
            read_times()

    def test_kinetic_glyphs_are_actually_invisible_until_their_turn(self):
        self.art(
            dict(
                type="kinetic",
                id="letters",
                text="MM",
                size=460,
                unit="letter",
                duration=1,
                stagger=2,
                x="50%",
                y="65%",
                anchor="middle",
                fill="#ffffff",
            )
        )
        raw = self.pixels(render(*self.args))
        step = self.spec["width"] * self.spec["height"] * 4
        alpha = [sum(raw[i * step + 3 : (i + 1) * step : 4]) for i in range(4)]
        self.assertEqual(alpha[0], 0)
        self.assertGreater(alpha[1], 0)
        self.assertAlmostEqual(alpha[3] / alpha[1], 2, delta=0.1)

    def test_cli_uses_selected_cut_and_outputs_existing_clip(self):
        self.art(dict(id="disc", type="shape", ellipse=True, fill="#111122", w=40, h=50))
        (self.root / "cuts").mkdir()
        (self.root / "cuts" / "small.json").write_text(json.dumps(self.spec))
        output = io.StringIO()
        with (
            contextlib.chdir(self.root),
            contextlib.redirect_stdout(output),
            patch.object(sys, "argv", ["graphics", "--cut", "small", "--shot", "sign", "--render"]),
        ):
            main()
        (row,) = json.loads(output.getvalue())
        self.assertEqual(row["frames"], 4)
        self.assertTrue(Path(row["clip"]).is_file())

    def test_component_library_rasterizes_and_rejects_bad_data(self):
        source = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
            '<rect width="8" height="8" fill="#cc5d44"/></svg>'
        )
        subprocess.run(["rsvg-convert", "-o", self.root / "icon.png"], input=source.encode(), check=True)
        yellow = "#ffcd57"
        nodes = [
            dict(id="photo", type="image", w=100, h=100, file="icon.png", x=200, y=100, blur=2),
            dict(
                id="label", type="lower-third", x=40, y=260, text="Nama", detail="Keterangan", accent=yellow
            ),
            dict(id="logo", type="logo", file="icon.png", x=120, y=310, w=50, h=50, text="Kit"),
            dict(id="end", type="credits", x=820, y=840, lines=["Kredit", "Aset"]),
            dict(id="count", type="number", x=600, y=150, value=8.5, decimals=1),
            dict(
                id="dots",
                type="diagram",
                items=[["A", 100, 660], ["B", 240, 780]],
                links=[[0, 1]],
                accent=yellow,
            ),
            dict(
                id="route",
                type="route",
                x=350,
                y=560,
                w=240,
                h=120,
                accent=yellow,
                origin=[0, 0],
                lonlat=[[0, 0], [0.003, 0.002]],
                labels=[[1, "Ujung"]],
            ),
            dict(
                id="line",
                type="chart",
                x=900,
                y=120,
                w=350,
                h=220,
                style="line",
                rows=[["X", 4], ["Y", 2], ["Z", 3]],
                accent=yellow,
            ),
            dict(
                id="bars", type="chart", x=1320, y=400, w=210, h=400, rows=[["X", 4], ["Y", 2]], accent=yellow
            ),
            dict(
                id="morph",
                type="path",
                width=7,
                stroke={"colors": ["#ee2200", yellow]},
                points={"keys": [[0, [[50, 20], [550, 20]]], [3, [[50, 20], [400, 120]]]]},
                trim=0.8,
            ),
            dict(id="iris", type="transition", direction="iris", progress=0.08, fill=yellow),
        ]
        self.art(*nodes)
        scene = Design(*self.args)
        for frame in (0, 3):
            svg = Canvas(scene, frame).markup()
            self.assertIn("8,5", svg)
            self.assertIn("Ujung", svg)
            png = subprocess.check_output(["rsvg-convert"], input=svg.encode())
            self.assertGreater(len(png), 1000)
        for bad in (
            dict(nodes[5], links=[[0, 4]]),
            dict(nodes[6], lonlat=[[0, 0], [1, 0]]),
            dict(nodes[7], rows=[["X", 4], ["Y", -1]]),
            dict(nodes[-1], direction="invalid"),
        ):
            self.art(bad)
            with self.assertRaises(ValueError):
                Canvas(Design(*self.args), 0).markup()
