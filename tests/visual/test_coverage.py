"""Exercise the gate, orientation and focus with Blender's evaluated projection."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from filmkit.direction import ELEVATIONS, MOVES, camera_parameters
    from filmkit.plan import digest

    from modules.blender.cameras.camera import coverage

    scene = bpy.context.scene
    target = Vector((4, 2, 1.6))
    shot = {"id": "close", "in": 11, "out": 25}
    config = {"size": "close", "lens_mm": 85, "azimuth": 177, "purpose": "notice the eyes", "span_m": 0.52}
    for width, height in [(1080, 1920), (1920, 1080), (500, 500)]:
        scene.render.resolution_x, scene.render.resolution_y = width, height
        for angle in ELEVATIONS:
            shot["camera"] = dict(config, angle=angle, move="static", roll=2)
            cam = coverage(shot, target)
            scene.frame_set(11)
            assert cam["filmkit_camera"] == digest(camera_parameters(shot["camera"]))
            top = target + cam.matrix_world.to_quaternion() @ Vector((0, 0.26, 0))
            x, y, z = world_to_camera_view(scene, cam, top)
            assert abs(x - 0.5) < 0.0001 and abs(y - 1) < 0.0001 and z > 0, (x, y, z)
            if angle == "overhead":
                assert (cam.location.xy - target.xy).length < 1e-5

    def path(frame):
        return target + Vector(((frame - 11) * 0.06, 0, 0))

    for move in MOVES:
        shot["camera"] = dict(config, angle="eye", move=move)
        if move == "custom":
            unittest.TestCase().assertRaises(ValueError, coverage, shot, target)
            continue
        cam = coverage(shot, path if move == "follow" else target, f_stop=2.8)
        distances = []
        prior = None
        for frame in range(11, 25):
            scene.frame_set(frame)
            aim = path(frame) if move == "follow" else target
            x, y, z = world_to_camera_view(scene, cam, aim)
            assert abs(x - 0.5) < 0.0001 and abs(y - 0.5) < 0.0001 and z > 0, (move, x, y, z)
            assert abs(z - cam.data.dof.focus_distance) < 0.0001
            if prior is not None:
                assert prior.dot(cam.rotation_quaternion) > 0.99, (move, frame)
            prior = cam.rotation_quaternion.copy()
            distances.append(z)
        if move in ("push", "pull"):
            assert (distances[-1] < distances[0]) == (move == "push")
        else:
            assert max(distances) - min(distances) < 0.0001
    print("COVERAGE OK")


class CoverageTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_gates_poses_and_follow(self):
        result = subprocess.run(
            [
                "blender",
                "-b",
                "-t",
                "2",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("COVERAGE OK", result.stdout)


if __name__ == "__main__":
    probe()
