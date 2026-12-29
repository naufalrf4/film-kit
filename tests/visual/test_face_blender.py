"""Bake separated layers on an actual Blender mesh and intentionally damage the face."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    from types import SimpleNamespace

    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from filmkit.articulation import CHANNELS
    from filmkit.plan import digest

    from modules.blender.characters.face_check import audit
    from modules.blender.characters.speech import bake, blend_poses, direct, expressions
    from modules.blender.rendering.quality import verify_bake

    scene = bpy.context.scene
    scene.render.fps = 24
    obj = scene.objects["Cube"]
    obj.shape_key_add(name="Basis")
    for name in (*CHANNELS, "blink_left", "brow_l", "brow_r", "cheek_l", "cheek_r"):
        obj.shape_key_add(name=name)
    keys = obj.data.shape_keys.key_blocks
    actor = SimpleNamespace(root=obj, keys=[keys])
    keys["blink_left"].value = 0.82
    keys["blink_left"].keyframe_insert("value", frame=4)
    events = [
        dict(
            start=0,
            stop=20000,
            trim=0,
            marks=[[0, "REST"], [125, "MBP"], [250, "A"], [400, "REST"]],
            intensity=1,
        )
    ]
    track = dict(first=1, stop=15, fps=24, speakers={"ani": events})
    check = unittest.TestCase()
    check.assertRaises(ValueError, expressions, actor, {"blink_left": [(4, 0.42)]})
    check.assertRaises(ValueError, expressions, actor, {"seal": [(4, 1)]})
    check.assertRaises(ValueError, bake, scene, track, {"budi": actor})
    for aliases in ({"wrong": {}}, {"ani": {"mouth": "look_left"}}, {"ani": {"seal": "blink_right"}}):
        check.assertRaises(ValueError, bake, scene, track, {"ani": actor}, names=aliases)
    # Inactive corrections, the rest shape and unkeyed acting controls are not aliases.
    for name in ("Basis", "brow_l", "interdental", "wrong "):
        check.assertRaises(ValueError, bake, scene, track, {"ani": actor}, names={"ani": {"mouth": name}})
    check.assertRaises(ValueError, expressions, actor, {"Basis": [(4, 0.7)]})
    blend_poses(
        actor, [(1, {}), (4, {"brow_l": 0.74, "brow_r": 0.19, "cheek_l": 0.24}), (11, {"brow_l": 0.08})]
    )
    assert bake(scene, track, {"ani": actor}) == {"ani": []}
    scene.frame_set(4)
    assert abs(keys["blink_left"].value - 0.82) < 1e-4
    assert abs(keys["cheek_l"].value - 0.24) < 1e-4
    assert abs(keys["brow_l"].value - 0.74) < 1e-4
    assert keys["seal"].value > 0.9 and keys["mouth"].value == 0
    verify_bake(scene, dict(speech=digest(track)))
    check.assertRaises(ValueError, verify_bake, scene, dict(speech="wrong"))
    check.assertRaises(ValueError, bake, scene, track, {"ani": actor})
    scene.frame_set(7, subframe=0.25)
    result = audit(actor, track, "ani")
    assert result["closures"] == [4] and not result["issues"], result
    assert scene.frame_current == 7 and scene.frame_subframe == 0.25
    # A calibrated centimetre scene with a working control but initially frozen geometry.
    bpy.ops.object.armature_add()
    arm = bpy.context.object
    arm.data.bones[0].name = "head"
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    actor.root = arm
    scene.unit_settings.scale_length = 0.01
    pairs = []
    for x in (-1, 1):
        ids = [v.index for v in obj.data.vertices if v.co.x == x and v.co.y == -1]
        upper, lower = sorted(ids, key=lambda n: obj.data.vertices[n].co.z, reverse=True)
        for k in keys:
            k.data[upper].co.z = 0.1
            k.data[lower].co.z = 0
        pairs.append((upper, lower))
    args = dict(lips=(obj, *pairs[0]), pairs=pairs[1:])
    check.assertRaises(ValueError, audit, actor, track, "ani", lips=args["lips"], pairs=pairs)
    check.assertIn("frozen_lips", [x["code"] for x in audit(actor, track, "ani", **args)["issues"]])
    for _, lower in pairs:
        keys["mouth"].data[lower].co.z = -1.0
    obj.data.update()
    report = audit(actor, track, "ani", **args)
    check.assertFalse(report["issues"], report)
    check.assertAlmostEqual(report["gap_m"][0], 0.001)
    check.assertAlmostEqual(report["gap_m"][1], 0.0077)
    # A rigid span on another bound mesh is independent of landmark spacing.
    bpy.ops.mesh.primitive_cube_add()
    tooth = bpy.context.object
    tooth.modifiers.new("Armature", "ARMATURE").object = arm
    tooth.shape_key_add(name="Basis")
    bend = tooth.shape_key_add(name="Bend", from_mix=False)
    bend.data[0].co.z -= 0.12
    for frame, value in ((1, 0), (7, 1), (14, 0)):
        bend.value = value
        bend.keyframe_insert("value", frame=frame)
    tested = audit(actor, track, "ani", rigid=[(tooth, 0, 1)], **args)
    check.assertEqual(tested["rigid_spans"][0]["worst_frame"], 7)
    check.assertAlmostEqual(tested["rigid_spans"][0]["error_m"], 0.0012, places=6)
    check.assertIn("rigid_deformation", [x["code"] for x in tested["issues"]])
    check.assertRaises(ValueError, audit, actor, track, "ani", rigid=[(tooth, 0, 0)])
    check.assertRaises(ValueError, audit, actor, track, "ani", rigid=[(tooth, 0, 201)])
    bend.data[0].co.z += 0.12
    tooth.data.update()
    check.assertFalse(audit(actor, track, "ani", rigid=[(tooth, 0, 1)], **args)["issues"])
    keys["seal"].data[pairs[1][1]].co.z = -0.6
    obj.data.update()
    report = audit(actor, track, "ani", **args)
    check.assertIn((4, 1), [(x["frame"], x["pair"]) for x in report["issues"] if x["code"] == "lip_gap"])
    keys["mouth"].value = 0
    keys["mouth"].keyframe_insert("value", frame=7)
    assert audit(actor, track, "ani")["issues"] == [
        {"frame": 7, "code": "control_mismatch", "channel": "mouth"}
    ]
    shot = {
        "in": 1,
        "out": 15,
        "acting": {"ani": "avoid eye contact"},
        "expressions": {
            "ani": dict(
                subtext="Don't go",
                actions={"AU6.R": "cheek_r"},
                curves={"AU6.R": [[1, 0], [4, 0.32], [13, 0.05]]},
            )
        },
    }
    direct(scene, shot, {"ani": actor})
    scene.frame_set(4)
    assert abs(keys["cheek_r"].value - 0.32) < 1e-4 and keys["seal"].value > 0.9
    assert abs(keys["blink_left"].value - 0.82) < 1e-4
    check.assertRaises(ValueError, direct, scene, shot, {"ani": actor})
    check.assertRaises(ValueError, verify_bake, scene, dict(speech=digest(track)))
    verify_bake(scene, dict(speech=digest(track), expressions=scene["filmkit_expressions"]))
    curves = {"cheek_r": [[1, 0], [4, 0.32], [13, 0.05]]}
    check.assertNotIn(
        "expression_mismatch", [i["code"] for i in audit(actor, track, "ani", expressions=curves)["issues"]]
    )
    keys["cheek_r"].value = 0.71
    keys["cheek_r"].keyframe_insert("value", frame=4)
    revised = audit(actor, track, "ani", expressions=curves)
    check.assertIn(dict(frame=4, code="expression_mismatch", channel="cheek_r"), revised["issues"])
    check.assertGreater(revised["active_frames"], 0)
    # A new relative shape may be active without any F-curve or scripted expression.
    press = obj.shape_key_add(name="press_l", from_mix=False)
    press.value = 1
    extra = obj.shape_key_add(name="Identity", from_mix=False)
    extra.value = 0.6
    report = audit(actor, track, "ani", expressions=curves)
    uncontrolled = [i for i in report["issues"] if i["code"] == "undirected_expression"]
    check.assertIn(dict(frame=1, channel="press_l", code="undirected_expression"), uncontrolled)
    check.assertNotIn("Identity", report["neutral_controls"])
    check.assertAlmostEqual(extra.value, 0.6)
    from modules.blender.characters.speech import add_expression

    custom = add_expression(obj, "Lift_R")
    check.assertEqual(custom.value, 0.0)
    check.assertRaises(ValueError, add_expression, obj, "Lift_R")
    check.assertRaises(ValueError, add_expression, obj, "look_front")
    for frame, level in [(1, 0.0), (8, 0.35), (14, 0.0)]:
        custom.value = level
        custom.keyframe_insert("value", frame=frame)
    delayed = audit(actor, track, "ani", expressions=curves)
    check.assertAlmostEqual(delayed["neutral_controls"]["Lift_R"], 0.35, places=5)
    check.assertEqual(len([i for i in delayed["issues"] if i.get("channel") == "Lift_R"]), 1)
    contact_probe()
    print("FACE OK")


def contact_probe():
    from types import SimpleNamespace

    import bpy
    from filmkit.articulation import CHANNELS

    from modules.blender.characters.face_check import audit
    from modules.blender.characters.speech import bake

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.unit_settings.scale_length = 0.01
    bpy.ops.object.armature_add()
    arm = bpy.context.object

    def surface(x):
        bpy.ops.mesh.primitive_cube_add(location=(x, 0, 0))
        obj = bpy.context.object
        obj.modifiers.new("Armature", "ARMATURE").object = arm
        obj.vertex_groups.new(name="Surface").add(list(range(8)), 1.0, "REPLACE")
        return obj

    lip, enamel = surface(0), surface(2.04)
    lip.shape_key_add(name="Basis")
    for name in CHANNELS:
        lip.shape_key_add(name=name, from_mix=False)
    actor = SimpleNamespace(root=arm, keys=[lip.data.shape_keys.key_blocks])
    line = dict(
        start=0,
        stop=20000,
        trim=0,
        intensity=1,
        contacts=True,
        marks=[[0, "REST"], [125, "FV"], [205, "REST"], [250, "TH"], [360, "REST"]],
    )
    track = dict(first=1, stop=12, fps=24, speakers={"ani": [line]})
    check = unittest.TestCase()
    lip.shape_key_add(name="labiodental", from_mix=False)
    check.assertRaisesRegex(ValueError, "interdental", bake, scene, track, {"ani": actor})
    check.assertIsNone(lip.data.shape_keys.animation_data)
    check.assertNotIn("filmkit_speech", scene)
    tip = lip.shape_key_add(name="interdental", from_mix=False)
    tip.value = 1.0
    legacy = dict(track, speakers={"ani": [dict(line, contacts=False)]})
    rest = audit(actor, legacy, "ani", expressions={})
    check.assertIn({"code": "undirected_expression", "channel": "interdental", "frame": 1}, rest["issues"])
    tip.value = 0.0
    check.assertEqual(bake(scene, track, {"ani": actor}), {"ani": []})

    def examine(other=enamel, name="Surface", channel="labiodental", limit=0.0005, samples=track):
        return audit(actor, samples, "ani", contacts=[(channel, lip, name, other, "Surface", limit)])

    scene.frame_set(9, subframe=0.5)
    clean = examine()
    check.assertFalse(clean["issues"])
    (peak,) = clean["contacts"][0]["peaks"]
    check.assertEqual(peak["frame"], 4)
    check.assertAlmostEqual(peak["upper_bound_m"], 0.0004, places=7)
    check.assertEqual(examine(channel="interdental")["contacts"][0]["peaks"][0]["frame"], 7)
    check.assertEqual(examine(limit=0.0003)["issues"], [{"code": "contact_gap", "frame": 4, "contact": 0}])
    check.assertEqual(examine(samples=dict(track, stop=3))["issues"][0]["code"], "unsampled_contact")
    check.assertRaises(ValueError, examine, name="oops")
    check.assertRaises(ValueError, examine, other=lip)
    check.assertRaises(ValueError, examine, channel="seal")
    check.assertRaises(ValueError, examine, limit=float("nan"))
    lip.vertex_groups.new(name="Point").add([1], 1, "REPLACE")
    check.assertRaises(ValueError, examine, name="Point")
    # Offset the parallel sides so triangles actually cross instead of sharing coplanar edges.
    enamel.location.y = 0.075
    enamel.location.z = 0.032
    for f, x in [(1, 2.04), (7, 2.04), (8, 1.98), (9, 2.04)]:
        enamel.location.x = x
        enamel.keyframe_insert("location", frame=f)
    check.assertEqual(examine()["issues"], [dict(frame=8, code="contact_intersection", contact=0)])
    check.assertEqual((scene.frame_current, scene.frame_subframe), (9, 0.5))
    for f, x in [(5, 2.04), (5.5, 1.98), (6, 2.04), (8, 2.04)]:
        enamel.location.x = x
        enamel.keyframe_insert("location", frame=f)
    zone = (lip, "Surface", enamel, "Surface")
    check.assertFalse(examine()["issues"])
    dense = audit(actor, track, "ani", separations=[zone], substeps=4)
    check.assertEqual(dense["geometry_samples"], 41)
    check.assertEqual(dense["issues"], [dict(frame=5.5, code="surface_intersection", separation=0)])
    full = audit(actor, track, "ani", contacts=[("labiodental", *zone, 0.0005)], substeps=2)
    check.assertEqual(full["issues"], [dict(frame=5.5, code="contact_intersection", contact=0)])
    check.assertEqual([i["frame"] for i in full["contacts"][0]["peaks"]], [4])
    check.assertRaises(ValueError, audit, actor, track, "ani", separations=[zone], substeps=0)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (9, 0.5))
    enamel.modifiers.new("Change mesh", "SUBSURF")
    check.assertRaises(ValueError, examine)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (9, 0.5))


class FaceTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_expressions_controls_and_timing(self):
        result = subprocess.run(
            [
                "blender",
                "-b",
                "-t",
                "2",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
            ],
            capture_output=True,
            text=True,
            timeout=70,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("FACE OK", result.stdout)


if __name__ == "__main__":
    probe()
