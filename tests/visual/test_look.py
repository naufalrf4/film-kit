"""Structural checks for the actual Blender material and mesh APIs."""

import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def check_blender():
    import bpy
    from mathutils import Vector

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.architecture.city import mesh
    from modules.blender.architecture.facade import skyline, windows
    from modules.blender.architecture.roof import seam_caps, tile_uv
    from modules.blender.environment.environment import cloud_bank, dusk, golden_hour
    from modules.blender.environment.grove import grass_patch, grove, hedge
    from modules.blender.materials.surface import bronze, painted, pbr, roof_tiles, stone, wet, wood
    from modules.blender.vfx.water import fountain, ripples

    bpy.ops.wm.read_factory_settings(use_empty=True)
    case = unittest.TestCase()
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 47
    sample = bpy.data.images.new("Map", 8, 8)
    sample.filepath_raw = str(Path("tex.png").resolve())
    sample.file_format = "PNG"
    sample.save()
    mat = pbr("Road", {"Base Color": "tex.png", "Normal": "tex.png"}, scale=3.2)
    tree = mat.node_tree
    textures = {n.label: n for n in tree.nodes if n.type == "TEX_IMAGE"}
    assert textures["Normal"].image.colorspace_settings.name == "Non-Color"
    assert textures["Base Color"].image.colorspace_settings.name != "Non-Color"
    for node in textures.values():
        assert node.image.packed_file
        mapping = node.inputs["Vector"].links[0].from_node
        assert abs(mapping.inputs["Scale"].default_value[0] - 3.2) < 0.001
        assert mapping.inputs["Vector"].links[0].from_socket.name == "UV"
    assert wet(mat) == mat
    assert tree.nodes.get("Wet patches")
    case.assertRaises(ValueError, wet, mat)
    case.assertRaises(ValueError, bronze, "Oxide", patina=-0.01)
    case.assertRaises(ValueError, pbr, "Bad", {"Normal": "tex.png", "Height": "tex.png"})
    assert painted("Frame", (0.3, 0.5, 0.4)) and wood("Timber") and bronze("Ornament")
    assert stone("Kerb", (0.3, 0.3, 0.3))

    roof = mesh(
        "Pitches",
        [(-2, -1, 0), (2, -1, 0), (2, 0, 1), (-2, 0, 1), (-2, 1, 0), (2, 1, 0)],
        [(0, 1, 2, 3), (3, 2, 5, 4)],
        roof_tiles("Tiles"),
    )
    tile_uv(roof)
    layer = roof.data.uv_layers["Roof metres"]
    assert abs((layer.data[0].uv - layer.data[1].uv).length - 4) < 0.001
    assert abs((layer.data[1].uv - layer.data[2].uv).length - math.sqrt(2)) < 0.001
    assert len(seam_caps(roof, mat).data.splines) == 1
    roof.scale.z = 2
    case.assertRaises(ValueError, tile_uv, roof)

    entry = dict(id="T1", height=50, ring=[(-6, 20), (6, 20), (6, 25), (-6, 25)])
    near = windows([entry], 2, observer=(0, 0, 1.7))
    far = windows([entry], 2, observer=(0, -250, 1.7))
    assert len(near.data.polygons) > len(far.data.polygons)
    day = windows([entry], 2, night=False)
    assert all(p.material_index < 4 for p in day.data.polygons)
    assert windows([entry], 2, radius=10) is None
    repeat = windows([entry], 2)
    assert [p.material_index for p in near.data.polygons] == [p.material_index for p in repeat.data.polygons]
    city = skyline((0, 0))
    assert all(v.co.y < 0 for v in city.data.vertices)
    assert any(abs(poly.normal.x) > 0.1 for poly in city.data.polygons)
    assert len(city.children) == 2
    case.assertRaises(ValueError, skyline, (0, 0), distance=float("nan"))

    tree = grove([(0, 0, 7), (2, 2, 5), (1, 1, 10)], 4, variants=1, wind=0.018)
    assert tree.data.users == 3 and abs(max(v.co.z for v in tree.data.vertices) - 1) < 0.001
    gust = tree.data.shape_keys.key_blocks["Wind"]
    assert all((p.co - v.co).length < 1e-6 for p, v in zip(gust.data, tree.data.vertices) if v.co.z < 0.28)
    assert max((p.co - v.co).length for p, v in zip(gust.data, tree.data.vertices)) > 0.01
    case.assertRaises(ValueError, grove, [(1, 1, -1)], 4)
    shrubs = hedge((1, 2), (1, 4), flowers=True)
    assert abs(shrubs.rotation_euler.z - math.pi / 2) < 0.001 and tuple(shrubs.location) == (1, 2, 0)
    lawn = grass_patch((1, 4), (2, 1), density=10)
    assert tuple(lawn.location.xy) == (1, 4)
    case.assertRaises(ValueError, grass_patch, (0, 0), (1, 2), density=100_000)
    case.assertRaises(ValueError, hedge, (0, 0), (0, 0))
    assert dusk(hdri="tex.png")
    assert cloud_bank((0, 0, 56), (300, 200, 45))
    key = golden_hour(elevation=16, azimuth=39, softness=1.1)
    ray = next(n for n in scene.world.node_tree.nodes if n.type == "VECT_MATH" and n.operation == "DISTANCE")
    sky = Vector(ray.inputs[1].default_value)
    assert abs(sky.z - math.sin(math.radians(16))) < 1e-6
    assert abs(math.degrees(math.atan2(sky.x, sky.y)) - 39) < 0.001
    assert (key.rotation_euler.to_matrix().col[2] - sky).length < 0.0001
    case.assertRaises(ValueError, golden_hour, softness=0)
    water = ripples("Pool", fps=24)
    mesh("Pool", [(0, 0, 0.4), (1, 0, 0.4), (0, 1, 0.4)], [(0, 1, 2)], water)
    fountain_obj = fountain((4, 1), radius=8, count=5, fps=24)
    pulse = fountain_obj.data.shape_keys.key_blocks["Pressure"]
    noise = next(n for n in water.node_tree.nodes if n.type == "TEX_NOISE")
    scene.frame_set(0)
    drops = bpy.data.objects["Ballistic spray"]

    def spray_position():
        obj = drops.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return obj.data.points[0].co.copy()

    first_drop = spray_position()
    before = noise.inputs["W"].default_value
    assert pulse.value == 0
    scene.frame_set(7)
    assert pulse.value > 0.99 and noise.inputs["W"].default_value > before
    assert (first_drop - spray_position()).length > 0.01
    assert spray_position().z >= 0.39999
    assert min(p.co.z for p in pulse.data) >= 0.355
    assert all(
        abs(v.co.z - p.co.z) < 1e-6 for v, p in zip(fountain_obj.data.vertices, pulse.data) if v.co.z < 0.445
    )
    case.assertRaises(ValueError, fountain, (0, 0), count=0)


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class LookTest(unittest.TestCase):
    def test_materials_and_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [
                "blender",
                "-b",
                "-t",
                "3",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).resolve()),
            ]
            result = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        check_blender()
    else:
        unittest.main()
