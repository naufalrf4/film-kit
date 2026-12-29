import json
import random
import tempfile
import unittest
import wave
from pathlib import Path

from filmkit.timeline import RATE, resolve

from filmkit.story import brief, check


def shot(name, length=30, **story):
    return {"id": name, "in": 100, "out": 100 + length, "story": story}


def voice(key, start, stop, anchor=None):
    return dict(id=key, bus="vo", shot=anchor, start=start, length=stop - start)


def codes(data):
    return [row["code"] for row in data["issues"]]


class StoryTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.spec = dict(fps=30, shots=[shot("platform"), shot("ticket")])

    def test_legacy_and_report_limit(self):
        for row in self.spec["shots"]:
            row.pop("story")
        self.assertEqual(check(self.root, self.spec)["count"], 0)
        self.spec["shots"] = [shot(f"s{i}", 1) for i in range(22)]
        result = brief(self.root, self.spec)
        self.assertEqual(result["count"], 22)
        self.assertEqual(len(result["issues"]), 3)
        self.assertEqual(result["frames"], 22)
        self.assertEqual(len(check(self.root, self.spec)["issues"]), 12)

    def test_continuity_and_intentional_changes(self):
        one = dict(focus_out="ticket", direction={"rani": "left"}, identity={"coat": "blue"})
        two = dict(
            transition="match",
            focus_in="shoes",
            direction={"rani": "right"},
            identity={"coat": "red"},
            reveal=25,
            hold=8,
        )
        self.spec["shots"] = [shot("a", **one), shot("b", **two)]
        report = check(self.root, self.spec)
        self.assertCountEqual(
            codes(report), ["short_hold", "direction_flip", "identity_change", "match_focus"]
        )
        self.assertEqual(report["issues"][0]["frame"], 55)
        self.spec["shots"][1]["story"].update(transition="reset", changes={"coat": "time jump"}, hold=5)
        self.assertEqual(check(self.root, self.spec)["count"], 0)

    def test_reveal_and_cast(self):
        self.spec["shots"][0]["story"] = dict(vo=[dict(id="intro", role="rani", voice="cast-a")])
        self.spec["shots"][1]["story"] = dict(
            reveal=6,
            vo=[
                dict(id="late", role="rani", voice="cast-b", after_reveal=True),
                dict(id="reply", role="guard", voice="cast-a"),
            ],
        )
        cues = [
            voice("intro", 0, 1200),
            voice("late", RATE, RATE + 5000),
            voice("reply", RATE + 5000, RATE + 9000),
        ]
        result = check(self.root, self.spec, dict(cues=cues))
        self.assertCountEqual(codes(result), ["voice_change", "vo_before_reveal", "shared_voice"])
        self.assertEqual(result["timing"], "sidecar")
        self.assertNotIn("cast-a", json.dumps(result))

    def test_source_frames_and_nonintegral_sample_boundaries(self):
        self.spec["fps"] = 29
        self.spec["shots"][1]["story"] = dict(reveal=4, vo=[dict(id="line", after_reveal=True)])
        t = round(34 * RATE / 29)
        cue = voice("line", t, t + 4800, "ticket")
        self.assertEqual(check(self.root, self.spec, dict(cues=[cue]))["count"], 0)
        cue["start"] -= 1
        self.assertEqual(codes(check(self.root, self.spec, dict(cues=[cue]))), ["vo_before_reveal"])
        cue["shot"] = "platform"
        self.assertEqual(codes(check(self.root, self.spec, dict(cues=[cue]))), ["vo_wrong_shot"])

    def test_audio_bridge_and_overrun(self):
        self.spec["shots"][0]["story"] = dict(vo=[dict(id="voice")])
        cues = dict(cues=[voice("voice", RATE - 500, RATE + 300, "platform")])
        self.assertEqual(codes(check(self.root, self.spec, cues)), ["vo_overrun"])
        self.spec["shots"][1]["story"] = dict(transition="l-cut")
        self.assertEqual(check(self.root, self.spec, cues)["count"], 0)
        cues["cues"][0]["length"] = 500
        self.assertEqual(codes(check(self.root, self.spec, cues)), ["missing_audio_bridge"])

    def test_relabelled_mix_reopens_only_sound_and_blocks_missing_cue(self):
        from filmkit.plan import snapshot

        from filmkit.pipeline.stages import graph

        media = self.root / "dialogue.wav"
        with wave.open(str(media), "wb") as stream:
            stream.setparams((1, 2, RATE, 0, "NONE", ""))
            stream.writeframes(bytes(RATE // 2))
        (self.root / "assets").mkdir()
        (self.root / "assets/manifest.json").write_text('{"version":1,"assets":[]}')
        (self.root / "block.py").write_text("# blocking")
        for row in self.spec["shots"]:
            row.update(beat="hold", inputs=["block.py"])
        self.spec.update(
            mix="mix.json", version=1, width=96, height=72, render=dict(engine="CYCLES", samples=1, seed=0)
        )
        self.spec["shots"][1]["story"] = dict(vo=[dict(id="jawaban")])

        def observe(name, shot, frame):
            cue = dict(bus="vo", id=name, file=media.name, shot=shot, frame=frame)
            (self.root / "mix.json").write_text(json.dumps(dict(cues=[cue])))
            return snapshot(self.root, self.spec, resolve(self.root, self.spec)), graph(self.root, self.spec)

        state, first = observe("jawaban", "ticket", 0)
        cache, second = observe("jawaban-b", "ticket", 0)
        self.assertEqual(state, cache)
        self.assertEqual([k for k in first if first[k] != second[k]], ["sound"])
        self.assertIn("missing_vo", " ".join(second["sound"]["requirements"]))
        cache, third = observe("jawaban", "platform", 30)
        self.assertEqual(state, cache)
        self.assertNotEqual(first["sound"]["inputs"], third["sound"]["inputs"])
        self.assertIn("vo_wrong_shot", " ".join(third["sound"]["requirements"]))

    def test_mixed_timing_and_named_overlap(self):
        sample = self.root / "vo.wav"
        with wave.open(str(sample), "wb") as stream:
            stream.setparams((1, 2, RATE, 0, "NONE", ""))
            stream.writeframes(bytes(RATE))
        self.spec["mix"] = "mix.json"
        self.spec["shots"][0]["story"] = dict(vo=[dict(id="setup")])
        self.spec["shots"][1]["story"] = dict(transition="j-cut", vo=[dict(id="aside")])
        raw = [
            dict(bus="vo", id="setup", file=sample.name, shot="platform", frame=15),
            dict(bus="vo", id="aside", file=sample.name, shot="ticket", frame=0, offset_ms=-80),
        ]
        (self.root / "mix.json").write_text(json.dumps(dict(cues=raw)))
        measured = resolve(self.root, self.spec)
        result = check(self.root, self.spec)
        self.assertEqual(result, check(self.root, self.spec, measured))
        self.assertEqual(codes(result), ["vo_overlap"])
        self.assertEqual(result["issues"][0]["ms"], 80)
        self.spec["shots"][1]["story"]["vo"][0]["overlap_with"] = ["setup"]
        self.assertEqual(check(self.root, self.spec, measured)["count"], 0)

    def test_all_overlaps_match_brute_force(self):
        rng = random.Random(17)
        spans = [sorted(rng.sample(range(10000), 2)) for _ in range(40)]
        cues = [voice(f"v{i}", a, b) for i, (a, b) in enumerate(spans)]
        expected = sum(max(a, c) < min(b, d) for i, (a, b) in enumerate(spans) for c, d in spans[:i])
        self.assertEqual(check(self.root, self.spec, dict(cues=cues))["count"], expected)

    def test_missing_and_invalid_cues(self):
        self.spec["shots"][0]["story"] = dict(vo=[dict(id="opening")])
        self.assertEqual(codes(check(self.root, self.spec)), ["vo_unmeasured"])
        self.assertEqual(codes(check(self.root, self.spec, dict(cues=[]))), ["missing_vo"])
        with self.assertRaises(ValueError):
            check(self.root, self.spec, dict(cues=[voice("a", 0, 5)] * 2))
        with self.assertRaises(ValueError):
            check(self.root, self.spec, dict(cues=[voice("a", 0, 3 * RATE)]))
        self.spec["shots"][0]["story"]["vo"][0]["after_reveal"] = True
        with self.assertRaises(ValueError):
            check(self.root, self.spec)
