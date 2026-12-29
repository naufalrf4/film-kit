import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.qa import audit


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class VisualTest(unittest.TestCase):
    def test_scene_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"
            subprocess.run([sys.executable, "-m", "filmkit", "new", "--study", root], check=True)
            plan = root / "film.json"
            from filmkit.plan import read

            spec = read(root)
            spec.update(width=256, height=384)
            spec["shots"][0]["out"] = 9
            spec["shots"][0]["camera"]["move"] = "push"
            spec["render"]["samples"] = 2
            plan.write_text(json.dumps(spec))

            def run(*args):
                subprocess.run(args, cwd=root, check=True, stdout=subprocess.DEVNULL)

            run(
                "blender",
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).resolve().parents[1] / "helpers/check_scene.py"),
            )
            run(
                "blender",
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                ".filmkit/modules/blender/tools/courtyard.py",
                "--",
                "platform",
                "demo.blend",
            )
            batch = [
                "blender",
                "-b",
                "demo.blend",
                "--python-exit-code",
                "1",
                "-P",
                ".filmkit/modules/blender/tools/batch.py",
                "--",
                "platform",
                "0",
                "2",
                "frames",
            ]
            run(*batch)
            first, second = sorted((root / "frames").rglob("*.png"))
            old = first.stat().st_mtime_ns
            second.write_bytes(b"damaged")
            run(*batch)
            self.assertEqual(first.stat().st_mtime_ns, old)
            self.assertTrue(second.read_bytes().startswith(b"\x89PNG"))
            for stage, extra in [("clay", []), ("lighting", ["--match", "clay"])]:
                run(
                    "blender",
                    "-b",
                    "demo.blend",
                    "--python-exit-code",
                    "1",
                    "-P",
                    ".filmkit/modules/blender/tools/checkpoint.py",
                    "--",
                    "platform",
                    stage,
                    stage,
                    *extra,
                )
            folder = root / "lighting"

            def check():
                return audit(root, folder, root / "clay", moving=True)["warnings"]

            self.assertEqual(check(), [])
            middle = folder / "000004.png"
            shutil.copyfile(folder / "000000.png", middle)
            self.assertIn("repeated", check()[0])
            run(
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=black:s=64x96",
                "-frames:v",
                "1",
                str(middle),
            )
            self.assertIn("exposure", check()[0])
            middle.unlink()
            with self.assertRaises((OSError, subprocess.CalledProcessError)):
                check()
