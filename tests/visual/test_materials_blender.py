"""Offline, generated geometry. Exercise evaluated instances and the actual Cycles node tree."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.materials.audit import audit
    from modules.blender.materials.fabric import cloth
    from modules.blender.materials.graph import inspect

    check = unittest.TestCase()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.film_transparent = True
    bpy.ops.object.camera_add(location=(0, 0, 7))
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 8

    def cube(name, x=0):
        bpy.ops.mesh.primitive_cube_add(location=(x, 0, 0))
        obj = bpy.context.object
        obj.name = name
        return obj

    plain = cube("Plain")
    hidden = cube("Hidden")
    hidden.hide_render = True
    masked = cube("Hero", 1.25)
    masked.location.y = 0.15
    masked.location.z = 0.25
    masked.data.materials.append(cloth("Jacket", (0.2, 0.4, 0.5)))
    for p in masked.data.polygons:
        p.material_index = 0
    masked.data.materials.append(None)
    check.assertEqual(inspect(masked.active_material)["uv"], [""])
    cube("Far", 22)
    entrant = cube("Entering", 22)
    entrant.keyframe_insert(data_path="location", frame=1)
    entrant.location.x = -2.7
    entrant.keyframe_insert(data_path="location", frame=3)
    scene.frame_set(9, subframe=0.25)
    result = audit(scene, [1, 2, 3], heroes=["Hero"], pairs=[("Plain", "Hero")])
    check.assertEqual(scene.frame_current, 9)
    check.assertAlmostEqual(scene.frame_subframe, 0.25)
    objects = {o["name"]: o for o in result["objects"]}
    check.assertEqual(set(objects), {"Plain", "Hero", "Entering"})
    check.assertEqual(objects["Entering"]["samples"], 1)
    check.assertEqual(objects["Hero"]["bounds_m"], [2, 2, 2])
    check.assertIn("Roughness", result["materials"]["surface/Jacket"]["response"][0])
    check.assertGreater(objects["Hero"]["priority"], objects["Plain"]["priority"])
    check.assertEqual(
        [(i["subject"], i["code"]) for i in result["issues"]],
        [
            ("Plain", "missing_material"),
            ("Entering", "missing_material"),
            ("Plain/Hero", "intersecting_surfaces"),
        ],
    )

    def codes(name):
        return {i["code"] for i in audit(scene, [1])["issues"] if i["subject"] == name}

    masked.data.polygons[0].material_index = 1
    masked.data.update()
    check.assertIn("missing_material", codes("Hero"))
    masked.data.polygons[0].material_index = 0
    for corner in masked.data.uv_layers.active.uv:
        corner.vector = (0, 0)
    check.assertIn("collapsed_uv", codes("Hero"))
    masked.data.uv_layers.remove(masked.data.uv_layers.active)
    masked.data.update()
    check.assertIn("missing_uv", codes("Hero"))
    masked.data.flip_normals()
    masked.data.update()
    check.assertIn("inward_closed_normals", codes("Hero"))
    protect = masked.vertex_groups.new(name="neck")
    protect.add([1], 1, "REPLACE")
    masked["filmkit_protect"] = protect.name
    group = masked.vertex_groups.new(name="exposed")
    group.add([0, 2, 3, 4, 5, 6, 7], 1, "REPLACE")
    mask = masked.modifiers.new("shirt", "MASK")
    mask.vertex_group = group.name
    check.assertIn("protected_skin_masked", codes("Hero"))
    group.add([1], 1, "REPLACE")
    check.assertNotIn("protected_skin_masked", codes("Hero"))

    mat = bpy.data.materials.new("Clay.001")
    if not mat.node_tree:
        mat.use_nodes = True
    tree = mat.node_tree
    plain.data.materials.append(mat)
    tex = tree.nodes.new("ShaderNodeTexImage")
    surf = tree.nodes.get("Principled BSDF")
    check.assertEqual(set(inspect(mat)["visual"]), {"placeholder_name", "no_surface_texture"})
    tree.links.new(tex.outputs[0], surf.inputs["Roughness"])
    check.assertIn("missing_image", inspect(mat)["technical"])
    tex.image = bpy.data.images.new("Test", width=4, height=4)
    check.assertIn("data_map_color_transform:Test", inspect(mat)["technical"])
    tex.image.colorspace_settings.name = "Non-Color"
    check.assertFalse(inspect(mat)["technical"])
    check.assertIn("check_texel_density:Test", codes("Plain"))
    output = tree.get_output_node("CYCLES")
    tree.links.remove(output.inputs["Surface"].links[0])
    check.assertEqual(inspect(mat)["technical"], ["disconnected_output"])

    # World-projected paint on a stationary bevel is valid. Parent motion can still cause sliding.
    tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"], surf.inputs["Base Color"])
    tree.links.new(surf.outputs[0], output.inputs["Surface"])
    plain.modifiers.new("Bevel", "BEVEL").width = 0.03

    def drifts():
        return [
            i
            for i in audit(scene, [1, 2, 3])["issues"]
            if i["code"] == "check_world_mapping_in_motion" and i["subject"] == "Plain"
        ]

    check.assertFalse(drifts())
    parent = bpy.data.objects.new("Parent", None)
    scene.collection.objects.link(parent)
    plain.parent = parent
    parent.keyframe_insert("location", frame=1)
    parent.location.x = 0.1
    parent.keyframe_insert("location", frame=2)
    check.assertEqual(drifts()[0]["first"], 2)

    collection = bpy.data.collections.new("Extras")
    extra = cube("Extra")
    collection.objects.link(extra)
    scene.collection.objects.unlink(extra)
    bpy.ops.object.collection_instance_add(collection=collection.name)
    check.assertTrue(
        any(
            "/Extra/" in i["subject"] and i["code"] == "missing_material" for i in audit(scene, [1])["issues"]
        )
    )
    check.assertRaises(ValueError, audit, scene, [2, 1])
    check.assertRaises(ValueError, audit, scene, [1], heroes=["absent"])
    from modules.blender.characters.wardrobe import inspect_opening

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 64, 64
    scene.unit_settings.scale_length = 0.01
    bpy.ops.object.camera_add(location=(0, 0, 7))
    scene.camera = bpy.context.object
    scene.camera.data.ortho_scale = 4
    skin = cube("Body")
    group = skin.vertex_groups.new(name="retained")
    group.add([v.index for v in skin.data.vertices if v.co.z < 0], 1, "REPLACE")
    mask = skin.modifiers.new("Shirt", "MASK")
    mask.vertex_group = group.name
    scene.frame_set(9, subframe=0.25)
    for camera in ("PERSP", "ORTHO"):
        scene.camera.data.type = camera
        report = inspect_opening(scene, skin, [1, 2], (24, 24, 16, 16))
        check.assertEqual(len(report["findings"]), 2)
        check.assertAlmostEqual(report["findings"][0]["depth_m"], 0.02, delta=0.001)
        check.assertTrue(mask.show_viewport)
        check.assertEqual((scene.frame_current, scene.frame_subframe), (9, 0.25))
    group.add(list(range(8)), 1, "REPLACE")
    check.assertFalse(inspect_opening(scene, skin, [1], (24, 24, 16, 16))["findings"])
    check.assertRaises(ValueError, inspect_opening, scene, skin, [1], (60, 60, 8, 8))
    scene.camera.data.type = "PANO"
    check.assertRaises(ValueError, inspect_opening, scene, skin, [1], (24, 24, 16, 16))
    check.assertTrue(mask.show_viewport)
    check.assertEqual((scene.frame_current, scene.frame_subframe), (9, 0.25))
    from modules.blender.materials.surface import feather_alpha

    card = cube("Brow card")
    mat = cloth("Staging", (0.1, 0.02, 0.01))
    card.data.materials.append(mat)
    tree = mat.node_tree
    bsdf = tree.get_output_node("CYCLES").inputs["Surface"].links[0].from_node
    alpha = bsdf.inputs["Alpha"]
    values = [v.index / 7 for v in card.data.vertices]
    check.assertRaises(ValueError, feather_alpha, card, values)
    image = tree.nodes.new("ShaderNodeTexImage")
    tree.links.new(image.outputs["Alpha"], alpha)
    owner = cube("Other actor")
    owner.data.materials.append(mat)
    count = len(tree.nodes)
    check.assertRaises(ValueError, feather_alpha, card, values)
    owner.data.materials.clear()
    for invalid in [[], values[:-1], [1] * 7 + [1.1], [0.0] * 7 + [float("nan")]]:
        check.assertRaises(ValueError, feather_alpha, card, invalid)
    check.assertEqual(len(tree.nodes), count)
    check.assertEqual(alpha.links[0].from_node, image)
    field = feather_alpha(card, values)
    mix = alpha.links[0].from_node
    check.assertEqual(mix.operation, "MULTIPLY")
    check.assertEqual(mix.inputs[0].links[0].from_socket, image.outputs["Alpha"])
    check.assertEqual(mix.inputs[1].links[0].from_node.attribute_name, field.name)
    check.assertEqual((field.data_type, field.domain), ("FLOAT", "POINT"))
    check.assertAlmostEqual(field.data[3].value, values[3])
    check.assertRaises(ValueError, feather_alpha, card, values)
    check.assertEqual(alpha.links[0].from_node, mix)
    print("MATERIAL COVERAGE OK")


class MaterialTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_scene(self):
        result = subprocess.run(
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
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-1600:])
        self.assertIn("MATERIAL COVERAGE OK", result.stdout)


if __name__ == "__main__":
    probe()
