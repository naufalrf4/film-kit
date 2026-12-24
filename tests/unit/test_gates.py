"""Synthetic human decisions live only in disposable fixtures. None approve example shots."""

import json
import tempfile
import unittest
from pathlib import Path

from filmkit.farm.bundle import stage
from filmkit.plan import fingerprint, read, snapshot
from filmkit.production import review
from filmkit.records import local

from filmkit import registry, simulation
from filmkit.delivery import finish
from filmkit.pipeline.ledger import AXES, inspect, record, setup

TEAM = dict(director="Test Director", technical="Test TD", qc="Test QC", producer="Test Producer")
NOTE = dict(severity="OK", frame=0, cause="clear line", impact="intention reads", recommendation="retain cue")


class GateTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = self.root / "film.json"
        (self.root / "assets").mkdir()
        self.manifest = self.root / "assets/manifest.json"
        self.manifest.write_text('{"version":1,"assets":[]}')
        self.spec = dict(
            purpose="production",
            version=1,
            fps=24,
            width=320,
            height=240,
            render=dict(engine="CYCLES", samples=8, seed=6),
            shots=[
                dict(id=name, beat="turn", inputs=[name + ".py"], out=12, **{"in": 0})
                for name in ("one", "two")
            ],
        )
        for file in ("one.py", "two.py", "note.md", "other.md"):
            (self.root / file).write_text("studio fixture")
        self.file.write_text(json.dumps(self.spec))
        setup(self.root, **TEAM)

    def test_fx_checks_linked_surface_and_wardrobe_coverage(self):
        from filmkit.records import hashes

        from filmkit.pipeline.requirements import check_openings, validate_evidence

        (self.root / "hero.blend").write_bytes(b"synthetic scene")
        clothing = dict(subject="Actor", frames=list(range(12)), rays=60, unmasked_skin_hits=7, findings=[])
        audit = dict(
            scene_sha256=fingerprint(self.root / "hero.blend"),
            first=0,
            last=11,
            frames=12,
            size=[320, 240],
            fps=24,
            pixel_aspect=[1, 1],
            coverage="conservative bounds",
            layer="Scene",
            materials={"surface/skin": {"technical": []}},
            objects=[dict(name="Actor", materials=["skin"])],
            issues=[],
            openings=[clothing],
        )

        def submit(**change):
            p = self.root / "hero.materials.json"
            p.write_text(json.dumps(dict(audit, **change)))
            validate_evidence(
                self.root,
                self.spec,
                dict(stage="fx", shot="one"),
                hashes(self.root, ["hero.blend", p.name]),
                {},
            )

        submit()
        check_openings(dict(audit, frames=3, openings=[dict(clothing, frames=[0, 2, 11])]))
        for bad in (
            dict(materials={"world/sky": {"technical": []}}),
            dict(openings=[dict(clothing, findings=[{"code": "possible_wardrobe_gap", "frame": 3}])]),
            dict(openings=[dict(clothing, unmasked_skin_hits=0)]),
            dict(openings=[dict(clothing, frames_without_skin=[4])]),
            dict(openings=[dict(clothing, frames=[2])]),
            dict(openings=[dict(clothing, frames=[0] * 11 + [11])]),
            dict(openings=[dict(clothing, subject="Other")]),
        ):
            with self.subTest(invalid=bad), self.assertRaises(ValueError):
                submit(**bad)

    def info(self):
        return inspect(self.root, self.spec)

    def row(self, scope, axis="submission", **kw):
        data = dict(
            scope=scope,
            key=self.info()["details"][scope]["key"],
            evidence=["note.md"],
            reason="Test fixture",
            axis=axis,
            by="Fixture Author" if axis == "submission" else TEAM[AXES[axis]],
            status="READY_FOR_REVIEW" if axis == "submission" else "APPROVED",
        )
        if axis != "submission":
            data["review"] = dict(NOTE)
        return dict(data, **kw)

    def approve(self, scope):
        record(self.root, self.spec, self.row(scope))
        for axis in AXES:
            record(self.root, self.spec, self.row(scope, axis), human=True)

    def test_named_cut_forks_approved_decisions_only_and_preserves_primary(self):
        self.approve("development")
        self.approve("preproduction")
        self.approve("animatic/one")
        record(self.root, self.spec, self.row("assets/one"))
        (self.root / "edits").mkdir()
        edit = self.root / "edits/short.json"
        short = read(self.root)
        short["shots"][0]["beat"] = "turn away"
        edit.write_text(json.dumps(short))

        def status():
            return inspect(self.root, short, cut="short")

        primary = self.info()
        before = status()
        self.assertEqual(before["invalidated"], ["animatic/one"])
        self.assertEqual(before["stages"]["assets/one"], "NOT_STARTED")
        self.assertEqual(before["stages"]["preproduction"], "APPROVED")
        row = self.row("animatic/one", key=before["details"]["animatic/one"]["key"], impact=before["impact"])
        with self.assertRaisesRegex(ValueError, "saved edit"):
            record(self.root, short, row)
        with self.assertRaisesRegex(ValueError, "impact"):
            record(self.root, short, dict(row, impact=None), cut="short")
        record(self.root, short, row, cut="short")
        self.assertEqual(status()["stages"]["animatic/one"], "READY_FOR_REVIEW")
        self.assertEqual(self.info()["details"], primary["details"])
        for axis in AXES:
            record(self.root, self.spec, self.row("assets/one", axis), human=True)
            decision = self.row("animatic/one", axis, key=row["key"])
            record(self.root, short, decision, human=True, cut="short")
        approved = status()
        self.assertEqual(approved["stages"]["animatic/one"], "APPROVED")
        self.assertEqual(approved["stages"]["assets/one"], "NOT_STARTED")
        self.assertEqual(self.info()["stages"]["assets/one"], "APPROVED")
        self.assertEqual(self.info()["details"]["animatic/one"], primary["details"]["animatic/one"])
        self.assertIsNone(approved["impact"])
        self.assertEqual(approved["head"], self.info()["head"])
        edit.write_text(json.dumps(self.spec))
        with self.assertRaisesRegex(ValueError, "saved edit"):
            record(self.root, short, self.row("assets/one"), cut="short")

    def test_no_bypass(self):
        spec = read(self.root)
        with self.assertRaisesRegex(ValueError, "Production review"):
            stage(self.root, "one", self.root / "missing.blend", self.root / "job")
        with self.assertRaisesRegex(ValueError, "Production review"):
            finish(self.root, dict(spec, purpose="study"), self.root / "jobs", None, self.root / "bad.mp4")
        with self.assertRaisesRegex(ValueError, "gates"):
            review(self.root, spec, snapshot(self.root, spec), "story", self.root / "note.md")
        self.assertFalse((self.root / "job").exists())
        self.assertFalse((self.root / "bad.mp4").exists())

    def test_status_authority_waiver(self):
        current = self.info()
        self.assertEqual(current["stages"]["development"], "NOT_STARTED")
        self.assertEqual(current["stages"]["sound"], "BLOCKED")
        with self.assertRaisesRegex(ValueError, "blocked"):
            record(self.root, self.spec, self.row("sound"))
        record(self.root, self.spec, self.row("development", status="IN_PROGRESS"))
        record(self.root, self.spec, self.row("development"))

        def decide(axis, **options):
            record(self.root, self.spec, self.row("development", axis, **options), human=True)

        with self.assertRaisesRegex(ValueError, "human"):
            record(self.root, self.spec, self.row("development", "technical"))
        for axis, options in [
            ("technical", dict(by="Test Director")),
            ("technical", dict(review=dict(NOTE, severity="HIGH"))),
            ("technical", dict(status="WAIVED")),
            ("creative", dict(status="WAIVED")),
            ("continuity", dict(evidence=["other.md"])),
            ("continuity", dict(review=dict(NOTE, frame=24))),
            ("creative", dict(review={})),
            ("technical", dict(key="old")),
        ]:
            with self.subTest(axis=axis, options=options), self.assertRaises(ValueError):
                decide(axis, **options)
        decide("technical")
        self.assertEqual(self.info()["stages"]["development"], "READY_FOR_REVIEW")
        with self.assertRaises(ValueError):
            decide("technical")
        decide("continuity")
        decide(
            "creative",
            status="WAIVED",
            exception=dict(
                rationale="crossing axis", intent="isolation", continuity="reset wide", risk="confusion"
            ),
        )
        current = self.info()
        self.assertEqual(current["stages"]["development"], "WAIVED")
        self.assertEqual(current["next"], "preproduction")
        with self.assertRaisesRegex(ValueError, "impact"):
            record(self.root, self.spec, self.row("development"))

    def test_revise_and_evidence_drift(self):
        record(self.root, self.spec, self.row("development"))
        record(
            self.root,
            self.spec,
            self.row("development", "technical", status="NEEDS_REVISION", review=dict(NOTE, severity="HIGH")),
            human=True,
        )
        self.assertEqual(self.info()["stages"]["development"], "NEEDS_REVISION")
        self.approve("development")
        (self.root / "note.md").write_text("unexpected revision")
        info = self.info()
        self.assertEqual(info["stages"]["development"], "INVALIDATED")
        with self.assertRaisesRegex(ValueError, "impact"):
            record(self.root, self.spec, self.row("development"))
        record(self.root, self.spec, self.row("development", evidence=["other.md"], impact=info["impact"]))
        row = self.root / "reviews/decisions/00000003.json"
        row.write_text(row.read_text().replace("Fixture Author", "other"))
        with self.assertRaisesRegex(ValueError, "Damaged"):
            self.info()

    def test_selective_change_and_material_gate(self):
        self.approve("development")
        self.approve("preproduction")
        for name in ("one", "two"):
            for phase in ("animatic", "assets", "layout", "animation", "lookdev"):
                self.approve(phase + "/" + name)
        with self.assertRaisesRegex(ValueError, "materials.json"):
            record(self.root, self.spec, self.row("fx/one"))
        self.spec["shots"][0]["acting"] = {"lead": "withhold a smile"}
        self.assertEqual(self.info()["invalidated"], ["animation/one"])
        self.spec["shots"][0].pop("acting")
        self.spec["shots"][0]["camera"] = dict(
            size="wide", angle="eye", move="static", purpose="stage movement", span_m=2, lens_mm=50
        )
        self.assertEqual(set(self.info()["invalidated"]), {"layout/one", "animation/one", "lookdev/one"})
        self.assertEqual(self.info()["stages"]["layout/two"], "APPROVED")
        self.spec["shots"][0].pop("camera")
        self.spec["shots"][1]["grade"] = {"contrast": 1.1}
        self.assertFalse(self.info()["invalidated"])

    def test_direct_programme_audio_needs_the_immutable_source(self):
        from filmkit.records import hashes

        from filmkit.pipeline.requirements import validate_evidence

        (self.root / "approved.wav").write_bytes(b"submitted master")
        (self.root / "other.wav").write_bytes(b"another master")
        spec = dict(self.spec, audio="approved.wav")
        task = dict(stage="sound", shot=None)
        with self.assertRaisesRegex(ValueError, "project audio"):
            validate_evidence(self.root, spec, task, hashes(self.root, ["other.wav"]), {})
        validate_evidence(self.root, spec, task, hashes(self.root, ["approved.wav"]), {})

    def test_provenance(self):
        shot = self.spec["shots"][0]
        shot["inputs"].append("model.glb")
        (self.root / "model.glb").write_bytes(b"probe")
        with self.assertRaisesRegex(ValueError, "Unregistered"):
            registry.inspect(self.root, self.spec)
        with self.assertRaisesRegex(ValueError, "study.*model.glb"):
            registry.inspect(self.root, self.spec, purpose="study")
        shot["assets"] = ["model"]
        model = dict(
            id="model",
            version="1.0",
            author="test",
            source="test geometry",
            credit="test geometry",
            license="own",
            use=["study"],
            files={"model.glb": fingerprint(self.root / "model.glb")},
        )

        def register(*rows):
            self.manifest.write_text(json.dumps(dict(version=1, assets=rows)))

        register(model)
        registry.inspect(self.root, self.spec, purpose="study")
        with self.assertRaisesRegex(ValueError, "not cleared"):
            registry.inspect(self.root, self.spec)
        model["use"].append("production")
        register(model, model)
        with self.assertRaisesRegex(ValueError, "unique"):
            self.info()
        register(dict(model, depends=["model"]))
        with self.assertRaisesRegex(ValueError, "circular"):
            self.info()
        register(model)
        self.assertEqual(registry.inspect(self.root, self.spec)["files"], ["model.glb"])
        (self.root / "model.glb").write_bytes(b"stale")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.info()

    def test_overlay_license_approval_is_independent_of_the_scene(self):
        shot = self.spec["shots"][0]
        asset = self.root / "label.png"
        shot["layers"] = [{"file": "label.png", "type": "image", "x": 0, "y": 0}]
        asset.write_bytes(b"local label")
        with self.assertRaisesRegex(ValueError, "Unregistered"):
            registry.inspect(self.root, self.spec)
        pending = {}
        before = registry.inspect(self.root, self.spec, pending=pending)
        self.assertEqual(list(pending), ["compositing/one"])
        shot["assets"] = ["caption"]
        row = dict(
            id="caption",
            version="1",
            author="test",
            source="lettering",
            license="own",
            credit="test",
            use=["production"],
            files={"label.png": fingerprint(asset)},
        )
        self.manifest.write_text(json.dumps(dict(version=1, assets=[row])))
        after = registry.inspect(self.root, self.spec)
        self.assertEqual(before["shots"], after["shots"])
        self.assertNotEqual(before["overlays"], after["overlays"])
        shot["inputs"].append("label.png")
        self.assertNotEqual(before["shots"], registry.inspect(self.root, self.spec)["shots"])

    def test_simulation(self):
        shot = self.spec["shots"][0]
        config = dict(
            solver="baked rigid",
            version="5.3",
            seed=7,
            start=-3,
            stop=12,
            inputs=["one.py"],
            files=["co.ndjson"],
        )
        (self.root / "co.ndjson").write_text("test values")
        for bad in (dict(start=1), dict(stop=11), dict(seed=False), dict(files=[]), dict(files=["../x"])):
            with self.assertRaises(ValueError):
                simulation.seal(self.root, self.spec, shot, dict(config, **bad), "bad.json")
        simulation.seal(self.root, self.spec, shot, config, "physics.json")
        with self.assertRaises(FileExistsError):
            simulation.seal(self.root, self.spec, shot, config, "physics.json")
        shot["simulation"] = "physics.json"
        simulation.verify(self.root, self.spec, shot)
        with self.assertRaisesRegex(ValueError, "Stale"):
            simulation.verify(self.root, dict(self.spec, fps=30), shot)
        for file in ("one.py", "co.ndjson"):
            path = self.root / file
            before = path.read_bytes()
            path.write_text("different")
            with self.assertRaisesRegex(ValueError, "Stale"):
                snapshot(self.root, self.spec)
            path.write_bytes(before)
        for name in ("../note.md", "./note.md", "assets/../note.md", "C:\\film.blend", "/tmp/evidence"):
            with self.assertRaises(ValueError):
                local(self.root, name)


