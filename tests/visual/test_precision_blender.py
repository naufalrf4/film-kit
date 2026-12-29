"""Exercise GLB and procedural paths in an isolated Blender process, offline."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def probe():
    import bpy

    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from filmkit.catalog import add

    from modules.forma.exchange import solid

    check = unittest.TestCase()
    scene = bpy.context.scene
    mat = bpy.data.materials.new("Bronze")
    if mat.node_tree is None:
        mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = 0.9
    shader.inputs["Roughness"].default_value = 0.3
    spec = dict(bounds=((-1, -1, 0), (1, 1, 2)), pbr=(0.9, 0.3), genus=0, landmarks=[(1, -1, 2)])

    def cube():
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))
        bpy.context.object.data.materials.append(mat)

    def rejected(path, pattern, **options):
        before = set(scene.objects)
        with check.assertRaisesRegex(ValueError, pattern):
            solid(path, **(spec | options))
        check.assertEqual(before, set(scene.objects))

    def inside_out():
        cube()
        bpy.context.object.data.flip_normals()

    made = solid(None, **spec, build=cube)
    check.assertEqual(made["filmkit_source"], "Blender")
    check.assertEqual(made["filmkit_genus"], 0)
    check.assertNotIn("filmkit_sha256", made)
    rejected(None, "genus", build=cube, genus=1)
    rejected(None, "orientation", build=cube, landmarks=[(0, 0, 1)])
    rejected(None, "metres", build=cube, bounds=((-1000, -1000, 0), (1000, 1000, 2000)))
    rejected(None, "watertight", build=bpy.ops.mesh.primitive_plane_add)
    rejected(None, "outward normals", build=inside_out)
    rejected(None, "PBR", build=lambda: bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1)))
    rejected(None, "Roughness", build=cube, pbr=(0.9, 0.45))
    rejected(None, "builder", sha256="0" * 64, build=cube)
    scene.unit_settings.scale_length = 0.001
    rejected(None, "unit scale", build=cube)
    scene.unit_settings.scale_length = 1

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        glb = folder / "cube.glb"
        bpy.ops.object.select_all(action="DESELECT")
        made.select_set(True)
        bpy.context.view_layer.objects.active = made
        bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True)
        receipt = add(folder / "library", glb, "test fixture", "Film Kit", "own geometry")
        check.assertEqual(receipt, add(folder / "library", glb, "test fixture", "Film Kit", "own geometry"))
        cached = Path(receipt["folder"]) / glb.name
        digest = receipt["sha256"][glb.name]
        result = solid(cached, sha256=digest, **spec)
        check.assertEqual(result["filmkit_source"], "GLB")
        check.assertEqual(result["filmkit_sha256"], digest)
        check.assertEqual(result["filmkit_genus"], 0)
        rejected(cached, "digest", sha256="0" * 64, build=cube)
        rejected(cached, "Metallic", pbr=(0, 0.3))
        rejected(folder / "absent.glb", "local GLB", build=cube)
        truncated = folder / "truncated.glb"
        truncated.write_bytes(glb.read_bytes()[:24])
        rejected(truncated, "header", build=cube)
        bpy.ops.object.select_all(action="DESELECT")
        made.select_set(True)
        result.select_set(True)
        assembly = folder / "assembly.glb"
        bpy.ops.export_scene.gltf(filepath=str(assembly), export_format="GLB", use_selection=True)
        rejected(assembly, "one solid")
    print("PRECISION OK")


class PrecisionTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_solid_round_trip_and_invalid_sources(self):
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
            timeout=90,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-2000:])
        self.assertIn("PRECISION OK", result.stdout)


if __name__ == "__main__":
    probe()
