"""Use a tiny generated biped, two sole patches and a pose clip. No downloaded assets."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.characters.gesture import Gesture
    from modules.blender.characters.groom import hair, strands
    from modules.blender.characters.human import audit_walk, stand, walk
    from modules.blender.characters.performance import Performance
    from modules.blender.characters.rig import Biped, play_action
    from modules.blender.tools.footsteps import step_cues
    from tests.fixtures.biped import fixture

    bpy.ops.wm.read_factory_settings(use_empty=True)
    root, shoes = fixture()
    walker = Biped(root, shoes)
    scene = bpy.context.scene
    walk(walker, (-0.6, 0.0), -1, 0.3, 24, 60, first=12, ground=0.124, heading=0.29)
    guides = [[(i * 0.015, j * 0.01, 1.58 + j * 0.003) for j in range(5)] for i in range(3)]
    pigment = hair("Brown")
    tuft = strands("Crown", guides, pigment, rig=root, between=5, seed=9)
    other = strands("Reference", guides, pigment, between=5, seed=9)
    check = unittest.TestCase()
    check.assertEqual(len(tuft.data.curves), 10)
    check.assertEqual(tuft.data.points[4].position[:], other.data.points[4].position[:])
    check.assertLess(tuft.data.points[4].radius, tuft.data.points[0].radius * 0.1)
    check.assertRaises(ValueError, strands, "Broken", [guides[0], guides[1][:-1]], pigment)
    check.assertRaises(ValueError, strands, "Broken", guides, pigment, rig=root, bone="absent")
    for frame in (12, 44, 20):
        scene.frame_set(frame)
        head = root.pose.bones["head"]
        expected = root.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()
        start = tuft.data.points[0].position
        check.assertLess((tuft.matrix_world @ start - expected @ start).length, 1e-5)
    result = audit_walk(root)
    assert result["frames"] == 48 and not result["issues"], result["issues"][:3]
    assert scene.frame_current == 20
    bpy.ops.object.camera_add(location=(0, 0, 8))
    scene.camera = bpy.context.object
    shot = {"id": "walk", "in": 23, "out": 49}
    samples = [("left.wav", 500), ("right.wav", 510)]
    cues = step_cues(scene, result, shot, 24, samples, "person", -5)
    assert [h["foot"] for h in result["landings"]] == ["right", "left", "right", "left"]
    assert [q["frame"] for q in cues] == [0, 12, 24], cues
    assert cues[-1]["length_ms"] == 83 and all(c["pan"] < 0 for c in cues)
    assert scene.frame_current == 20
    root.location.x += 0.04
    root.location.z += 0.03
    root.keyframe_insert("location", frame=20)
    report = audit_walk(root)
    assert {"foot_slip", "floating"} <= {i["type"] for i in report["issues"]}, report
    unittest.TestCase().assertRaises(ValueError, step_cues, scene, report, shot, 24, samples, "person", -5)
    cue = Performance(
        12, 108, 24, seed=17, gaze=[(26, 0.7, -0.2), (75, -0.2, 0.5)], shifts=[(42, 0.75), (68, -1)]
    )
    for moving in (False, True):
        armature, footwear = fixture()
        actor = Biped(armature, footwear)
        if moving:
            walk(actor, (0, 0), 1, 0.48, 24, 108, first=12, performance=cue)
        else:
            rest = ((-0.24, -0.145, 0.94), (0.1, -0.25, -1), -0.1, 0.38, 0)
            target = (-0.133, -0.26, 1.17)
            beat = Gesture([(12, *rest), (43, target, (0.4, -0.85, 0.29), 0.4, 0.14, 0.1), (92, *rest)])
            stand(actor, (1, 2), cue, heading=1.4, ground=0.4, right_hand=beat)
            from mathutils import Vector

            scene.frame_set(43)
            bones = armature.pose.bones
            assert (bones["hand_r"].head - Vector(target)).length < 1e-4, bones["hand_r"].head
            assert bones["clavicle_r"].rotation_quaternion.angle > 0.09
            assert bones["clavicle_l"].rotation_quaternion.angle < 1e-4
            assert bones["middle_01_r"].rotation_quaternion.angle > 0.02
            scene.frame_set(93)
            assert bones["clavicle_r"].rotation_quaternion.angle < 1e-4
        checks = audit_walk(armature)
        assert not checks["issues"], checks["issues"][:2]
        assert bool(checks["landings"]) == moving
        assert checks["frames"] == 96
    arm, _ = fixture()
    head = arm.pose.bones["head"]
    for frame, x in ((0, 0.0), (24, 0.02)):
        head.location.x = x
        head.keyframe_insert("location", frame=frame)
    source = arm.animation_data.action
    source.use_fake_user = True
    arm.animation_data_clear()
    head.location.x = 0.0
    clip = play_action(arm, source, 10, source_fps=24, fps=30, repeat=2)
    assert abs(clip.frame_end - 70.0) < 0.01
    scene.frame_set(25)
    assert abs(head.location.x - 0.01) < 0.0001, head.location.x
    try:
        play_action(arm, source, 0, source_fps=24, fps=30)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected existing animation to be protected")
    facial_motion_probe()
    print("RIG PROBE PASSED")


def facial_motion_probe():
    import bpy
    from filmkit.articulation import CHANNELS

    from modules.blender.characters.human import stand
    from modules.blender.characters.performance import Performance
    from modules.blender.characters.rig import Biped
    from tests.fixtures.biped import fixture

    check = unittest.TestCase()
    root, shoes = fixture()
    bpy.ops.object.mode_set(mode="EDIT")
    bone = root.data.edit_bones.new("jaw")
    bone.head, bone.tail = (0, 0, 1.5), (0, 0.1, 1.5)
    bone.parent = root.data.edit_bones["head"]
    bpy.ops.object.mode_set(mode="OBJECT")
    jaw = root.pose.bones["jaw"]
    jaw.rotation_mode = "XYZ"
    shoes.shape_key_add(name="Basis")
    for name in (*CHANNELS, "look_up", "look_custom", "blink_left"):
        shoes.shape_key_add(name=name, from_mix=False).value = 0
    keys = shoes.data.shape_keys.key_blocks
    rig = Biped(root, shoes)
    check.assertEqual(jaw.rotation_mode, "XYZ")
    cue = Performance(1, 16, 24, seed=21, gaze=[(5, 0.1, 0.5)], blinks=[6])
    keys["look_custom"].value = 0.37
    keys["look_custom"].keyframe_insert("value", frame=1)
    stand(rig, (0, 0), cue)
    from modules.blender.characters.speech import bake

    def curves(owner):
        return [
            fc
            for layer in owner.animation_data.action.layers
            for strip in layer.strips
            for bag in strip.channelbags
            for fc in bag.fcurves
        ]

    check.assertFalse(any('"jaw"' in c.data_path for c in curves(root)))
    owner = shoes.data.shape_keys
    (custom,) = [c for c in curves(owner) if "look_custom" in c.data_path]
    check.assertEqual(len(custom.keyframe_points), 1)
    check.assertRaises(ValueError, stand, rig, (1, 2), cue)
    other, footwear = fixture()
    footwear.shape_key_add(name="Basis")
    blink = footwear.shape_key_add(name="blink_right")
    blink.keyframe_insert("value", frame=8)
    check.assertRaises(ValueError, Biped, other, footwear)
    check.assertIsNone(other.animation_data)
    conflict, foot = fixture()
    conflict.pose.bones["head"].driver_add("rotation_quaternion", 1)
    check.assertRaises(ValueError, Biped, conflict, foot)

    from modules.blender.characters.speech import mandible

    scene = bpy.context.scene
    scene.render.fps = 24
    line = dict(
        start=0,
        stop=28000,
        trim=0,
        intensity=1.0,
        marks=[[0, "REST"], [125, "A"], [250, "MBP"], [400, "REST"]],
    )
    track = dict(first=1, stop=16, fps=24, speakers={"ani": [line]})
    bake(scene, track, {"ani": rig})

    def open_mouth(angle, axis=(1, 0, 0), bone="jaw"):
        mandible(rig, track, "ani", bone=bone, axis=axis, angle=angle)

    check.assertRaises(ValueError, open_mouth, lambda p: float("nan") if p["mouth"] else 0)
    check.assertRaises(ValueError, open_mouth, lambda p: 0, axis=(0, 0, 0))
    check.assertRaises(ValueError, open_mouth, lambda p: 0, bone="head")
    check.assertEqual(jaw.rotation_mode, "XYZ")
    check.assertFalse(any('"jaw"' in c.data_path for c in curves(root)))

    def drive(steps):
        mandible(
            rig,
            track,
            "ani",
            bone="jaw",
            axis=(1, 0, 0),
            angle=lambda p: p["mouth"] ** 2 * 0.4,
            substeps=steps,
        )

    scene.frame_set(8, subframe=0.25)
    for bad in (0, False, 17, 1.5):
        check.assertRaises(ValueError, drive, bad)
    drive(4)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (8, 0.25))
    scene.frame_set(4)
    check.assertAlmostEqual(jaw.rotation_quaternion.angle, 0.67**2 * 0.4, places=5)
    scene.frame_set(5, subframe=0.25)
    check.assertAlmostEqual(jaw.rotation_quaternion.angle, keys["mouth"].value ** 2 * 0.4, places=5)
    scene.frame_set(7)
    check.assertAlmostEqual(jaw.rotation_quaternion.angle, 0, places=5)
    check.assertGreater(keys["blink_left"].value, 0)
    check.assertAlmostEqual(keys["look_custom"].value, 0.37, places=5)
    check.assertRaises(ValueError, open_mouth, lambda p: 0)


class RigTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_ik_and_retimed_skeletal_action(self):
        result = subprocess.run(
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
            timeout=90,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-1500:])
        self.assertIn("RIG PROBE PASSED", result.stdout)


if __name__ == "__main__":
    probe()
