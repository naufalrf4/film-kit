"""Changes in dialogue placement affect the speaking face, never every shot."""

import base64
import json
import os
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from filmkit.alignment import segments
from filmkit.articulation import SHAPES, from_alignment, sample, validate
from filmkit.brief import brief
from filmkit.farm.bundle import visual_hash
from filmkit.lips import poses, tracks
from filmkit.plan import changes, fingerprint, read, snapshot
from filmkit.timeline import resolve
from filmkit.voices import generate


def aligned(text):
    return dict(
        alignment=dict(
            characters=list(text),
            character_start_times_seconds=[i / 10 for i in range(len(text))],
            character_end_times_seconds=[(i + 1) / 10 for i in range(len(text))],
        )
    )


class AlignmentTest(unittest.TestCase):
    def test_graphemes_word_fallback_and_phones(self):
        method, marks = from_alignment(aligned("[sighs] Bumi."))
        self.assertEqual(method, "characters")
        self.assertEqual([row[1] for row in marks if row[0] < 750], ["REST", "REST", "REST"])
        self.assertIn("U", [r[1] for r in marks])
        words = dict(words=[dict(text="Pagi", start=0.08, end=0.48), dict(text="Bu", start=0.7, end=0.95)])
        method, marks = from_alignment(words)
        self.assertEqual(method, "words")
        self.assertEqual(sample(marks, 575), SHAPES["REST"])
        words["phones"] = [
            dict(phone=p, start=i / 10, end=(i + 1) / 10)
            for i, p in enumerate(("DH", "EY1", "P", "æ", "s", "sil"))
        ]
        self.assertEqual(segments(words, "en")[0], "phones")
        self.assertEqual([x[0] for x in segments(words, "en")[1]], ["TH", "E", "I", "MBP", "A", "S", "REST"])
        self.assertEqual([x[0] for x in segments(aligned("euy"), "su")[1]], ["EU", "I"])
        self.assertEqual([x[0] for x in segments(aligned("thing"), "en")[1]], ["TH", "I", "K"])
        self.assertEqual(
            segments({"characters": [dict(text="b", start=0.1, end=0.2)]}, "id")[1], [("MBP", 100, 200)]
        )

    def test_normalized_numbers_use_the_spoken_clock(self):
        for raw, spoken, language in (("Pukul 8.", "Pukul delapan.", "id"), ("42", "forty two", "en")):
            data = aligned(raw)
            data["normalized_alignment"] = aligned(spoken)["alignment"]
            self.assertEqual(segments(data, language), segments(aligned(spoken), language))
            data["phones"] = [dict(phone="m", start=0.1, end=0.2)]
            self.assertEqual(segments(data, language), ("phones", [("MBP", 100, 200)]))

    def test_unspoken_digits_do_not_leave_partial_lip_tracks(self):
        for data in (aligned("Pukul 8."), dict(words=[dict(text="8pm", start=0.1, end=0.5)])):
            with self.assertRaisesRegex(ValueError, "numbers"):
                from_alignment(data)
        raw = aligned("[pause 2s] Pagi")
        self.assertEqual(segments(dict(raw, normalized_alignment=None), "id"), segments(raw, "id"))
        self.assertEqual(segments(raw, "id")[1][0], ("MBP", 1100, 1200))

    def test_bounded_coarticulation_and_short_closures(self):
        marks = [[0, "REST"], [120, "A"], [200, "MBP"], [300, "U"], [370, "K"], [500, "REST"]]
        validate(marks)
        self.assertEqual(sample(marks, 186, half_frame=17), SHAPES["MBP"])
        self.assertGreater(sample(marks, 250)[1], SHAPES["U"][1] / 2)
        for ms in range(-5, 570):
            self.assertTrue(all(0 <= x <= 1 for x in sample(marks, ms, intensity=1.4)))
        for bad in ([[2, "I"], [1, "E"]], [[1, "X"]], [[True, "O"]], [], [[-1, "A"]]):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_malformed_or_wrong_units(self):
        for fixture in (
            aligned("[whispers]"),
            aligned("[bad"),
            dict(phones=[dict(phone="???", start=0, end=1)]),
            dict(words=[dict(text="B", start=0.55, end=0.1)]),
            dict(words=[dict(text="B", start=0, end=float("nan"))]),
        ):
            with self.assertRaises(ValueError):
                from_alignment(fixture)

    def test_paid_response_timing_and_recovery_offline(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch("filmkit.takes.shutil.which", return_value="/test/elevenlabs"))
        self.enterContext(
            patch("filmkit.takes.probe", return_value={"streams": [{}], "format": {"duration": 0.7}})
        )
        data = dict(aligned("Pagi"), audio_base64=base64.b64encode(b"voice").decode())

        def run(cmd, stdout, check):
            self.assertIn("convert_with_timestamps", cmd)
            self.assertNotIn("--output", cmd)
            self.assertTrue(check)
            stdout.write(json.dumps(data).encode())

        mock = self.enterContext(patch("filmkit.takes.subprocess.run", side_effect=run))
        take = dict(text="Pagi", voice="ExampleVoice42", model="eleven_v4")
        generate(take, root / "ok.mp3", timing_language="id")
        marker = root / "ok.mp3.mouth.local.json"
        self.assertNotIn("Pagi", marker.read_text())
        self.assertEqual(json.loads(marker.read_text())["take_sha256"], fingerprint(root / "ok.mp3"))
        self.assertFalse((root / "ok.mp3.pending").exists())
        data["alignment"] = None
        with self.assertRaises(RuntimeError):
            generate(take, root / "lost.mp3", timing_language="en")
        self.assertTrue((root / "lost.mp3.pending" / "response.local.json").is_file())
        with self.assertRaises(ValueError):
            generate(take, root / "lost.mp3", timing_language="en")
        self.assertEqual(mock.call_count, 2)


