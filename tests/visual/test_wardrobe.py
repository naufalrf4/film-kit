"""Local synthetic collar patches. No character data, files, rendering or external assets."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.characters.wardrobe import inspect_opening

    check = unittest.TestCase()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = 32
    bpy.ops.object.camera_add(location=(0, 0, 7))
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 4

    mesh = bpy.data.meshes.new("Collar")
    points = [(x + d, y, 0) for x in (-1, 0) for d, y in ((0, -1), (1, -1), (1, 1), (0, 1))]
    mesh.from_pydata(points, [], [(0, 1, 2, 3), (4, 5, 6, 7)])
    skin = bpy.data.objects.new("Body", mesh)
    scene.collection.objects.link(skin)
    rig = bpy.data.objects.new("Rig", bpy.data.armatures.new("Skeleton"))
    scene.collection.objects.link(rig)
    skin.modifiers.new("Deform", "ARMATURE").object = rig
    skin.shape_key_add(name="Basis")
    pose = skin.shape_key_add(name="Turn")
    pose.data[1].co.z += 0.1
    pose.value = 0.7
    group = skin.vertex_groups.new(name="Keep")
    group.add([1, 3, 4, 6, 7], 1, "REPLACE")
    group.add([0, 5], 0.5, "REPLACE")
    mask = skin.modifiers.new("Collar", "MASK")
    mask.vertex_group, mask.threshold = group.name, 0.5

    def snapshot():
        return [(tuple(v.co), [(g.group, g.weight) for g in v.groups]) for v in mesh.vertices]

    initial = snapshot()
    scene.frame_set(9, subframe=0.25)

    def inspect(frames=(1,), step=1):
        return inspect_opening(scene, skin, frames, (8, 8, 16, 16), step=step)

    result = json.loads(json.dumps(inspect()))
    finding = result["findings"][0]
    check.assertEqual(result["rays"], 256)
    check.assertEqual(result["unmasked_skin_hits"], 256)
    check.assertEqual(finding["samples"], 256)
    check.assertEqual(finding["pixel"], [8, 8])
    check.assertIsNone(finding["behind"])
    check.assertEqual(finding["source_polygon"], 0)
    check.assertEqual(finding["hidden_vertices"], [0, 2])
    check.assertEqual(
        finding["source_faces"],
        [
            dict(polygon=0, hidden_vertices=[0, 2], samples=128),
            dict(polygon=1, hidden_vertices=[5], samples=128),
        ],
    )
    check.assertEqual(finding["unmapped_samples"], 0)
    check.assertEqual(snapshot(), initial)

    # The second mask hides the high weights, including a corner on the other polygon.
    hide = skin.vertex_groups.new(name="Hide")
    hide.add([4, 7], 1, "REPLACE")
    hide.add([1], 0.5, "REPLACE")
    inverse = skin.modifiers.new("Sleeve", "MASK")
    inverse.vertex_group, inverse.threshold, inverse.invert_vertex_group = hide.name, 0.5, True
    initial = snapshot()
    finding = inspect()["findings"][0]
    check.assertEqual(finding["source_faces"][0]["hidden_vertices"], [0, 2])
    check.assertEqual(finding["source_faces"][1]["hidden_vertices"], [4, 5, 7])

    # Matching counts alone cannot certify an arbitrary modifier's vertex identity or weights.
    for kind in ("TRIANGULATE", "VERTEX_WEIGHT_EDIT"):
        extra = skin.modifiers.new("Unverified", kind)
        finding = inspect(step=3)["findings"][0]
        check.assertIsNone(finding["source_polygon"])
        check.assertIsNone(finding["hidden_vertices"])
        check.assertEqual(finding["source_faces"], [])
        check.assertIn(kind, finding["source_issue"])
        check.assertEqual(finding["unmapped_samples"], finding["samples"])
        skin.modifiers.remove(extra)

    mask.use_smooth = True
    finding = inspect()["findings"][0]
    check.assertEqual(finding["source_issue"], "unverified_mask:Collar")
    check.assertIsNone(finding["source_polygon"])
    check.assertFalse(finding["source_faces"])
    mask.use_smooth = False
    extra = skin.modifiers.new("Viewport only", "MASK")
    extra.show_render = False
    check.assertRaises(ValueError, inspect)
    check.assertTrue(extra.show_viewport)
    skin.modifiers.remove(extra)

    # A strip narrower than two pixels falls between the stride-three ray columns.
    skin.scale.x = 0.035
    skin.location.x = -0.8
    coarse, fine = inspect(step=3), inspect()
    check.assertEqual(coarse["frames_without_skin"], [1])
    check.assertFalse(coarse["findings"])
    check.assertEqual(fine["findings"][0]["samples"], 16)
    check.assertEqual(fine["findings"][0]["source_polygon"], 0)
    skin.scale.x = 1
    skin.location.x = 0
    skin.keyframe_insert("location", frame=1)
    skin.location.x = 5
    skin.keyframe_insert("location", frame=2)
    result = inspect((1, 2), step=3)
    check.assertEqual(result["frames_without_skin"], [2])
    check.assertEqual(result["unmasked_skin_hits"], 36)
    check.assertEqual([f["frame"] for f in result["findings"]], [1])
    scene.camera.data.type = "PANO"
    check.assertRaises(ValueError, inspect)
    check.assertTrue(mask.show_viewport and inverse.show_viewport)
    check.assertTrue(mask.show_render and inverse.show_render)
    check.assertEqual(snapshot(), initial)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (9, 0.25))
    print("WARDROBE PROBE OK")


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class WardrobeTest(unittest.TestCase):
    def test_mask_candidates_and_unknown_topology(self):
        run = subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
            ],
            text=True,
            timeout=60,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.assertEqual(run.returncode, 0, run.stdout[-2000:])
        self.assertIn("WARDROBE PROBE OK", run.stdout)


if __name__ == "__main__":
    probe()
