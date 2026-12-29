"""Exercise one immutable LOD choice against Blender's evaluated camera and route."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def fixture():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.crowds.cast import place_lod

    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.frame_start, scene.frame_end = 0, 6
    camera = scene.camera
    camera.data.type = "PERSP"
    camera.data.lens = 50
    camera.rotation_euler = (0, 0, 0)
    for frame, depth in ((0, 55), (3, 4), (6, 55)):
        camera.location = (0, 0, depth)
        camera.keyframe_insert("location", frame=frame)
    scene.frame_set(9, subframe=0.375)

    near = bpy.data.collections.new("Detailed")
    far = bpy.data.collections.new("Proxy")
    cube = scene.objects["Cube"]
    for variant in (near, far):
        item = cube.copy()
        item.scale = (0.25, 0.25, 0.25)
        variant.objects.link(item)

    def choose(route, **options):
        instance = place_lod(near, far, route, radius=0.5, **options)
        assert instance.instance_type == "COLLECTION"
        assert instance.visible_shadow and instance.visible_glossy and not instance.hide_render
        assert (scene.frame_current, scene.frame_subframe) == (9, 0.375)
        return instance

    static = [(0, 0, 0, 0, 0)]
    first = choose(static, first=0, stop=1)
    last = choose(static, first=6, stop=7)
    assert first.instance_collection == last.instance_collection == far
    passing = choose(static)
    assert passing.instance_collection == near and passing["lod_max_px"] > 300
    assert passing["lod_tier"] == "near"
    small = choose([(0, -2, 0, -100, 0), (6, 2, 0, -100, 90)])
    assert small.instance_collection == far and 12 < small["lod_max_px"] < 15
    assert small["lod_tier"] == "far"
    for frame in (0, 3, 6):
        scene.frame_set(frame)
        assert small.instance_collection == far and passing.instance_collection == near
    scene.frame_set(9, subframe=0.375)

    # Even a route starting and ending far away enters the close-up.
    moving = choose([(0, 0, 0, -100, 0), (3, 0, 0, 0, 0), (6, 0, 0, -100, 0)])
    assert moving.instance_collection == near
    clipped = choose([(0, 0, 0, 3.5, 0)], threshold_px=99999)
    assert clipped.instance_collection == near and clipped["lod_reason"] == "depth"
    camera.data.type = "PANO"
    unsupported = choose(static)
    assert unsupported.instance_collection == near and unsupported["lod_reason"] == "projection"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 20
    assert choose(static).instance_collection == far
    assert choose(static, scale=2).instance_collection == near
    scene.render.resolution_percentage = 50
    assert choose(static, scale=2).instance_collection == far
    assert choose([(0, 950, 0, 0, 0)]).instance_collection == far
    scene.render.use_border = True
    assert choose(static).instance_collection == near
    scene.render.use_border = False
    scene.camera = None
    assert choose(static).instance_collection == near
    scene.camera = camera

    case = unittest.TestCase()
    case.assertRaises(ValueError, place_lod, near, far, static, radius=float("nan"))
    case.assertRaises(ValueError, choose, static, first=3, stop=3)
    case.assertRaises(ValueError, choose, static, threshold_px=0)
    far.hide_render = True
    case.assertRaises(ValueError, choose, static)


class CastTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_shot_lod(self):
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
