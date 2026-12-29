"""Exercise the full review protocol with disposable generated bars and fictional signatories."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.plan import fingerprint, read
from filmkit.records import put

from filmkit import archive, plates, qc, template
from filmkit.delivery import finish
from filmkit.pipeline import ledger

KIT = Path(__file__).resolve().parents[2]
TEAM = dict(
    director="fictional director",
    technical="fictional TD",
    qc="independent test QC",
    producer="fixture producer",
)
NOTE = dict(
    severity="OK",
    frame=0,
    cause="test pattern",
    impact="exercise review flow",
    recommendation="retain fixture",
)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class ReviewFlow(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.home / "film"
        template.create(KIT, self.root, mode="studio")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=96x72:rate=24",
                "-frames:v",
                "8",
                "-threads:v",
                "1",
                self.home / "%03d.png",
            ],
            check=True,
        )
        plates.ingest(self.home / "001.png", self.root / "plates/probe", 8, 24)
        shot = {
            "id": "probe",
            "beat": "Calibrate the monitor.",
            "plate": "plates/probe",
            "assets": ["pattern"],
            "in": 0,
            "out": 8,
        }
        data = dict(version=1, purpose="production", mode="studio", shots=[shot], width=96, height=72, fps=24)
        (self.root / "film.json").write_text(json.dumps(data))
        self.spec = read(self.root)
        record = dict(
            id="pattern",
            version="1",
            author="tester",
            source="generated pattern",
            license="fixture",
            credit="test",
            use=["production"],
            files={"plates/probe/plate.json": fingerprint(self.root / "plates/probe/plate.json")},
        )
        (self.root / "assets/manifest.json").write_text(json.dumps(dict(version=1, assets=[record])))
        ledger.setup(self.root, **TEAM)

    def decide(self, scope, key, evidence, *, cut=None, impact=None):
        row = dict(
            scope=scope,
            key=key,
            evidence=evidence,
            reason="synthetic fixture",
            by="fixture artist",
            axis="submission",
            status="READY_FOR_REVIEW",
        )
        if impact:
            row["impact"] = impact
        ledger.record(self.root, self.spec, row, cut=cut)
        for axis, role in ledger.AXES.items():
            ledger.record(
                self.root,
                self.spec,
                dict(
                    row,
                    axis=axis,
                    status="APPROVED",
                    by=TEAM[role],
                    review=dict(
                        NOTE,
                        frame=next(
                            (shot["in"] for shot in self.spec["shots"] if scope.endswith("/" + shot["id"])), 0
                        ),
                    ),
                ),
                human=True,
                cut=cut,
            )

    def test_edit_removal_needs_impact_then_retires_only_its_own_scopes(self):
        main = self.spec
        for scope in ledger.inspect(self.root, main)["stages"]:
            if scope == "delivery":
                continue
            self.decide(scope, ledger.inspect(self.root, main)["details"][scope]["key"], ["story/brief.md"])
        first = ledger.inspect(self.root, main)["details"]
        self.spec = dict(main, shots=[dict(main["shots"][0], id="replacement")])
        (self.root / "edits/alternate.json").write_text(json.dumps(self.spec))

        def status():
            return ledger.inspect(self.root, self.spec, cut="alternate")

        self.assertIn("assets/probe", status()["removed"])
        for scope in status()["stages"]:
            if scope in ("development", "preproduction", "delivery"):
                continue
            info = status()
            key = info["details"][scope]["key"]
            if scope == "editorial":
                with self.assertRaisesRegex(ValueError, "impact"):
                    self.decide(scope, key, ["story/brief.md"], cut="alternate")
            self.decide(scope, key, ["story/brief.md"], cut="alternate", impact=info["impact"])
        self.assertIsNone(status()["impact"])
        self.assertEqual(status()["removed"], [])
        self.assertEqual(ledger.inspect(self.root, main)["details"], first)

    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_named_blender_edit_to_archive(self):
        """A real, disposable three-frame production run with mock human decisions."""
        from filmkit.farm.bundle import rendered

        def run(*cmd):
            output = subprocess.run(
                cmd, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
            )
            self.assertEqual(output.returncode, 0, output.stdout[-1600:])
            return output.stdout

        def cli(module, *args):
            return run(sys.executable, "-B", "-m", module, *args)

        def blender(script, *args, scene=()):
            return run(
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                *scene,
                "--python-exit-code",
                "1",
                "-P",
                ".filmkit/modules/blender/tools/" + script,
                "--",
                *args,
            )

        base = read(KIT / "starter")
        shot = dict(base["shots"][0], **{"in": 7, "out": 10})
        base.update(width=96, height=72, fps=24, shots=[shot], purpose="production")
        base["render"].update(device="CPU", samples=2, denoise=False)
        (self.root / "edits/camera.json").write_text(json.dumps(base))
        self.spec = read(self.root, "camera")
        cut = ("--cut", "camera")
        self.assertIn("--cut camera", cli("filmkit", "brief", "--human", *cut))
        scene = "shots/platform/probe.blend"
        materials = "reviews/probe.materials.json"
        blender("courtyard.py", "platform", scene, *cut)
        blender("inspect_scene.py", materials, "--strict", scene=(scene,))
        audit = json.loads((self.root / materials).read_text())
        self.assertEqual((audit["frames"], audit["first"], audit["last"]), (3, 7, 9))
        from filmkit.records import hashes

        from filmkit.pipeline.requirements import validate_evidence

        fx = dict(stage="fx", shot="platform")
        for index, missing in enumerate(
            (
                dict(frames=2),
                dict(materials={}),
                dict(pixel_aspect=[1, 2]),
                dict(objects=[{"materials": []}]),
                dict(coverage=None),
                dict(materials={"surface/example": {"technical": ["missing_image"]}}),
            )
        ):
            stale = f"reviews/bad-{index}.materials.json"
            put(self.root, stale, dict(audit, **missing))
            with self.assertRaisesRegex(ValueError, "material coverage"):
                validate_evidence(self.root, self.spec, fx, hashes(self.root, [scene, stale]), {})

        evidence = ["story/brief.md"]
        folder = "renders/frames/platform"
        dest = self.root / folder
        movie = "exports/master/calibration.mp4"
        for scope in ledger.inspect(self.root, self.spec, cut="camera")["stages"]:
            if scope == "fx/platform":
                evidence = [scene, materials]
            elif scope == "render/platform":
                cli("filmkit.farm", "pack", "platform", scene, folder, *cut)
                with self.assertRaisesRegex(ValueError, "repack"):
                    from filmkit.pipeline.requirements import before_run

                    before_run(self.root, dest)
                cli("filmkit.farm", "run", folder, "7", "10", *cut)
                self.assertEqual(len(rendered(dest)["sha256"]), 3)
                cli("filmkit.farm", "evidence", folder, "reviews/probe.frames.json")
                evidence = [folder + "/job.json", "reviews/probe.frames.json"]
                self.check_mismatched_return(dest, scope)
            elif scope == "delivery":
                cli("filmkit", "finish", "renders/frames", movie, *cut)
                cli("filmkit.qc", movie, "reviews/probe.qc.json", *cut)
                evidence = [movie, movie.replace(".mp4", ".master.json"), "reviews/probe.qc.json"]
            else:
                evidence = ["story/brief.md"]
            key = ledger.inspect(self.root, self.spec, cut="camera")["details"][scope]["key"]
            self.decide(scope, key, evidence, cut="camera")
        self.assertEqual(json.loads(cli("filmkit.gates", "status", *cut))["stages"]["delivery"], "APPROVED")
        self.assertEqual(json.loads(cli("filmkit", "status"))["stages"]["development"], "NOT_STARTED")
        restore = self.home / "sealed"
        cli("filmkit.archive", "create", restore, *cut)
        saved = read(restore, "camera")
        self.assertEqual(ledger.inspect(restore, saved, cut="camera")["stages"]["delivery"], "APPROVED")
        self.assertEqual(rendered(restore / folder), rendered(dest))

    def check_mismatched_return(self, dest, scope):
        """A self-consistent package can still contain the wrong scene or render recipe."""
        from filmkit.farm.bundle import rendered
        from filmkit.plan import digest
        from filmkit.records import hashes

        from filmkit.pipeline.requirements import before_run, validate_evidence

        info = ledger.inspect(self.root, self.spec, cut="camera")["details"]
        for name in ("shot.blend", "film.json"):
            with self.subTest(file=name):
                folder = self.root / ("scratch-" + name)
                shutil.copytree(dest, folder)
                path = folder / name
                if name == "film.json":
                    package = json.loads(path.read_text())
                    package["render"]["samples"] += 100
                    path.write_text(json.dumps(package))
                else:
                    path.write_bytes(b"other scene")
                job = folder / "job.json"
                manifest = json.loads(job.read_text())
                before = digest(manifest)
                manifest["files"][name] = fingerprint(path)
                job.write_text(json.dumps(manifest))
                (folder / "results" / before).rename(folder / "results" / digest(manifest))
                returned = rendered(folder)
                row = put(self.root, folder.name + "/result.frames.json", returned)
                evidence = hashes(self.root, [p.relative_to(self.root).as_posix() for p in (row, job)])
                with self.assertRaises(ValueError):
                    validate_evidence(self.root, self.spec, info[scope], evidence, info)
                with self.assertRaises(ValueError):
                    before_run(self.root, folder, cut="camera")

    def test_sound_review_requires_the_listened_file_and_rejects_cache_replacement(self):
        from filmkit.mix import render
        from filmkit.production import cache
        from filmkit.timeline import resolve

        tone = "audio/sfx/pulse.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=sample_rate=48000:duration=1",
                "-af",
                "atrim=end_sample=16000",
                self.root / tone,
            ],
            check=True,
        )
        manifest = self.root / "assets/manifest.json"
        data = json.loads(manifest.read_text())
        data["assets"].append(
            dict(data["assets"][0], id="pulse", files={tone: fingerprint(self.root / tone)})
        )
        manifest.write_text(json.dumps(data))
        self.spec.update(audio_assets=["pulse"], mix="audio/mix.json")
        (self.root / "audio/mix.json").write_text(
            json.dumps(dict(cues=[dict(bus="sfx", file=tone, frame=0)]))
        )
        (self.root / "film.json").write_text(json.dumps(self.spec))
        for scope in ledger.inspect(self.root, self.spec)["stages"]:
            if scope not in ("sound", "delivery"):
                self.decide(
                    scope, ledger.inspect(self.root, self.spec)["details"][scope]["key"], ["story/brief.md"]
                )
        key = ledger.inspect(self.root, self.spec)["details"]["sound"]["key"]
        with self.assertRaisesRegex(ValueError, "mix.wav"):
            self.decide("sound", key, ["story/brief.md"])
        wrong = "reviews/other.mix.wav"
        shutil.copyfile(self.root / tone, self.root / wrong)
        with self.assertRaisesRegex(ValueError, "mix"):
            self.decide("sound", key, [wrong])
        cmd = [sys.executable, "-B", "-m", "filmkit", "mix", "--review", "desk-01"]
        output = json.loads(subprocess.check_output(cmd, cwd=self.root, text=True))
        proof = "reviews/desk-01.mix.wav"
        reviewed = self.root / proof
        self.assertEqual(Path(output["review"]), reviewed)
        sha = fingerprint(reviewed)
        self.assertNotEqual(subprocess.run(cmd, cwd=self.root, capture_output=True).returncode, 0)
        self.assertEqual(fingerprint(reviewed), sha)
        self.decide("sound", key, [proof, "story/brief.md"])
        master = render(cache(self.root), resolve(self.root, self.spec))["master"]
        finish(self.root, self.spec, self.root / "unused", master, self.root / "exports/master/listened.mp4")
        shutil.copyfile(self.root / tone, master)
        master.with_name("sha256").write_text(fingerprint(master))
        self.assertNotEqual(fingerprint(master), sha)
        fake = self.root / "exports/master/substitute.mp4"
        with self.assertRaisesRegex(ValueError, "reviewed mix"):
            finish(self.root, self.spec, self.root / "unused", master, fake)
        self.assertFalse(fake.exists())
        self.assertEqual(fingerprint(reviewed), sha)
        # The CLI must choose the approved listening copy even if the cache is wrong.
        subprocess.run(
            [sys.executable, "-B", "-m", "filmkit", "finish", "unused", fake],
            cwd=self.root,
            check=True,
            capture_output=True,
        )
        self.assertEqual(fingerprint(self.root / "exports/master/listened.mp4"), fingerprint(fake))
        self.assertNotEqual(fingerprint(master), sha)
        reviewed.write_bytes(b"altered")
        status = ledger.inspect(self.root, self.spec)["stages"]
        self.assertEqual(status["sound"], "INVALIDATED")
        self.assertEqual(status["editorial"], "APPROVED")

    def test_approvals_to_archive_and_back(self):
        for scope in ledger.inspect(self.root, self.spec)["stages"]:
            if scope == "delivery":
                continue
            self.decide(
                scope, ledger.inspect(self.root, self.spec)["details"][scope]["key"], ["story/brief.md"]
            )
        result = self.root / "exports/master/take.mp4"
        finish(self.root, self.spec, self.root / "unused", None, result)
        with self.assertRaises(ValueError):
            finish(self.root, self.spec, self.root / "unused", None, result)
        key = ledger.inspect(self.root, self.spec)["details"]["delivery"]["key"]
        report = qc.analyze(result, self.spec)
        self.assertTrue(report["technical_ok"], report)
        put(self.root, "reviews/test.qc.json", report)
        evidence = ["exports/master/take.mp4", "reviews/test.qc.json"]
        with self.assertRaisesRegex(ValueError, "master.json"):
            self.decide("delivery", key, evidence)
        other = dict(approval=key, version=1, sha256="different")
        put(self.root, "reviews/swapped.master.json", other)
        with self.assertRaisesRegex(ValueError, "master.json"):
            self.decide("delivery", key, [*evidence, "reviews/swapped.master.json"])
        self.decide("delivery", key, [*evidence, "exports/master/take.master.json"])
        restored = self.home / "copy"
        seal = archive.create(self.root, restored)
        self.assertEqual(seal["purpose"], "production")
        self.assertEqual(archive.verify(restored, expected=seal["seal"]), seal)
        self.assertEqual(ledger.inspect(restored, read(restored))["stages"]["delivery"], "APPROVED")
        self.assertFalse((restored / "reviews/swapped.master.json").exists())
        # A valid manifest cannot save a damaged plate.
        (restored / "plates/probe/000000.png").write_bytes(b"altered")
        with self.assertRaises(ValueError):
            ledger.inspect(restored, read(restored))
