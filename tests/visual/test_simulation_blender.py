"""Repeat a real Bullet solve in isolated processes, then challenge its receipts and Blender keys."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT))
from filmkit.plan import bake_stamps, read
from filmkit.records import put
from filmkit.simulation import seal, verify


def probe():
    import bpy

    from modules.blender.rendering.quality import verify_bake
    from modules.blender.simulation.rigid import audit, bind

    check = unittest.TestCase()
    root = Path(bpy.data.filepath).parent
    spec = read(root)
    shot = spec["shots"][0]
    scene = bpy.context.scene
    check.assertIsNone(scene.rigidbody_world)
    check.assertFalse(any(obj.rigid_body for obj in scene.objects))
    check.assertFalse(bpy.utils.blend_paths(absolute=True, packed=False))
    expected = bake_stamps(root, spec, shot)
    verify_bake(scene, expected)
    check.assertRaises(ValueError, verify_bake, scene, dict(simulation="stale"))
    scene.frame_set(8, subframe=0.375)
    check.assertEqual(audit(scene, root, spec, shot), dict(frames=36, bodies=1, start=-4, stop=32))
    check.assertEqual((scene.frame_current, scene.frame_subframe), (8, 0.375))
    check.assertRaises(ValueError, bind, scene, root, spec, shot)

    # A valid file receipt cannot by itself prove that a dynamic track is complete.
    short = json.loads((root / "poses.json").read_text())
    short["bodies"]["Die"]["poses"].pop()
    config = short["source"]["config"]
    config["files"] = ["short.json"]
    put(root, "short.json", short)
    other = dict(shot, simulation="short-receipt.json")
    seal(root, spec, other, config, other["simulation"])
    verify(root, spec, other)
    check.assertRaisesRegex(ValueError, "Incomplete rigid track", audit, scene, root, spec, other)

    table = scene.objects["Slate"]
    table.location.z += 0.15
    bpy.context.view_layer.update()
    check.assertRaisesRegex(ValueError, "transform mismatch", audit, scene, root, spec, shot)
    table.location.z -= 0.15
    bpy.context.view_layer.update()
    die = scene.objects["Die"]
    curve = die.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]
    curve.keyframe_points[2].interpolation = "CONSTANT"
    check.assertRaisesRegex(ValueError, "linear transform", audit, scene, root, spec, shot)
    curve.keyframe_points[2].interpolation = "LINEAR"
    before = die.data.vertices[0].co.copy()
    die.data.vertices[0].co.x += 0.02
    check.assertRaisesRegex(ValueError, "changed rigid mesh", audit, scene, root, spec, shot)
    die.data.vertices[0].co = before
    audit(scene, root, spec, shot)
    scene.frame_set(-3)
    die.location.z += 0.04
    die.keyframe_insert("location", index=2, frame=-3)
    check.assertRaisesRegex(ValueError, "transform mismatch", audit, scene, root, spec, shot)
    print("RIGID AUDIT OK")


def blender(*args):
    result = subprocess.run(
        [
            "blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            "2",
            "--python-exit-code",
            "1",
            *args,
        ],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=90,
    )
    if result.returncode:
        raise AssertionError(result.stdout[-2500:])
    return result.stdout


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class RigidPlaybackTest(unittest.TestCase):
    def test_repeat_scrub_and_reject_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (Path(tmp) / name for name in ("a", "b"))
            for output in (a, b):
                result = blender("-P", KIT / "benchmarks/simulation/build.py", "--", output)
                self.assertIn("RIGID BOUND", result)
            for name in ("setup.json", "poses.json", "simulation.json"):
                self.assertEqual((a / name).read_bytes(), (b / name).read_bytes(), name)
            samples = json.loads((a / "poses.json").read_text())["bodies"]["Die"]["poses"]
            heights = [pose[2] for pose in samples]
            self.assertEqual(len(samples), 36)
            self.assertTrue(all(heights[i] > heights[i + 1] for i in range(8)))
            self.assertGreater(heights[14], heights[10])
            self.assertNotEqual(samples[0][3:], samples[-1][3:])
            self.assertAlmostEqual(heights[-1], 0.14, delta=0.002)
            result = blender(
                a / "cast.blend",
                "-P",
                KIT / "modules/blender/tools/preflight.py",
                "-P",
                Path(__file__).resolve(),
            )
            self.assertIn("RIGID AUDIT OK", result)
            for root, name in ((a, "setup.json"), (b, "poses.json")):
                spec = read(root)
                shot = spec["shots"][0]
                verify(root, spec, shot)
                path = root / name
                path.write_bytes(path.read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "Stale simulation"):
                    bake_stamps(root, spec, shot)


if __name__ == "__main__":
    probe()
