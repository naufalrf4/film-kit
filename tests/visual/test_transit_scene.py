"""Exercise actual train geometry and reject a floating or slipping tread without GIS downloads."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def fixture():
    import bpy

    kit = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(kit / "examples/transit"), str(kit / "examples/product"), str(kit)]
    from contact import audit
    from station import platform
    from vehicle import arrive, build

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 47
    scene.render.fps = 24
    base = bpy.data.materials.new("Neutral")
    platform(-20, 40, [0, 12, 24], base, base)
    font = bpy.data.curves.new("Fixture", "FONT").font
    car = build(font)
    arrive(car, 24, 41)
    root = bpy.data.objects.new("Map", None)
    for obj in list(scene.objects):
        if obj.parent is None:
            obj.parent = root
    scene.collection.objects.link(root)
    root.location = (36, -28, 14.6)
    root.rotation_euler.z = -0.014
    scene.frame_set(8, subframe=0.25)
    proof = audit(scene)
    case = unittest.TestCase()
    case.assertEqual((scene.frame_current, scene.frame_subframe), (8, 0.25))
    case.assertEqual(proof["stopped_at"], 41)
    case.assertLess(proof["max_slip_m"], 0.0001)
    wheel = scene.objects["Tread"]
    wheel.location.z += 0.01
    case.assertRaises(ValueError, audit, scene)
    wheel.location.z -= 0.01
    wheel["rolling_radius"] = 0.38
    wheel.location.z = 0.38
    case.assertRaises(ValueError, audit, scene)
    case.assertEqual((scene.frame_current, scene.frame_subframe), (8, 0.25))


class TransitSceneTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_railcar(self):
        result = subprocess.run(
            [
                "blender",
                "-b",
                "-t",
                "1",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                __file__,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    fixture()
