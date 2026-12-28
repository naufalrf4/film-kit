"""Build a portable 24-frame catalog study. Blender arguments: LIBRARY OUTPUT.blend."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

kit = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(kit)]
from filmkit.catalog import inventory, pbr_maps

from modules.blender.cameras.camera import rail
from modules.blender.environment.environment import exterior
from modules.blender.lighting.studio import panel, sweep
from modules.blender.materials.surface import pbr
from modules.blender.rendering.quality import configure


def bundle(root, filename, *, verify=True):
    result = inventory(root, filename, verify=verify)
    if result["count"] != 1 or filename not in result["first"][0]["files"]:
        raise ValueError(f"Expected exactly one catalog entry for {filename}")
    row = result["first"][0]
    print("Catalog", row["name"], row["license"], row["source"])
    return Path(row["folder"])


def football(file):
    if bpy.ops.import_scene.gltf(filepath=str(file)) != {"FINISHED"}:
        raise ValueError("glTF import failed")
    (ball,) = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.context.view_layer.update()
    points = [ball.matrix_world @ vertex.co for vertex in ball.data.vertices]
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    if not all(0.21 < extent < 0.23 for extent in high - low):
        raise ValueError("Expected a 22 cm football")
    # Centre the mesh, then seat the actual lowest panel on the ground.
    ball.location -= Vector(((high.x + low.x) / 2, (high.y + low.y) / 2, low.z))


def build(root, output):
    if output.exists() or output.suffix != ".blend" or not bpy.app.background or bpy.data.filepath:
        raise ValueError("Use a fresh background Blender process and unused .blend path")
    model = bundle(root, "dirty_football_1k.gltf")
    studio = bundle(root, "studio_small_08_1k.exr")
    plate = bundle(root, "metal_plate_diff_1k.png", verify=False)  # pbr_maps verifies the bundle.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    football(model / "dirty_football_1k.gltf")
    floor = pbr("Brushed plate", pbr_maps(plate), scale=2, height_m=0.00055)
    sweep(2, -1, 0.36, 0.24, 1.2, floor)
    exterior(energy=0, sky_strength=0.22, hdri=studio / "studio_small_08_1k.exr")
    aim = (0, 0, 0.098)
    panel("Softbox", (-0.24, -0.19, 0.4), aim, (0.23, 0.18), 4.25, (1, 0.87, 0.76))
    panel("Cool strip", (0.22, -0.06, 0.24), aim, (0.058, 0.32), 1.2, (0.42, 0.66, 1))
    panel("Warm rim", (0.08, 0.24, 0.31), aim, (0.25, 0.085), 4, (1, 0.42, 0.16))
    focus = bpy.data.objects.new("Near seam", None)
    bpy.context.scene.collection.objects.link(focus)
    focus.location = (0, -0.075, 0.12)
    rail(
        (-0.08, -0.60, 0.17),
        (0, -0.57, 0.15),
        (0.08, -0.55, 0.12),
        aim,
        0,
        24,
        lens=66,
        focus=focus,
        f_stop=13,
    )
    scene = configure(
        dict(
            width=320,
            height=320,
            fps=24,
            render=dict(engine="CYCLES", device="CPU", samples=24, threshold=0.015, seed=17),
        )
    )
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.frame_start, scene.frame_end = 0, 23
    scene.frame_set(12)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.cycles.max_bounces = 5
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


if __name__ == "__main__":
    library, target = sys.argv[sys.argv.index("--") + 1 :]
    build(Path(library).expanduser(), Path(target).resolve())
