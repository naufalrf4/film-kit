"""Detect contact errors from deformed geometry without shipping a character model."""

import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.vehicles.grip import audit_driver

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_torus_add(
        major_segments=36,
        minor_segments=12,
        major_radius=0.164,
        minor_radius=0.018,
        rotation=(math.pi / 2, 0, 0),
    )
    wheel = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    rig = bpy.data.objects.new("Driver", bpy.data.armatures.new("Driver rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.parent = wheel
    bpy.ops.object.mode_set(mode="EDIT")
    for side, sign in (("l", -1), ("r", 1)):
        for name, y, z in (
            ("hand", -0.1, 0),
            ("index_01", 0, 0.03),
            ("middle_01", 0, 0),
            ("pinky_01", 0, -0.03),
        ):
            bone = rig.data.edit_bones.new(name + "_" + side)
            bone.head = (sign * 0.183, y, z)
            bone.tail = (sign * 0.183, y + 0.02, z)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh = bpy.data.meshes.new("Hand contact points")
    positions = [(sign * 0.183, 0.0, (n - 3) * 0.001) for sign in (-1, 1) for n in range(6)]
    mesh.from_pydata(positions, [], [])
    skin = bpy.data.objects.new("Hand contacts", mesh)
    scene.collection.objects.link(skin)
    # The visibility mask must not hide the armature's skinning weights from the audit.
    skin.vertex_groups.new(name="Exposed skin").add(list(range(12)), 1.0, "REPLACE")
    for i, side in enumerate(("l", "r")):
        for n, digit in enumerate(("hand", "thumb_01", "index_01", "middle_01", "ring_01", "pinky_01")):
            skin.vertex_groups.new(name=digit + "_" + side).add([i * 6 + n], 0.8, "REPLACE")
    skin.shape_key_add(name="Basis")
    raised = skin.shape_key_add(name="Raised thumb")
    raised.data[1].co.x -= 0.012
    for frame, x, yaw in ((0, 0.0, 0.0), (1, 0.011, 0.0), (2, 0.0, math.pi), (3, 0.0, 0.0)):
        raised.value = float(frame == 3)
        raised.keyframe_insert("value", frame=frame)
        skin.location.x = x
        skin.keyframe_insert("location", frame=frame)
        rig.rotation_euler.z = yaw
        rig.keyframe_insert("rotation_euler", frame=frame)
    scene.frame_set(8, subframe=0.375)
    result = audit_driver(rig, skin, 0, 4, wheel=(0.0, 0.0, 0.0), tilt=0.0, details=True)
    assert len(result["samples"]) == 8
    assert result["samples"][6]["regions_m"]["thumb"] > 0.01
    assert result["samples"][6]["regions_m"]["hand"] < 0.002
    errors = {(row["frame"], row["side"], row["type"]) for row in result["issues"]}
    assert errors == {
        (1, "l", "rim_penetration"),
        (1, "r", "grip_gap"),
        (2, "l", "orientation"),
        (2, "r", "orientation"),
        (3, "l", "grip_gap"),
    }, errors
    assert scene.frame_current == 8 and abs(scene.frame_subframe - 0.375) < 0.0001
    try:
        audit_driver(rig, skin, 0, 1, wheel=(0.0, 0.0, 1.0), tilt=0.0)
    except ValueError as exc:
        assert "steering rim" in str(exc)
    else:
        raise AssertionError("Wrong wheel position should fail")
    assert scene.frame_current == 8 and abs(scene.frame_subframe - 0.375) < 0.0001
    wheel.scale.x = 1.25
    try:
        audit_driver(rig, skin, 0, 1, wheel=(0.0, 0.0, 0.0), tilt=0.0)
    except ValueError as exc:
        assert "car scale" in str(exc)
    else:
        raise AssertionError("Scaled car would invalidate the contact distances")
    print("DRIVER PROBE PASSED")


class DriverTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_skin_gap_wrong_side_and_penetration(self):
        run = subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
            ],
            text=True,
            capture_output=True,
            check=False,
            timeout=90,
        )
        self.assertEqual(run.returncode, 0, run.stdout[-1400:] + run.stderr[-700:])
        self.assertIn("DRIVER PROBE PASSED", run.stdout)


if __name__ == "__main__":
    probe()