class SpeechEditTest(unittest.TestCase):
    def setUp(self):
        root = self.root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "project"
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=str(root.parent)))
        shutil.copytree("starter", root)
        spec = self.spec = read(root)
        spec.update(fps=25, mix="mix.json")
        self.shot = spec["shots"][1]
        self.shot.update({"in": 14, "out": 59})
        self.shot["speech"] = [dict(role="rani", cue="intro", file="speech.json")]
        self.shot["story"]["vo"] = [dict(id="intro", role="rani", voice="r")]
        with wave.open(str(root / "a.wav"), "wb") as stream:
            stream.setparams((1, 2, 48000, 0, "NONE", ""))
            stream.writeframes(b"\0\0" * 48000)
        self.source = dict(
            take_sha256=fingerprint(root / "a.wav"),
            marks=[[0, "REST"], [200, "MBP"], [320, "A"], [600, "REST"]],
        )
        (root / "speech.json").write_text(json.dumps(self.source))
        self.cue = dict(
            bus="vo",
            id="intro",
            file="a.wav",
            shot="ticket",
            frame=-2,
            offset_ms=-20,
            trim_ms=100,
            length_ms=500,
        )

    def state(self):
        (self.root / "mix.json").write_text(json.dumps(dict(cues=[self.cue])))
        return snapshot(self.root, self.spec, resolve(self.root, self.spec))

    def test_opt_in_contacts_and_legacy_curves(self):
        from filmkit.lips import controls

        self.source["marks"] = [[0, "REST"], [200, "FV"], [280, "TH"], [360, "MBP"], [470, "REST"]]
        (self.root / "speech.json").write_text(json.dumps(self.source))
        self.state()

        def performance():
            return tracks(self.root, self.spec, self.shot)

        original = performance()
        pose = list(poses(original, "rani"))
        self.assertEqual(len(pose[0][1]), 5)
        before = visual_hash(self.root, self.spec, self.shot)
        self.shot["speech"][0]["contacts"] = True
        detailed = performance()
        self.assertNotEqual(before, visual_hash(self.root, self.spec, self.shot))
        self.assertEqual(controls(detailed, "rani")[-2:], ("labiodental", "interdental"))
        active = list(poses(detailed, "rani"))
        self.assertEqual([(f, v[:5]) for f, v in active], pose)
        self.assertEqual([active[i][1][-2:] for i in (0, 2, 4)], [(1, 0), (0, 1), (0, 0)])
        self.assertAlmostEqual(active[1][1][-1], 0.5)
        self.assertEqual(active[-1][1][-2:], (0, 0))
        self.shot["speech"][0]["contacts"] = "false"
        with self.assertRaises(ValueError):
            performance()

    def test_finish_preserves_the_timeline_for_lip_verification(self):
        from filmkit.__main__ import main

        self.state()
        (self.root / "film.json").write_text(json.dumps(self.spec))

        def check(root, spec, jobs, audio, output, *, cut=None):
            self.assertIsNone(cut)
            self.assertFalse(spec.get("audio"))
            self.assertEqual(audio, "master.wav")
            self.assertEqual(
                visual_hash(root, spec, spec["shots"][1]), visual_hash(root, self.spec, self.shot)
            )

        with (
            patch("sys.argv", ["filmkit", "finish", "jobs", "test.mp4"]),
            patch("pathlib.Path.cwd", return_value=self.root),
            patch("filmkit.commands.render", return_value={"master": "master.wav"}),
            patch("filmkit.commands.finish", side_effect=check) as final,
        ):
            main()
        final.assert_called_once()

    def test_cast_direction_and_original_take_follow_one_cue(self):
        from filmkit.plan import digest
        from filmkit.voices import plan

        from filmkit.pipeline.stages import graph
        from filmkit.story import check
        from modules.providers.elevenlabs import speech

        self.spec["voices"] = "casting.local.json"
        line = dict(id="intro", role="rani", text="Besok", emotion="menahan tawa", intent="Meyakinkan")
        script = dict(
            cast={"rani": dict(voice="exampleVoice000", kind="character", style="natural")}, lines=[line]
        )
        cast = self.root / self.spec["voices"]
        cast.write_text(json.dumps(script))
        self.state()
        source = self.root / "a.wav"
        command = speech(plan(script)["intro"], source, "id")
        receipt = source.with_name(source.name + ".local.json")
        record = dict(sha256=fingerprint(source), request=digest(command[:-1]), seconds=1)
        receipt.write_text(json.dumps(record))

        def observe():
            cast.write_text(json.dumps(script))
            return graph(self.root, self.spec)

        before = observe()
        line["intent"] = "Menyembunyikan rasa takut"
        revised = observe()
        self.assertEqual(
            [k for k in before if before[k]["inputs"] != revised[k]["inputs"]], ["animation/ticket", "sound"]
        )
        for changed in (dict(request="old"), dict(sha256="wrong")):
            receipt.write_text(json.dumps(dict(record, **changed)))
            self.assertIn("stale_take", " ".join(observe()["sound"]["requirements"]))
        receipt.write_text(json.dumps(record))
        line["text"] = "Kemarin"
        self.assertIn("stale_take", " ".join(observe()["sound"]["requirements"]))
        report = check(self.root, self.spec)
        self.assertNotIn("exampleVoice000", json.dumps(report))
        self.assertNotIn("Kemarin", json.dumps(report))
        self.assertIn("stale_take", [p["code"] for p in report["issues"]])
        receipt.unlink()
        del self.shot["speech"]
        # An independently recorded actor need not have a provider receipt.
        self.assertNotIn("stale_take", " ".join(observe()["sound"].get("requirements", [])))
        self.shot["story"]["vo"][0]["role"] = "other"
        self.assertIn("cast_role", " ".join(observe()["sound"]["requirements"]))
        del self.spec["mix"]
        self.assertIn("vo_unmeasured", " ".join(observe()["sound"]["requirements"]))

    def test_voice_receipt_reopens_with_declared_private_audio_only(self):
        from filmkit.archive import create, verify
        from filmkit.plan import digest
        from filmkit.template import create as project
        from filmkit.voices import plan

        from filmkit.story import check
        from modules.providers.elevenlabs import speech

        root = self.root.parent / "voice-study"
        project(Path.cwd(), root, study=True)
        sample = root / "audio/line.wav"
        shutil.copyfile(self.root / "a.wav", sample)
        script = "config/voices.example.json"
        role = plan(json.loads((root / script).read_text()))["answer"]
        receipt = dict(request=digest(speech(role, sample, None)[:-1]), sha256=fingerprint(sample))
        (root / "audio/line.wav.local.json").write_text(json.dumps(receipt))
        (root / "audio/unused.wav.local.json").write_text("private")
        (root / "config/audio.json").write_text(
            json.dumps(dict(mix="audio/mix.json", voices=script, audio_assets=["line"]))
        )
        (root / "audio/mix.json").write_text(
            json.dumps(dict(cues=[dict(bus="vo", id="answer", frame=0, file="audio/line.wav")]))
        )
        asset = dict(
            id="line",
            version="1",
            source="test",
            author="test",
            license="fixture",
            credit="fixture",
            use=["study"],
            files={"audio/line.wav": fingerprint(sample)},
        )
        (root / "assets/manifest.json").write_text(json.dumps(dict(version=1, assets=[asset])))
        dest = root.parent / "archive"
        with self.assertRaisesRegex(ValueError, "private"):
            create(root, dest)
        result = create(root, dest, private=True)
        root.rename(root.parent / "offline")
        self.assertEqual(verify(dest, expected=result["seal"]), result)
        self.assertTrue((dest / "audio/line.wav.local.json").is_file())
        self.assertFalse((dest / "audio/unused.wav.local.json").exists())
        self.assertEqual(check(dest, read(dest))["count"], 0)

    def test_trim_jcut_and_gain(self):
        baseline = self.state()
        h = visual_hash(self.root, self.spec, self.shot)
        track = tracks(self.root, self.spec, self.shot)
        animation = dict(poses(track, "rani"))
        self.assertEqual(animation[14], SHAPES["MBP"])
        self.assertEqual(animation[17], SHAPES["A"])
        self.assertEqual(animation[24], SHAPES["REST"])
        self.cue.update(gain_db=-6, pan=0.6)
        diff = changes(self.state(), baseline)
        self.assertEqual(diff["frames"], 0)
        self.assertTrue(diff["audio_changed"])
        self.assertEqual(visual_hash(self.root, self.spec, self.shot), h)
        self.cue["offset_ms"] += 40
        self.assertEqual(changes(self.state(), baseline)["visual_ranges"], [("ticket", 14, 59)])
        self.assertNotEqual(visual_hash(self.root, self.spec, self.shot), h)
        self.shot["speech"][0]["role"] = "different"
        with self.assertRaisesRegex(ValueError, "speaker"):
            self.state()

    def test_duplicate_line_cannot_reassign_the_mouth(self):
        self.spec["shots"][0].setdefault("story", {})["vo"] = [dict(id="intro", role="ani")]
        with self.assertRaisesRegex(ValueError, "Conflicting story roles"):
            self.state()

    def test_reopened_face_is_bound_to_the_exact_portable_scene(self):
        from filmkit.plan import bake_stamps
        from filmkit.records import hashes, put

        from filmkit.pipeline.requirements import validate_evidence

        self.state()
        stamps = bake_stamps(self.root, self.spec, self.shot)
        (self.root / "cast.blend").write_bytes(b"saved")
        scene = fingerprint(self.root / "cast.blend")
        put(
            self.root,
            "cast.materials.json",
            dict(
                scene_sha256=scene,
                first=14,
                last=58,
                frames=45,
                fps=25,
                size=[1080, 1920],
                pixel_aspect=[1, 1],
                coverage="conservative bounds",
                layer="Scene",
                materials={"skin": {"technical": []}},
                objects=[{"materials": ["skin"]}],
                issues=[],
            ),
        )

        def check(index, **override):
            face = dict(
                role="rani",
                mesh="Body",
                rig="actor",
                frames=45,
                active_frames=16,
                neutral_controls={"press_l": 0},
                shot="ticket",
                scene_sha256=scene,
                track=stamps["speech"],
                gap_m=[0.001, 0.009],
                landmarks=[{"pair": [1, 2]}],
                missing=[],
                issues=[],
            )
            name = f"candidate-{index}.face.json"
            put(self.root, name, dict(face, **override))
            evidence = hashes(self.root, ["cast.blend", "cast.materials.json", name])
            validate_evidence(self.root, self.spec, dict(stage="fx", shot="ticket"), evidence, {})

        check(0)
        for i, revised in enumerate(
            [
                dict(scene_sha256="other"),
                dict(expressions="old"),
                dict(active_frames=0),
                dict(issues=[{"code": "expression_mismatch"}]),
                dict(landmarks=[]),
                dict(neutral_controls=None),
                dict(neutral_controls={"press_l": 1}),
            ],
            1,
        ):
            with self.subTest(i=i), self.assertRaises(ValueError):
                check(i, **revised)

        self.source["marks"] = [[0, "REST"], [200, "FV"], [280, "TH"], [360, "MBP"], [470, "REST"]]
        (self.root / "speech.json").write_text(json.dumps(self.source))
        self.shot["speech"][0]["contacts"] = True
        stamps = bake_stamps(self.root, self.spec, self.shot)
        lip = dict(
            channel="labiodental",
            patches=[["Face", "Lip"], ["Teeth", "Front"]],
            max_m=0.001,
            peaks=[dict(frame=14, upper_bound_m=0.0001)],
        )
        tip = dict(
            channel="interdental",
            patches=[["Tongue", "Tip"], ["Teeth", "Front"]],
            max_m=0.0004,
            peaks=[dict(frame=16, upper_bound_m=0.0001)],
        )
        for j, row in enumerate(
            [
                {},
                {"contacts": [lip]},
                {"contacts": [lip, dict(tip, max_m=0.00001)]},
                {"contacts": [lip, dict(tip, peaks=[])]},
                {"contacts": [lip, dict(tip, patches=[])]},
                {"contacts": [lip, dict(tip, peaks=[dict(frame=15, upper_bound_m=0)])]},
            ]
        ):
            with self.subTest(case=row), self.assertRaisesRegex(ValueError, "contact"):
                check(f"bad-contact-{j}", **row)
        check("contact", contacts=[lip, tip])

    def test_declared_markers_and_freshness(self):
        baseline = self.state()
        self.shot["speech"][0]["intensity"] = 0.75
        self.assertEqual(changes(self.state(), baseline)["frames"], 45)
        (self.root / "speech.json").unlink()
        self.assertEqual(brief(self.root, self.spec)["first"], ["speech.json"])
        (self.root / "speech.json").write_text(json.dumps(dict(self.source, take_sha256="wrong")))
        with self.assertRaisesRegex(ValueError, "Take changed"):
            self.state()

    def test_lcut_and_reject_same_mouth_overlap(self):
        self.state()
        other = self.spec["shots"][0]
        other["speech"] = self.shot["speech"].copy()
        values = dict(poses(tracks(self.root, self.spec, other), "rani"))
        self.assertEqual(values[72], SHAPES["REST"])
        self.assertNotEqual(values[74], SHAPES["REST"])
        other["speech"].append(dict(role="rani", cue="double", file="speech.json"))
        (self.root / "mix.json").write_text(json.dumps(dict(cues=[self.cue, dict(self.cue, id="double")])))
        with self.assertRaisesRegex(ValueError, "same mouth"):
            tracks(self.root, self.spec, other)
