import subprocess
import tempfile
import unittest
from pathlib import Path

from filmkit.media import probe, verify_video


class MediaTimingTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.spec = dict(width=96, height=64, fps=12, shots=[{"in": 0, "out": 12}])

    def encode(self, name, *options):
        clip = self.root / name
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=96x64:r=12:d=1",
                *options,
                "-c:v",
                "libx264",
                clip,
            ],
            check=True,
        )
        return clip

    def test_average_fps_can_hide_an_uneven_frame(self):
        clip = self.encode(
            "irregular.mp4",
            "-vf",
            "settb=expr=1/120,setpts='N*10+if(eq(N,5),6,0)'",
            "-fps_mode",
            "passthrough",
            "-enc_time_base",
            "1:120",
            "-bf",
            "0",
        )
        stream = probe(clip, "-show_streams")["streams"][0]
        self.assertEqual(stream["avg_frame_rate"], "12/1")
        for final in (True, False):
            with self.assertRaisesRegex(ValueError, "cadence"):
                verify_video(clip, self.spec, final)

    def test_equal_duration_can_hide_late_audio(self):
        spec = dict(self.spec, audio="voice.wav")
        clip = self.encode(
            "late.mp4", "-itsoffset", "0.3", "-f", "lavfi", "-i", "anullsrc=r=48000:d=1", "-c:a", "aac"
        )
        with self.assertRaisesRegex(ValueError, "offset"):
            verify_video(clip, spec, True)

    def test_rounding_to_millisecond_timestamps_is_allowed(self):
        clip = self.encode("rounded.mp4", "-video_track_timescale", "1000")
        verify_video(clip, self.spec, True)
