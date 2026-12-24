"""Brief, review scope and casting must agree while private identifiers stay local."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.brief import brief, describe
from filmkit.farm.bundle import visual_hash
from filmkit.plan import changes, read, snapshot
from filmkit.production import signatures
from filmkit.voices import plan


class DirectionTest(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=temp))
        self.root = Path(temp) / "film"
        shutil.copytree("starter", self.root)
        self.spec = read(self.root)
        self.script = json.loads((self.root / "config/voices.example.json").read_text())
        self.shot = self.spec["shots"][0]

    def test_handoff_formats_and_cut_inheritance(self):
        (self.root / "cuts").mkdir()
        spec = dict(self.spec, voices="voices.local.json")
        (self.root / "film.json").write_text(json.dumps(spec))
        self.spec.pop("direction")
        (self.root / "cuts" / "short.json").write_text(json.dumps(self.spec))
        short = read(self.root, "short")
        self.assertEqual(short, spec)
        result = brief(self.root, short)
        self.assertEqual(result["next"], "inputs")
        self.assertIn("voices.local.json", describe(result, short))
        (self.root / spec["voices"]).write_text(json.dumps(self.script))
        result = brief(self.root, short)
        summary = describe(result, short)
        self.assertIn("0.00–2.50", summary)
        self.assertIn("32 mm", summary)
        self.assertIn("character/natural", summary)
        self.assertNotIn("PLACEHOLDER", summary + json.dumps(result))
        self.assertNotIn(self.script["lines"][0]["text"], summary + json.dumps(result))

    def test_camera_and_review_scope(self):
        before = snapshot(self.root, self.spec)
        signatures_before = signatures(self.root, read(self.root), before)
        staged = visual_hash(self.root, self.spec, self.shot)
        self.shot["camera"]["purpose"] = "Hold focus on the carriage"
        self.shot["acting"]["rani"] = "Stop"
        now = snapshot(self.root, self.spec)
        self.assertEqual(now, before)
        current = signatures(self.root, self.spec, now)
        self.assertNotEqual(current["motion"], signatures_before["motion"])
        self.assertNotEqual(current["story"], signatures_before["story"])
        self.assertEqual(current["audio"], signatures_before["audio"])
        self.assertEqual(staged, visual_hash(self.root, self.spec, self.shot))
        self.shot["camera"]["lens_mm"] = 55
        self.assertEqual(changes(snapshot(self.root, self.spec), now)["visual_ranges"], [("platform", 0, 75)])
        self.assertNotEqual(staged, visual_hash(self.root, self.spec, self.shot))

    def test_blocked_and_invalidated_are_not_finished(self):
        result = brief(self.root, dict(self.spec, purpose="production"))
        self.assertFalse(result["configured"])
        self.assertIn("docs/workflow/stages.md", describe(result, self.spec))
        blocked = dict(next=None, impact=None, stages={"sound": "BLOCKED"})
        with patch("filmkit.brief.review", return_value=blocked):
            self.assertIn("blocked", brief(self.root, self.spec)["guide"])
            blocked.update(next="sound", impact="needs-review")
            self.assertEqual(brief(self.root, self.spec)["guide"], "python -m filmkit.gates impact")

    def test_bad_camera_and_brief(self):
        for field, value in (
            ("lens_mm", True),
            ("span_m", 0),
            ("angle", "random"),
            ("purpose", ""),
            ("roll", float("nan")),
            ("unmatched", 0),
        ):
            camera = dict(self.shot["camera"], **{field: value})
            (self.root / "film.json").write_text(
                json.dumps(dict(self.spec, shots=[dict(self.shot, camera=camera)]))
            )
            with self.assertRaises(ValueError):
                read(self.root)
        for data in (None, {"look": ""}, {"rent_gpu": True}):
            (self.root / "film.json").write_text(json.dumps(dict(self.spec, direction=data)))
            with self.assertRaises(ValueError):
                read(self.root)

    def test_role_and_acting_policy(self):
        takes = plan(self.script)
        self.assertEqual(takes["answer"]["text"], self.script["lines"][2]["text"])
        self.assertNotIn("emotion", takes["answer"])
        self.script["cast"]["attendant"]["style"] = "distinctive"
        with self.assertRaisesRegex(ValueError, "natural"):
            plan(self.script)
        self.script["cast"]["attendant"]["style"] = "natural"
        self.script["lines"][1]["intent"] = " "
        with self.assertRaisesRegex(ValueError, "intent"):
            plan(self.script)
        old = dict(cast={"dini": "exampleID"}, lines=[dict(id="reply", role="dini", text="Ayo.")])
        self.assertEqual(plan(old)["reply"]["voice"], "exampleID")