class SelectedFramesTest(unittest.TestCase):
    def test_copied_package_cannot_substitute_matching_job_with_new_pixels(self):
        from unittest.mock import patch

        from filmkit.pipeline.requirements import before_finish

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for key in ("review", "elsewhere"):
                dest = root / key / "one"
                dest.mkdir(parents=True)
                (dest / "job.json").write_text("same job")
            approved = dict(approval="snapshot", shot="one", sha256=["approved pixels"])
            (root / "pixels.frames.json").write_text(json.dumps(approved))
            evidence = {f: fingerprint(root / f) for f in ["review/one/job.json", "pixels.frames.json"]}
            info = dict(
                head="original",
                details={
                    "delivery": dict(key="original"),
                    "editorial": dict(accepted="edit"),
                    "sound": dict(accepted="sound"),
                    "fx/one": dict(accepted="snapshot"),
                    "render/one": dict(accepted="render", stage="render", shot="one", evidence=evidence),
                },
            )

            def receipt(path):
                return approved if path == root / "review/one" else dict(approved, sha256=["other pixels"])

            spec = dict(purpose="production", shots=[dict(id="one")])
            with (
                patch("filmkit.pipeline.ledger.inspect", return_value=info),
                patch("filmkit.farm.bundle.rendered", side_effect=receipt),
                patch("filmkit.pipeline.requirements._verify_recipe"),
            ):
                self.assertEqual(before_finish(root, spec, root / "review", None), "original")
                with self.assertRaisesRegex(ValueError, "every delivered frame"):
                    before_finish(root, spec, root / "elsewhere", None)
