"""Small production handoffs use real files and synthetic decisions but no media tools."""

import json
import tempfile
import unittest
from pathlib import Path

from filmkit.brief import brief, describe
from filmkit.plan import fingerprint, read

from filmkit import registry, template
from filmkit.pipeline import ledger
from filmkit.pipeline.submission import submit

KIT = Path(__file__).resolve().parents[2]


class CreatorTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "film"
        template.create(KIT, self.root)
        self.spec = read(self.root)

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value), encoding="utf-8")

    def test_solo_handoff_exposes_current_action_and_no_auto_approval(self):
        root, spec = self.root, self.spec
        self.assertIn("setup --creator", brief(root, spec)["guide"])
        with self.assertRaisesRegex(ValueError, "creator"):
            ledger.setup(root, technical="one", director="two", qc="three", producer="four")
        ledger.setup(root, creator="Fixture")
        self.assertIn("submit story", brief(root, spec)["guide"])
        row = submit(root, spec, "story")
        info = brief(root, spec)
        self.assertEqual(info["human_review"], ["story"])
        self.assertIn("human", info["guide"])
        with self.assertRaises(ValueError):
            ledger.record(root, spec, row, human=True)
        row.update(
            status="APPROVED",
            reason="Temporary fixture",
            review=dict(
                frame=0, severity="OK", cause="Sample script", impact="Proof", recommendation="Retain"
            ),
        )
        ledger.record(root, spec, row, human=True)
        info = brief(root, spec)
        self.assertEqual(info["human_review"], [])
        self.assertIn("status preview", info["guide"])
        self.assertIn("proxy", describe(info, spec))
        self.assertIn("silent=true", describe(info, spec))
        self.assertEqual(info["stages"]["delivery"], "BLOCKED")
        (root / "story/script.md").write_text("Changed premise")
        self.assertEqual(brief(root, spec)["stages"]["story"], "INVALIDATED")
        with self.assertRaisesRegex(ValueError, "impact"):
            submit(root, spec, "story")
        self.assertEqual(ledger.inspect(root, spec)["count"], 2)

    def test_proxy_rights_bind_preview_but_do_not_change_blender_inputs(self):
        root, spec = self.root, self.spec
        shot = spec["shots"][0]
        proxy = shot["proxy"] = "shots/platform/blocking.png"
        (root / proxy).write_bytes(b"one")
        self.assertIn(proxy, registry.references(root, spec, shot))
        with self.assertRaisesRegex(ValueError, "Unregistered media"):
            registry.inspect(root, spec)

        def status():
            return ledger.inspect(root, spec)["details"]["preview"]

        self.assertIn("blocking.png", " ".join(status()["requirements"]))
        shot["assets"] = ["proxy"]

        def register():
            asset = dict(
                id="proxy",
                author="Tester",
                source="Generated fixture",
                license="Fixture",
                credit="Unit test",
                version="1",
                use=["production"],
                files={proxy: fingerprint(root / proxy)},
            )
            self.write("assets/manifest.json", dict(version=1, assets=[asset]))
            return status()

        before = register()
        self.assertNotIn("blocking.png", " ".join(before["requirements"]))
        (root / proxy).write_bytes(b"two")
        with self.assertRaisesRegex(ValueError, "checksum"):
            status()
        after = register()
        self.assertNotEqual(before["key"], after["key"])
        self.assertEqual(before["shots"], after["shots"])

    def test_history_does_not_transfer_to_a_different_crew_or_quick(self):
        ledger.setup(self.root, creator="Test Person")
        submit(self.root, self.spec, "story")
        marker = ".filmkit/project.json"
        for mode in ("studio", "quick"):
            purpose = "study" if mode == "quick" else "production"
            config = dict(mode=mode, purpose=purpose)
            self.write("film.json", dict(self.spec, **config))
            self.write(marker, dict(version=1, **config))
            with self.assertRaisesRegex(ValueError, "mode"):
                ledger.inspect(self.root, read(self.root))

    def test_quick_never_accepts_a_production_reviewer(self):
        root = self.root.parent / "quick"
        template.create(KIT, root, study=True)
        with self.assertRaisesRegex(ValueError, "Quick"):
            ledger.setup(root, creator="Fixture")
        self.assertFalse((root / "reviews/authority.json").exists())
        status = brief(root, read(root))
        self.assertEqual(status["mode"], "quick")
        self.assertEqual(status["human_review"], [])
