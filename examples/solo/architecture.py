"""Interpret two survey footprints. Accept KIT ASSETS MAP OUTPUT [GRASS_BUNDLE [ACTOR_ADAPTER]]."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

kit, assets, source, output, *extra = [Path(x).resolve() for x in sys.argv[sys.argv.index("--") + 1 :]]
sys.path[:0] = [str(kit), str(Path(__file__).parent)]
from modules.blender.architecture.city import district, mesh
from modules.blender.architecture.facade import finish, windows
from modules.blender.cameras.camera import dolly
from modules.blender.environment.environment import exterior, golden_hour, haze
from modules.blender.environment.grove import grove
from modules.blender.materials.surface import pbr, stone

if output.exists() or not bpy.app.background or bpy.data.filepath:
    raise ValueError("Use factory startup and an unused path")
data = json.loads(source.read_text())
solo = "Mangkunegaran" in data["title"]
hero = next(b for b in data["buildings"] if b["id"] == ("636445596" if solo else "121870309"))
data["buildings"].remove(hero)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 540, 960
scene.render.fps = 24
scene.frame_start, scene.frame_end = 0, 47


def texture(key, scale):
    return pbr(
        key,
        {
            label: assets / "streets" / f"{key}_{part}_1k.jpg"
            for label, part in (("Base Color", "diff"), ("Height", "disp"))
        },
        scale=scale,
    )


def plant(points, seed):
    # Keep the canopy radius away from the bounds of mapped buildings.
    bounds = []
    for item in data["buildings"] + [hero]:
        xs, ys = zip(*item["ring"])
        bounds.append((min(xs), max(xs), min(ys), max(ys)))

    def clear(x, y, h):
        margin = 0.48 * h
        return not any(a - margin < x < b + margin and c - margin < y < d + margin for a, b, c, d in bounds)

    grove([p for p in points if clear(*p)], seed)


def tiers(name, ring, layers, mat):
    mid = sum(ring, Vector((0, 0))) / len(ring)
    n = len(ring)
    coords, faces = [], []
    for index, (fraction, z) in enumerate(layers):
        k = len(coords)
        coords.extend((*mid.lerp(p, fraction), z) for p in ring)
        if index:
            for i in range(n):
                j = (i + 1) % n
                faces.append((k - n + i, k - n + j, k + j, k + i))
    faces.append(tuple(range(k, k + n)))
    return mesh(name, coords, faces, mat)


wall = texture("concrete_wall_005", 0.25)
road = texture("asphalt_02", 0.3)
district(data, wall, road)
windows(data["buildings"], 73, 145, night=False)
bpy.ops.mesh.primitive_plane_add(size=2000)
if extra:
    from filmkit.catalog import pbr_maps

    tiles = json.loads((extra[0] / "record.json").read_text())["asset"]["dimensions_mm"]
    repeats = 2000 / (tiles[0] / 1000)
    turf = pbr("Lawn", pbr_maps(extra[0]), scale=repeats, normal_strength=0.34)
    bsdf = turf.node_tree.nodes["Principled BSDF"]
    tint = turf.node_tree.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 0.86
    tint.inputs[2].default_value = (0.83, 1.06, 0.49, 1)
    turf.node_tree.links.new(bsdf.inputs["Base Color"].links[0].from_socket, tint.inputs[1])
    turf.node_tree.links.new(tint.outputs[0], bsdf.inputs["Base Color"])
else:
    turf = stone("Grass", (0.075, 0.115, 0.035), scale=1.8, roughness=(0.58, 0.86), relief=0.012)
bpy.context.object.data.materials.append(turf)
terracotta = stone("Roof", (0.24, 0.073, 0.033), scale=7)
for item in data["buildings"]:
    ring = [Vector(p) for p in item["ring"]]
    if len(ring) == 4 and item["height"] < 12 and min(p.length for p in ring) < 185:
        h = item["height"]
        tiers("Roof", ring, [(1.04, h), (0.56, h + 1.5), (0.22, h + 2.4)], terracotta)
if solo:
    from pendhapa import build

    visitor = None
    if len(extra) > 1:
        sys.path.append(str(extra[1]))
        from shots.delivery.actors import Actor

        visitor = Actor(
            assets.parent,
            "Visitor",
            female=True,
            shirt="shirt",
            hair="ponytail01",
            color=(0.72, 0.18, 0.049),
            detail=False,
        )
    build(hero["ring"], visitor)
    plant([(x, y, 11 + math.sin(y) * 3) for x in (-46, 55) for y in range(-12, 66, 10)], 14)
else:
    district(dict(buildings=[hero], paths=[]), texture("precast_concrete_wall", 0.16), road)
    windows([hero], 117, night=False)
    glass = finish("Ribbon", (0.04, 0.13, 0.21), metal=0.68, rough=0.14)
    rail = finish("Aluminium", (0.58, 0.62, 0.66), metal=0.47)
    ring = [Vector(p) for p in hero["ring"]]
    for i in range(11):
        z = 3.2 * i
        tiers("Spandrel", ring, [(1.024, z + 0.12), (1.024, z + 0.74)], glass)
        tiers("Rim", ring, [(1.027, z + 0.74), (1.027, z + 0.9)], rail)
    plant([(41, y, 9 + math.cos(y) * 3) for y in range(-54, 42, 10)], 41)
    dolly((116, -126, 154), (107, -120, 142), (0, -10, 17), 0, 48, lens=41)
plant([(x, 115 + math.sin(x) * 9, 14 + math.cos(x) * 5) for x in range(-130, 150, 7)], 22)
if solo:
    golden_hour(elevation=14, azimuth=34, energy=6.3, fill=1.05, cloud_cover=0.62, softness=1.05)
else:
    exterior(elevation=31, azimuth=130, energy=6.4, sky_strength=0.09)
scene.view_settings.exposure = 0 if solo else -0.2
haze((0, 0, 43), (630, 630, 130), density=0.00038)
scene.render.engine = "CYCLES"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 3
scene.cycles.volume_bounces = 1
scene.cycles.sample_clamp_indirect = 4
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.37
scene.frame_set(24)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output))
