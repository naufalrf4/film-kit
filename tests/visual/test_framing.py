"""Check an evaluated parent, deliberate edge excursion, depth and frame restoration."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def fixture():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.tools.framing import audit

    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    cam = scene.camera
    cam.location = (0, 0, 10)
    cam.rotation_euler = (0, 0, 0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 10
    cube = scene.objects["Cube"]
    parent = bpy.data.objects.new("Rig", None)
    scene.collection.objects.link(parent)
    cube.parent = parent
    cube.scale = (0.5, 0.5, 0.5)
    for i, loc in enumerate(((0, 0, 0), (0, 3.1, 0), (0, 0, 0), (4, 0, 0), (0, 0, 12))):
        parent.location = loc
        parent.keyframe_insert("location", frame=i)
    scene.frame_set(8, subframe=0.375)
    result = audit(scene, ["Rig"], 0, 5, ["3:4", "1:1"])
    issues = result["subjects"]["Rig"]["issues"]
    assert issues["native"] == dict(first=3, last=3, count=1), issues
    assert issues["depth"]["first"] == 4
    assert issues["1:1"] == dict(first=1, last=3, count=2)
    assert issues["3:4"]["count"] == 1
    assert (scene.frame_current, scene.frame_subframe) == (8, 0.375)
    cam.data.type = "PERSP"
    assert not audit(scene, ["Cube"], 0, 1)["subjects"]["Cube"]["issues"]
    case = unittest.TestCase()
    case.assertRaises(ValueError, audit, scene, ["Cube"], 0, 1, ["0:1"])
    case.assertRaises(ValueError, audit, scene, ["unknown"], 0, 1)
    case.assertRaises(ValueError, audit, scene, ["Cube"], 0, 1, margin=0.5)


class FramingTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_crop_and_camera(self):
        result = subprocess.run(
            [
                "blender",
                "-b",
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
