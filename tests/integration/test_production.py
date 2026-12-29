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

from filmkit.media import probe
from filmkit.mix import render
from filmkit.plan import changes, read, snapshot
from filmkit.production import STAGES, cache, review
from filmkit.specification import COLOR_FILTER
from filmkit.timeline import RATE, resolve, step_ms


class ProductionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "episode"
        self.enterContext(patch.dict(os.environ, XDG_CACHE_HOME=temp.name))
        subprocess.run([sys.executable, "-m", "filmkit", "new", "--study", self.root], check=True)
        self.spec = read(self.root)
        self.spec.update(mix="mix.json", width=540, height=960)
        self.cues = [dict(bus=bus, file=f"{bus}.wav", frame=0) for bus in ("vo", "music", "sfx", "ambience")]
        self.cues[0].update(shot="ticket", offset_ms=-80, fade_out_ms=10)
        for cue in self.cues:
            self.sound(cue["file"], 5000)
        self.save()

    def sound(self, name, value):
        with wave.open(str(self.root / name), "wb") as out:
            out.setparams((1, 2, RATE, 0, "NONE", ""))
            out.writeframes(value.to_bytes(2, "little") * RATE)

    def save(self):
        (self.root / "film.json").write_text(json.dumps(self.spec))
        (self.root / "mix.json").write_text(json.dumps({"cues": self.cues}))
        return resolve(self.root, self.spec)

    def cli(self, *args):
        return subprocess.check_output([sys.executable, "-m", "filmkit", *args], cwd=self.root)

    def master_bytes(self, path):
        # Python 3.11 wave cannot decode FFmpeg's WAVE_FORMAT_EXTENSIBLE header.
        stream = probe(path, "-select_streams", "a:0", "-show_streams")["streams"][0]
        self.assertEqual(
            (stream["codec_name"], stream["sample_rate"], stream["channels"]), ("pcm_s24le", str(RATE), 2)
        )
        data = subprocess.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-i",
                path,
                "-map",
                "0:a:0",
                "-c:a",
                "copy",
                "-f",
                "s24le",
                "-",
            ]
        )
        self.assertEqual(len(data), 4 * RATE * 6)
        return data

    def test_step_lengths(self):
        source = self.root / "sfx.wav"
        self.assertEqual(step_ms(source), 1000)
        for name, channels, rate, codec in (
            ("step", 1, RATE, "pcm_s24le"),
            ("stereo", 2, RATE, "pcm_s24le"),
            ("wrong-rate", 1, 44100, "pcm_s16le"),
            ("float", 1, RATE, "pcm_f32le"),
            ("float-stereo", 2, RATE, "pcm_f32le"),
            ("companded", 1, RATE, "pcm_mulaw"),
        ):
            path = self.root / (name + ".wav")
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    source,
                    "-af",
                    "atrim=end_sample=17327",
                    "-ar",
                    str(rate),
                    "-ac",
                    str(channels),
                    "-c:a",
                    codec,
                    path,
                ],
                check=True,
            )
            if name in ("step", "float"):
                self.assertEqual(step_ms(path), 360)
            else:
                with self.assertRaisesRegex(ValueError, "mono PCM"):
                    step_ms(path)

    def test_calibrated_foley_round_trip(self):
        from examples.showcase import audio

        (self.root / "takes").mkdir(exist_ok=True)
        cue = dict(bus="sfx", file="sfx.wav", frame=0, length_ms=360, trim_ms=20)
        (self.root / "product.json").write_text(json.dumps(dict(gain_db=-3, cues=[cue])))
        (calibrated,) = audio(self.root, self.root, "product")
        self.assertEqual(step_ms(self.root / calibrated["file"]), cue["length_ms"])

    def test_voice_and_foley_balance(self):
        self.cues = [self.cues[2]]
        original = self.save()
        self.cues[0]["pan"] = 0
        self.assertEqual(original, self.save())
        for angle, muted in ((1, 0), (-1, 1)):
            self.cues[0]["pan"] = angle
            timeline = self.save()
            master = render(cache(self.root), timeline)["master"]
            offset = (RATE // 2) * 6
            frame = self.master_bytes(master)[offset : offset + 6]
            peak = [int.from_bytes(frame[i : i + 3], "little", signed=True) for i in (0, 3)]
            self.assertEqual(peak[muted], 0)
            self.assertGreater(peak[1 - muted], 0)
        for value in (-1.01, True, float("nan"), "L"):
            self.cues[0]["pan"] = value
            with self.assertRaises(ValueError):
                self.save()

    def test_moved_project_keeps_audio_snapshot(self):
        baseline = snapshot(self.root, self.spec, self.save())
        moved = shutil.copytree(self.root, self.root.with_name("relocated"))
        mix = resolve(moved, self.spec)
        self.assertEqual(Path(mix["cues"][0]["path"]).parent, moved)
        self.assertEqual(snapshot(moved, self.spec, mix), baseline)
        original = render(cache(self.root), self.save())
        self.assertEqual(render(cache(self.root), mix), original)
        mix["cues"][0]["start"] += 1
        self.assertTrue(changes(snapshot(moved, self.spec, mix), baseline)["audio_changed"])

    def test_resume(self):
        before = snapshot(self.root, self.spec, self.save())
        files = {k: Path(p) for k, p in json.loads(self.cli("mix")).items()}
        self.assertEqual(len(files), 5)
        data = self.master_bytes(files["master"])
        offset = round(2.42 * RATE) * 6
        self.assertEqual(data[offset - 6 : offset], bytes(6))
        self.assertNotEqual(data[offset : offset + 6], bytes(6))
        old_time = files["music"].stat().st_mtime_ns
        files["master"].write_bytes(b"broken")
        self.assertEqual(json.loads(self.cli("mix"))["master"], str(files["master"]))
        self.assertGreater(files["master"].stat().st_size, RATE)
        self.sound("vo.wav", 6000)
        current = render(cache(self.root), self.save())
        self.assertNotEqual(current["vo"], files["vo"])
        expected = current["vo"].read_bytes()
        for name in ("audio.wav", "sha256"):
            shutil.copyfile(files["vo"].with_name(name), current["vo"].with_name(name))
        fixed = render(cache(self.root), self.save())
        self.assertEqual(fixed["vo"].read_bytes(), expected)
        self.assertEqual(current["music"], files["music"])
        self.assertEqual(current["music"].stat().st_mtime_ns, old_time)
        delta = changes(snapshot(self.root, self.spec, self.save()), before)
        self.assertEqual(delta["frames"], 0)
        self.assertTrue(delta["audio_changed"])

    def test_ducking(self):
        self.cues[0].update(shot="platform", offset_ms=0)
        self.cues = self.cues[:2]
        timeline = self.save()

        def sample(duck):
            master = render(cache(self.root), dict(timeline, duck=duck))["master"]
            offset = (RATE // 2) * 6
            return int.from_bytes(self.master_bytes(master)[offset : offset + 3], "little", signed=True)

        self.assertLess(sample(True), sample(False))

    def test_boundaries(self):
        self.spec["shots"].reverse()
        with self.assertRaises(ValueError):
            self.save()
        self.cues[0]["offset_ms"] = 0
        self.assertEqual(self.save()["cues"][0]["start"], 0)
        for patch_values in (
            {"frame": 100},
            {"gain_db": float("nan")},
            {"trim_ms": 1500},
            {"fade_in_ms": 995},
            {"bus": "bad"},
        ):
            saved = self.cues[0].copy()
            self.cues[0].update(patch_values)
            with self.assertRaises(ValueError):
                self.save()
            self.cues[0] = saved

    def test_cut_handoff_and_review_follow_selected_inputs(self):
        spec = dict(self.spec, mix=None)
        spec["shots"][0].update(beat="Kosong di peron.", out=60)
        folder = self.root / "cuts"
        folder.mkdir(exist_ok=True)
        cut = folder / "singkat.json"
        cut.write_text(json.dumps(spec))
        args = ("--cut", "singkat")
        handoff = json.loads(self.cli("brief", *args))
        self.assertEqual((handoff["cut"], handoff["frames"], handoff["next"]), ("singkat", 105, "story"))
        status = json.loads(self.cli("review", "story", "story/notes.md", *args))
        self.assertEqual(status["cut"], "singkat")
        self.assertEqual(status["next"], "audio")
        self.assertEqual(json.loads(self.cli("status", *args)), status)
        self.assertEqual(json.loads(self.cli("brief", *args))["next"], "audio")
        self.assertEqual(json.loads(self.cli("status"))["next"], "story")
        spec["shots"][0]["proxy"] = "missing.jpg"
        cut.write_text(json.dumps(spec))
        self.assertEqual(json.loads(self.cli("brief", *args))["first"], ["missing.jpg"])
        self.assertEqual(json.loads(self.cli("brief"))["frames"], 120)

    def test_review(self):
        state = snapshot(self.root, self.spec, self.save())
        evidence = self.root / "test.mp4"
        self.cli("preview", str(evidence))
        with self.assertRaises(ValueError):
            review(self.root, self.spec, state, "audio", evidence)
        for stage in STAGES[:-1]:
            review(self.root, self.spec, state, stage, evidence)
        with self.assertRaisesRegex(ValueError, "Animatic"):
            review(self.root, self.spec, state, "delivery", evidence)
        final = self.root / "fixture.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=s=540x960:r=30:d=4",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo:d=4",
                "-vf",
                COLOR_FILTER,
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                final,
            ],
            check=True,
        )
        review(self.root, self.spec, state, "delivery", final)
        self.assertIsNone(json.loads(self.cli("status"))["next"])
        self.sound("vo.wav", 4000)
        result = json.loads(self.cli("status"))
        self.assertEqual(result["next"], "audio")
        self.assertEqual(result["stages"]["render"], "reviewed")
        evidence.unlink()
        self.assertEqual(json.loads(self.cli("status"))["next"], "story")
