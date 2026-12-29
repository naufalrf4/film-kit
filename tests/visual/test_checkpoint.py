import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class CheckpointTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        spec = json.loads(Path("starter/film.json").read_text())
        spec.update(width=256, height=256)
        spec["render"]["samples"] = 1
        spec["shots"][0]["out"] = 5
        (self.root / "film.json").write_text(json.dumps(spec))
        shutil.copy("modules/blender/tools/checkpoint.py", self.root)

    def checkpoint(self, *args, setup="pass"):
        return subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python-expr",
                "import bpy; c=bpy.context.scene.camera.data; d=c.dof; " + setup,
                "-P",
                "checkpoint.py",
                "--",
                "platform",
                *args,
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
        )

    def assert_rendered(self, *args, setup="pass"):
        result = self.checkpoint(*args, setup=setup)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(list((self.root / args[1]).glob("*.png"))), 3)

    def assert_drift(self, name, reference, setup, error="differs from clay"):
        result = self.checkpoint("lighting", name, "--match", reference, setup=setup)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(error, result.stdout + result.stderr)
        self.assertFalse((self.root / name).exists())

    def test_camera_between_stills(self):
        self.assert_rendered(
            "clay",
            "base",
            "--save-copy",
            setup="bpy.ops.wm.save_as_mainfile(filepath=__import__('os').path.abspath('test.blend'))",
        )
        self.assertTrue((self.root / "base/source.blend").exists())
        self.assertNotEqual(self.checkpoint("clay", "base").returncode, 0)
        self.assert_rendered("wire", "mesh", "--match", "base", setup="d.aperture_fstop=9")
        self.assertNotEqual(
            (self.root / "mesh/000000.png").read_bytes(), (self.root / "base/000000.png").read_bytes()
        )
        self.assert_drift(
            "drift",
            "base",
            "c.keyframe_insert('lens',frame=0); c.keyframe_insert('lens',frame=2); "
            "c.lens+=5; c.keyframe_insert('lens',frame=1)",
        )
        self.assert_drift("clipped", "base", "c.clip_end=4")

    def test_focus_between_stills(self):
        focus = "d.use_dof=True; target=bpy.data.objects['Cube']; d.focus_object=target; "
        self.assert_rendered("clay", "focus", setup=focus)
        self.assert_rendered("wire", "mesh", "--match", "focus", setup=focus)
        self.assert_drift(
            "rack",
            "focus",
            focus + "target.keyframe_insert('location',frame=0); "
            "target.keyframe_insert('location',frame=2); target.location.z+=1; "
            "target.keyframe_insert('location',frame=1)",
        )
        self.assert_drift("aperture", "focus", focus + "d.aperture_fstop=9")
        manual = "d.use_dof=True; d.focus_distance=3; "
        self.assert_rendered("clay", "manual", setup=manual)
        self.assert_drift("distance", "manual", manual + "d.focus_distance=3.5")

    def test_focus_follows_an_evaluated_bone(self):
        rig = (
            "bpy.ops.object.armature_add(); target=bpy.context.object; "
            "d.use_dof=True; d.focus_object=target; d.focus_subtarget='Bone'; "
        )
        self.assert_rendered("clay", "pose", setup=rig)
        self.assert_drift("bone", "pose", rig + "target.pose.bones['Bone'].location.z=2")
        self.assert_drift("missing", "pose", rig + "d.focus_subtarget='Missing'", "Missing focus bone")
