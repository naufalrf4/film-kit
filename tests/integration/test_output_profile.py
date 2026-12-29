"""Check actual coded tags, decoded audio and targeted review impact, without GPU access."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.media import probe, verify_video
from filmkit.plan import changes, read, snapshot
from filmkit.production import cache

from filmkit import plates, qc
from filmkit.delivery import finish
from filmkit.pipeline.stages import graph


class OutputProfile(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict("os.environ", XDG_CACHE_HOME=str(self.root)))
        (self.root / "assets").mkdir()
        (self.root / "assets/manifest.json").write_text('{"version":1,"assets":[]}')
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc=size=96x72:rate=24",
                "-frames:v",
                "24",
                "-threads:v",
                "1",
                self.root / "raw-%02d.png",
            ],
            check=True,
        )
        plates.ingest(self.root / "raw-01.png", self.root / "input", 24, 24)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=300:duration=1:sample_rate=48000",
                "-ac",
                "2",
                self.root / "tone.wav",
            ],
            check=True,
        )
        self.spec = dict(
            version=1,
            fps=24,
            width=96,
            height=72,
            audio="tone.wav",
            shots=[{"in": 0, "out": 24, "id": "bar", "beat": "Calibration", "plate": "input"}],
        )

    def test_master_profile_and_hard_audio_targets(self):
        untagged = self.root / "v1.mp4"
        finish(self.root, self.spec, self.root, "tone.wav", untagged)
        spec = dict(self.spec, delivery=dict(profile="srgb-h264"))
        tagged = self.root / "v2.mp4"
        finish(self.root, spec, self.root, "tone.wav", tagged)
        verify_video(tagged, spec, True)
        stream = probe(tagged, "-select_streams", "v:0", "-show_streams")["streams"][0]
        self.assertEqual(
            [stream.get(k) for k in ("color_range", "color_space", "color_transfer", "color_primaries")],
            ["tv", "bt709", "iec61966-2-1", "bt709"],
        )
        self.assertEqual(len(list((cache(self.root) / "composite").glob("*/video.mp4"))), 2)
        report = qc.analyze(tagged, spec)
        self.assertTrue(report["technical_ok"], report)
        high = dict(spec, delivery=dict(profile="srgb-h264", target_lufs=-60, peak_db=-50))
        issues = qc.analyze(tagged, high)
        self.assertFalse(issues["technical_ok"])
        self.assertEqual(
            {f["code"] for f in issues["findings"] if f["severity"] == "HIGH"}, {"peak_limit", "loudness"}
        )
        self.assertNotEqual(issues["timebase"], report["timebase"])
        before, after = graph(self.root, spec), graph(self.root, high)
        self.assertEqual(
            [k for k in before if before[k]["inputs"] != after[k]["inputs"]], ["sound", "delivery"]
        )
        delta = changes(snapshot(self.root, high), snapshot(self.root, spec))
        self.assertEqual(delta["composite_shots"], [])
        opt_in = changes(snapshot(self.root, spec), snapshot(self.root, self.spec))
        self.assertEqual(opt_in["composite_shots"], ["bar"])
        self.assertTrue(delta["delivery_changed"])
        self.assertEqual(delta["frames"], 0)

    def test_dont_relabel_an_hdr_frame_in_the_middle_of_a_plate(self):
        # Ingest is independent of the eventual delivery profile.
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=size=96x72:rate=24",
                "-vf",
                "setparams=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc",
                "-frames:v",
                "1",
                "-threads:v",
                "1",
                self.root / "raw-15.png",
            ],
            check=True,
        )
        tagged = probe(self.root / "raw-15.png", "-show_frames")["frames"][0]
        if tagged.get("color_transfer") != "smpte2084":
            # Earlier FFmpeg PNG encoders omit cICP. Exercise the validation boundary separately.
            from filmkit.specification import check_source

            with self.assertRaisesRegex(ValueError, "sRGB"):
                check_source({"color_transfer": "smpte2084"})
            return
        plates.ingest(self.root / "raw-01.png", self.root / "mixed", 24, 24)
        spec = dict(
            self.spec,
            shots=[dict(self.spec["shots"][0], plate="mixed", **{"in": 6, "out": 19})],
            audio=None,
            delivery=dict(profile="srgb-h264"),
        )
        with self.assertRaisesRegex(ValueError, "sRGB.*14"):
            finish(self.root, spec, self.root, None, self.root / "misleading.mp4")
        self.assertFalse((self.root / "misleading.mp4").exists())

    def test_reject_mistagged_stream(self):
        wrong = self.root / "wrong.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=96x72:rate=24:duration=1",
                "-c:v",
                "libx264",
                "-color_trc",
                "smpte2084",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                wrong,
            ],
            check=True,
        )
        spec = dict(self.spec, audio=None, delivery=dict(profile="srgb-h264"))
        with self.assertRaisesRegex(ValueError, "color_transfer"):
            verify_video(wrong, spec, True)
        self.assertFalse(qc.analyze(wrong, spec)["technical_ok"])

    def test_invalid_delivery_config_never_starts_encoding(self):
        for profile in [
            None,
            {},
            {"profile": "hdr"},
            {"profile": "srgb-h264", "peak_db": 1},
            {"profile": "srgb-h264", "target_lufs": True},
            {"profile": "srgb-h264", "mystery": False},
        ]:
            (self.root / "film.json").write_text(json.dumps(dict(self.spec, delivery=profile)))
            with self.subTest(config=profile), self.assertRaisesRegex(ValueError, "delivery"):
                read(self.root)
