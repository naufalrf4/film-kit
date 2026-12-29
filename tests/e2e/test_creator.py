"""Creator signs a fictional local production and changes only its sound, with no second render."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.farm.bundle import rendered
from filmkit.plan import fingerprint, read

from filmkit import archive, template
from filmkit.pipeline import ledger
from filmkit.pipeline.requirements import before_run
from filmkit.pipeline.submission import submit

KIT = Path(__file__).resolve().parents[2]
SCENE = "shots/platform/calibration.blend"
MATERIALS = "shots/platform/calibration.materials.json"
JOBS = "renders/frames"
JOB = JOBS + "/platform"
PROXY = "shots/platform/block.png"
SOUND = "audio/sfx/pulse.wav"
MIX = "audio/mix.json"


@unittest.skipUnless(
    all(shutil.which(tool) for tool in ("blender", "ffmpeg", "ffprobe")), "Media tools required"
)
class SoloReview(unittest.TestCase):
    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def run_tool(self, *args, reject=None):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True)
        if reject:
            self.assertNotEqual(result.returncode, 0, args)
            self.assertIn(reject, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, (args, result.stdout[-700:], result.stderr[-700:]))
        return result.stdout

    def kit(self, *args, reject=None):
        return self.run_tool(sys.executable, "-B", "-m", *args, reject=reject)

    def blender(self, script, *args, opened=()):
        self.run_tool(
            "blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            *opened,
            "--python-exit-code",
            "1",
            "-P",
            ".filmkit/modules/blender/tools/" + script,
            "--",
            *args,
        )

    def status(self):
        return ledger.inspect(self.root, self.spec)

    def decide(self, row):
        self.assertEqual((row["status"], row["reason"], row["review"]["frame"]), ("", "", None))
        self.assertEqual(self.status()["stages"][row["scope"]], "READY_FOR_REVIEW")
        data = dict(
            row,
            status="APPROVED",
            reason="Synthetic test in a temporary directory.",
            review=dict(
                frame=0,
                severity="OK",
                cause="Calibration fixture",
                impact="Exercises a single operator",
                recommendation="Keep the test",
            ),
        )
        if row["scope"] == "story":
            for fields, human in (
                ({}, False),
                ({"by": "Someone else"}, True),
                ({"axis": "technical"}, True),
                ({"key": "old"}, True),
                ({"status": "WAIVED"}, True),
            ):
                with self.subTest(data=fields), self.assertRaises(ValueError):
                    ledger.record(self.root, self.spec, dict(data, **fields), human=human)
        ledger.record(self.root, self.spec, data, human=True)

    def audition(self, version, gain):
        self.write(MIX, dict(cues=[dict(bus="sfx", file=SOUND, frame=0, gain_db=gain)]))
        copy = f"reviews/{version}.mix.wav"
        preview = f"renders/previews/{version}.mp4"
        self.kit("filmkit", "mix", "--review", version)
        self.kit("filmkit", "preview", preview)
        return preview, copy

    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.home / "creator"
        template.create(KIT, self.root)
        self.spec = read(self.root)
        shot = dict(self.spec["shots"][0], **{"in": 7, "out": 10}, proxy=PROXY, assets=["blocking"])
        shot.pop("story")
        self.spec.update(width=96, height=72, fps=24, shots=[shot], mix=MIX, audio_assets=["pulse"])
        self.spec["render"].update(device="CPU", samples=2, denoise=False)
        self.write("film.json", self.spec)
        self.write(MIX, dict(cues=[dict(bus="sfx", file=SOUND, frame=0)]))
        ffmpeg = ("ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i")
        self.run_tool(*ffmpeg, "testsrc2=size=96x72:rate=24", "-frames:v", "1", "-threads:v", "1", PROXY)
        self.run_tool(*ffmpeg, "sine=sample_rate=48000:duration=0.125", SOUND)

        def asset(key, file):
            return dict(
                id=key,
                version="1",
                source="Generated calibration",
                license="fixture",
                author="Test",
                credit="Test",
                use=["production"],
                files={file: fingerprint(self.root / file)},
            )

        self.write(
            "assets/manifest.json", dict(version=1, assets=[asset("pulse", SOUND), asset("blocking", PROXY)])
        )
        ledger.setup(self.root, creator="Fixture Owner")

    def test_story_to_revision_without_rerendering(self):
        spec = self.spec
        root = self.root
        self.assertEqual(read(root), spec)
        self.assertEqual(
            self.status()["stages"], dict(story="NOT_STARTED", preview="BLOCKED", delivery="BLOCKED")
        )
        self.decide(submit(root, spec, "story"))
        self.blender("courtyard.py", "platform", SCENE)
        self.kit("filmkit.farm", "pack", "platform", SCENE, JOB, reject="preview")
        self.assertFalse((root / JOB).exists())
        preview, track = self.audition("one", 0)
        with self.assertRaisesRegex(ValueError, "materials.json"):
            submit(root, spec, "preview", preview, mix=track)
        self.blender("inspect_scene.py", MATERIALS, "--strict", opened=(SCENE,))
        self.decide(submit(root, spec, "preview", preview, mix=track))
        checks = self.status()["details"]["preview"]["checks"]
        self.assertEqual(checks["sha256"], fingerprint(root / preview))
        self.assertEqual(checks["artistic"], "HUMAN_REVIEW_REQUIRED")
        self.kit("filmkit.farm", "pack", "platform", SCENE, JOB)
        self.kit("filmkit.farm", "run", JOB, "7", "10")
        original = rendered(root / JOB)
        self.assertEqual(len(original["sha256"]), 3)
        first = "exports/master/one.mp4"
        self.kit("filmkit", "finish", JOBS, first)
        self.assertEqual(self.status()["stages"]["delivery"], "NOT_STARTED")
        with self.assertRaises(ValueError):
            archive.inventory(root)
        self.decide(submit(root, spec, "delivery", first))
        programme = self.status()["details"]["delivery"]["checks"]
        self.assertEqual(programme["reference"], fingerprint(root / track))
        self.assertEqual(programme["video"], fingerprint(root / first))
        self.assertEqual(programme["windows"][0]["shot"], "platform")
        self.assertIsNone(self.status()["next"])

        preview, track = self.audition("two", -6)
        progress = self.status()
        self.assertEqual(progress["invalidated"], ["preview", "delivery"])
        self.assertNotIn("checks", progress["details"]["preview"])
        self.assertEqual(progress["stages"]["story"], "APPROVED")
        with self.assertRaisesRegex(ValueError, "impact"):
            submit(root, spec, "preview", preview, mix=track)
        with self.assertRaisesRegex(ValueError, "preview"):
            before_run(root, root / JOB)
        with self.assertRaisesRegex(ValueError, "mix"):
            submit(root, spec, "preview", preview, mix="reviews/one.mix.wav", impact=progress["impact"])
        self.decide(submit(root, spec, "preview", preview, mix=track, impact=progress["impact"]))
        before_run(root, root / JOB)
        second = "exports/master/two.mp4"
        self.kit("filmkit", "finish", JOBS, second)
        self.assertNotEqual(fingerprint(root / first), fingerprint(root / second))
        self.assertEqual(rendered(root / JOB), original)
        impact = self.status()["impact"]
        with self.assertRaisesRegex(ValueError, "master.json"):
            submit(root, spec, "delivery", first, impact=impact)
        row = submit(root, spec, "delivery", second, impact=impact)
        frame = root / JOB / "results" / original["job"] / "000007.png"
        pixels = frame.read_bytes()

        def replace(image):
            frame.write_bytes(image)
            frame.with_suffix(".sha256").write_text(fingerprint(frame))

        replace((root / PROXY).read_bytes())
        with self.assertRaisesRegex(ValueError, "master.json"):
            self.decide(row)
        replace(pixels)
        self.decide(row)
        sealed = self.home / "recovery"
        receipt = archive.create(root, sealed)
        archive.verify(sealed, expected=receipt["seal"])
        self.assertEqual(rendered(sealed / JOB), original)
        self.assertEqual(ledger.inspect(sealed, read(sealed))["stages"]["delivery"], "APPROVED")
        # A different PNG and a matching local checksum cannot take the place of reviewed pixels.
        replace((root / PROXY).read_bytes())
        with self.assertRaisesRegex(ValueError, "master.json"):
            archive.inventory(root)
