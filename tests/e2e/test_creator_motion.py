"""Run Creator as a fictional reviewer in a disposable, silent, eight-frame 2D project."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.plan import fingerprint

KIT = Path(__file__).resolve().parents[2]
PREVIEW = "renders/previews/a.mp4"
MASTER = "exports/master/a.mp4"
DESIGN = "graphics/kinetic.json"
FONT = "assets/fonts/LiberationSans-Regular.ttf"


@unittest.skipUnless(
    all(shutil.which(tool) for tool in ("ffmpeg", "ffprobe", "fc-match", "rsvg-convert")),
    "Motion review requires FFmpeg, Fontconfig and librsvg",
)
class CreatorMotionTest(unittest.TestCase):
    def cli(self, *args, cwd=None, fails=False):
        result = subprocess.run(
            [sys.executable, "-B", "-m", *args], cwd=cwd or self.root, text=True, capture_output=True
        )
        if fails:
            self.assertNotEqual(result.returncode, 0, (args, result.stdout))
            return result.stderr
        self.assertEqual(result.returncode, 0, (args, result.stderr))
        return result.stdout

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def load(self, name):
        return json.loads((self.root / name).read_text(encoding="utf-8"))

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "film"
        self.cli("filmkit", "new", "--motion", self.root, cwd=KIT)
        spec = self.load("film.json")
        for data in (spec, self.load(".filmkit/project.json")):
            self.assertEqual((data["mode"], data["purpose"]), ("creator", "production"))
        visual = self.load("config/visual.json")
        self.write("config/visual.json", dict(visual, width=160, height=96, fps=8))
        self.write(
            "film.json",
            dict(
                spec,
                silent=True,
                shots=[
                    {
                        "id": "utara",
                        "in": 0,
                        "out": 8,
                        "beat": "Teks bergerak perlahan ke kanan.",
                        "design": {"mode": "base", "file": DESIGN},
                        "assets": ["font-sans"],
                    }
                ],
            ),
        )
        self.write(
            DESIGN,
            {
                "version": 1,
                "background": "#102E2F",
                "tokens": "config/design.json",
                "nodes": [
                    {
                        "id": "word",
                        "type": "title",
                        "text": "Utara",
                        "font": "$sans",
                        "size": 200,
                        "fill": "#F3EBD5",
                        "anchor": "middle",
                        "y": "55%",
                        "x": {"keys": [[0, "40%"], [7, "60%", "smooth"]]},
                    }
                ],
            },
        )
        source = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "Liberation Sans:weight=regular"], text=True
        )
        shutil.copyfile(source, self.root / FONT)
        font = dict(
            id="font-sans",
            version="fixture-1",
            author="Liberation Fonts contributors",
            source="https://github.com/liberationfonts/liberation-fonts",
            license="SIL OFL 1.1",
            credit="Liberation Sans",
            use=["production"],
            files={FONT: fingerprint(self.root / FONT)},
        )
        self.write("assets/manifest.json", dict(version=1, assets=[font]))
        self.cli("filmkit.gates", "setup", "--creator", "Ayu")

    def approve_fixture(self, scope, *args):
        row = json.loads(self.cli("filmkit.gates", "submit", scope, *args))
        self.assertEqual((row["scope"], row["by"], row["axis"]), (scope, "Ayu", "creative"))
        self.assertTrue(row["key"])
        self.assertTrue(row["evidence"])
        self.assertTrue(all((self.root / name).is_file() for name in row["evidence"]))
        row.update(
            status="APPROVED",
            reason="Synthetic CLI test only.",
            review=dict(
                frame=0,
                severity="OK",
                cause="Synthetic title.",
                impact="Fixture only.",
                recommendation="Keep the test case.",
            ),
        )
        decision = f"reviews/{scope}-{row['key']}-test.json"
        self.write(decision, row)
        self.cli("filmkit.gates", "record", decision, "--human-reviewed")
        return row["evidence"]

    def test_story_to_recoverable_2d_delivery(self):
        self.approve_fixture("story")
        self.cli("filmkit", "preview", PREVIEW)
        receipt = "renders/previews/a.preview.json"
        self.assertEqual(self.load(receipt)["shots"][0]["source"], "design")
        preview_evidence = self.approve_fixture("preview", PREVIEW)
        self.assertIn(PREVIEW, preview_evidence)
        self.assertIn(receipt, preview_evidence)
        self.cli("filmkit", "finish", "renders/frames", MASTER)
        evidence = self.approve_fixture("delivery", MASTER)
        self.assertIn(MASTER, evidence)
        self.assertIn("exports/master/a.master.json", evidence)
        (report,) = [self.load(name) for name in evidence if name.endswith(".qc.json")]
        self.assertEqual(report["sha256"], fingerprint(self.root / MASTER))
        self.assertTrue(report["technical_ok"])
        self.assertFalse(report["preview"])
        self.assertNotIn("audio", report)
        status = json.loads(self.cli("filmkit.gates", "status"))
        self.assertEqual(status["stages"], dict(story="APPROVED", preview="APPROVED", delivery="APPROVED"))
        archive = self.root.parent / "recovery"
        saved = json.loads(self.cli("filmkit.archive", "create", archive))
        checked = json.loads(self.cli("filmkit.archive", "verify", archive, "--expected", saved["seal"]))
        self.assertEqual(checked["purpose"], "production")
        for name in [MASTER, PREVIEW, receipt, FONT]:
            self.assertEqual(fingerprint(archive / name), fingerprint(self.root / name))

    def test_registered_font_copy_cannot_disagree_with_the_manifest(self):
        self.approve_fixture("story")
        (self.root / FONT).write_bytes(b"wrong font")
        failure = self.cli("filmkit.gates", "status", "preview", fails=True)
        self.assertRegex(failure.lower(), r"font|checksum")

    def test_new_art_cannot_reuse_old_preview(self):
        self.approve_fixture("story")
        self.cli("filmkit", "preview", PREVIEW)
        self.write(DESIGN, dict(self.load(DESIGN), background="#152936"))
        error = self.cli("filmkit.gates", "submit", "preview", PREVIEW, fails=True)
        self.assertRegex(error.lower(), r"preview|stale|invalidated")
        self.assertFalse((self.root / MASTER).exists())

    def test_type_revision_reuses_story_and_requires_new_preview_evidence(self):
        def first_frame(movie):
            return subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", self.root / movie, "-frames:v", "1", "-f", "hash", "-"]
            )

        self.approve_fixture("story")
        story = json.loads(self.cli("filmkit.gates", "status", "story"))["accepted"]
        self.cli("filmkit", "preview", PREVIEW)
        original = self.approve_fixture("preview", PREVIEW)
        saved = {name: fingerprint(self.root / name) for name in original}
        first = self.load("renders/previews/a.preview.json")
        self.cli("filmkit", "snapshot", "reviews/before.json")

        design = self.load(DESIGN)
        design["nodes"][0]["size"] = 160
        self.write(DESIGN, design)
        changes = json.loads(self.cli("filmkit", "plan", "--since", "reviews/before.json"))
        self.assertEqual(changes["composite_shots"], ["utara"])
        self.assertTrue(changes["graphics_changed"])
        self.assertEqual(changes["frames"], 0)
        self.assertFalse(changes["edit_changed"] or changes["audio_changed"])

        impact = json.loads(self.cli("filmkit.gates", "impact"))
        self.assertEqual(impact["invalidated"], ["preview"])
        submit = ("filmkit.gates", "submit", "preview", PREVIEW)
        self.assertIn("--impact", self.cli(*submit, fails=True))
        stale = self.cli(*submit, "--impact", impact["impact"], fails=True)
        self.assertIn("preview receipt", stale.lower())

        movie = "renders/previews/b.mp4"
        receipt = "renders/previews/b.preview.json"
        self.cli("filmkit", "preview", movie)
        updated = self.load(receipt)
        self.assertNotEqual(first["review_key"], updated["review_key"])
        self.assertNotEqual(first_frame(PREVIEW), first_frame(movie))
        evidence = self.approve_fixture("preview", movie, "--impact", impact["impact"])
        self.assertEqual(set(evidence), {movie, receipt})
        approval = json.loads(self.cli("filmkit.gates", "status", "preview"))
        self.assertEqual(approval["status"], "APPROVED")
        self.assertEqual(approval["key"], updated["review_key"])
        self.assertEqual(approval["evidence"], {name: fingerprint(self.root / name) for name in evidence})
        self.assertEqual(story, json.loads(self.cli("filmkit.gates", "status", "story"))["accepted"])
        self.assertEqual(saved, {name: fingerprint(self.root / name) for name in original})
