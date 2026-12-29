"""Check the evaluated camera before packing and after reopening on an isolated worker."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]


def verify_changes(quality, expected):
    import bpy

    check = unittest.TestCase()
    scene = bpy.context.scene
    camera = scene.camera
    data = camera.data
    scene.frame_set(5, subframe=0.375)

    def verify():
        quality.verify_bake(scene, expected)
        check.assertEqual((scene.frame_current, scene.frame_subframe), (5, 0.375))

    verify()
    # A worker must not accept a different cut even when camera parameters are unchanged.
    for i, replacement in enumerate(("another", 8, 18, 30, 1080, 1920)):
        scope = expected["camera_scope"].copy()
        scope[i] = replacement
        check.assertRaises(ValueError, quality.verify_bake, scene, dict(expected, camera_scope=scope))
    check.assertRaises(ValueError, quality.verify_bake, scene, dict(expected, camera_scope=None))
    check.assertRaises(ValueError, quality.verify_bake, scene, dict(expected, camera="stale"))

    for owner, field, value in (
        (data, "sensor_fit", "VERTICAL"),
        (data, "sensor_width", 48),
        (data, "shift_y", 0.05),
        (data, "clip_start", 0.1),
        (data.dof, "aperture_fstop", 8),
        (scene.render, "fps", 25),
        (scene.render, "pixel_aspect_x", 1.1),
    ):
        saved = getattr(owner, field)
        setattr(owner, field, value)
        check.assertRaises(ValueError, verify)
        check.assertEqual((scene.frame_current, scene.frame_subframe), (5, 0.375))
        setattr(owner, field, saved)
    verify()
    # One frame assigned to another camera must invalidate even an otherwise identical cut.
    markers = scene.timeline_markers
    for frame, selected in ((1, camera), (12, scene.objects["Alternate"]), (13, camera)):
        markers.new("Switch", frame=frame).camera = selected
    check.assertRaisesRegex(ValueError, "Camera switch", verify)
    markers.clear()
    verify()

    # Only the intermediate key changes. The first and last frames still agree.
    scene.frame_set(12)
    camera.location.x += 0.02
    camera.keyframe_insert("location", index=0, frame=12)
    scene.frame_set(5, subframe=0.375)
    check.assertRaisesRegex(ValueError, "Camera track", verify)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (5, 0.375))


def author(folder):
    import bpy

    sys.path.insert(0, str(KIT))
    from filmkit.plan import bake_stamps

    from modules.blender.cameras.camera import coverage, rail, seal_camera
    from modules.blender.rendering import quality

    # Factory startup can carry a weak reference to the host's brush library.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    alternate = bpy.data.objects.new("Alternate", bpy.data.cameras.new("Other lens"))
    scene.collection.objects.link(alternate)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.fps = 720, 900, 24
    check = unittest.TestCase()
    target = (0, 0, 1.45)
    shot = {"id": "platform", "in": 9, "out": 17}
    config = dict(size="full", angle="eye", move="custom", lens_mm=50, purpose="Keep the exit in frame")
    shot["camera"] = dict(config, span_m=2.88, azimuth=0, roll=0)
    focus = bpy.data.objects.new("Target", None)
    scene.collection.objects.link(focus)
    focus.location = target
    camera = rail(
        (0, -4, 1.45),
        (2, -5, 2.25),
        (3, -3, 1.65),
        target,
        9,
        17,
        lens=50,
        lens_end=60,
        focus=focus,
        f_stop=4,
    )
    scene.frame_set(5, subframe=0.375)
    check.assertRaises(ValueError, seal_camera, shot, camera)
    for override in (
        dict(lens_mm=45),
        dict(span_m=1),
        dict(azimuth=15),
        dict(roll=10),
        dict(angle="overhead"),
        dict(move="push"),
    ):
        wrong = dict(shot, camera=shot["camera"] | override)
        check.assertRaises(ValueError, seal_camera, wrong, camera, aim=target)
        check.assertNotIn("filmkit_camera", camera)
    seal_camera(shot, camera, aim=target)
    check.assertRaises(ValueError, seal_camera, shot, camera, aim=target)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (5, 0.375))

    for name in ("manual", "push"):
        if name == "push":
            shot["camera"] = dict(config, move=name)
            camera = coverage(shot, target, f_stop=4)
        parameters = bake_stamps(folder, {}, shot)
        expected = dict(parameters, strict=True, camera_scope=["platform", 9, 17, 24, 720, 900])
        quality.verify_bake(scene, expected)
        if name == "manual":
            focus.location.z += 0.01
            check.assertRaisesRegex(ValueError, "Camera track", quality.verify_bake, scene, expected)
            focus.location = target
        else:
            camera.data.lens = 25
            check.assertRaisesRegex(ValueError, "Camera track", quality.verify_bake, scene, expected)
            camera.data.lens = 50
        quality.verify_bake(scene, expected)
        (folder / f"{name}.json").write_text(json.dumps(expected))
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{name}.blend"))
        verify_changes(quality, expected)

        # The old single stamp works for unsealed studies only.
        del camera["filmkit_camera_track"]
        quality.verify_bake(scene, parameters)
        check.assertRaises(ValueError, quality.verify_bake, scene, expected)
        del camera["filmkit_camera"]
        quality.verify_bake(scene, parameters)
        check.assertRaises(ValueError, quality.verify_bake, scene, expected)


def worker(folder):
    import bpy

    sys.path.insert(0, str(folder))
    from scene import quality

    if bpy.utils.blend_paths(absolute=True, packed=False) or bpy.data.libraries:
        raise AssertionError("Worker cameras must not rely on external files")
    expected = json.loads(Path(bpy.data.filepath).with_suffix(".json").read_text())
    verify_changes(quality, expected)
    print("CAMERA WORKER OK")


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class CameraIntegrityTest(unittest.TestCase):
    def test_custom_and_coverage_in_lean_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "scene").mkdir()
            shutil.copyfile(KIT / "modules/blender/rendering/quality.py", folder / "scene/quality.py")
            for name in ("", "manual", "push"):
                args = ["blender", "-b", "--factory-startup", "--disable-autoexec", "-t", "2"]
                if name:
                    args.append(folder / f"{name}.blend")
                args.extend(["--python-exit-code", "1", "-P", Path(__file__).resolve(), "--", folder])
                result = subprocess.run(
                    args, cwd=folder, text=True, timeout=90, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
                )
                self.assertEqual(result.returncode, 0, result.stdout[-2500:])
                if name:
                    self.assertIn("CAMERA WORKER OK", result.stdout)


if __name__ == "__main__":
    import bpy

    (worker if bpy.data.filepath else author)(Path(sys.argv[sys.argv.index("--") + 1]))
