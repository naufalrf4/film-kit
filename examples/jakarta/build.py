"""Run with factory-startup. Arguments: kit, Bandung blender folder, asset cache, hi.map, output."""

import json
import random
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy

kit, adapter, cache, source, dest = map(lambda p: Path(p).resolve(), sys.argv[sys.argv.index("--") + 1 :])
if dest.exists() or not bpy.app.background or bpy.data.filepath:
    raise ValueError("Use a clean background process and new output")
sys.path[:0] = [str(kit), str(adapter), str(Path(__file__).parent)]
from fx import markings
from monument import statue
from people import driver, walker
from shots.traffic import cars
from shots.traffic.forms import light, node

from modules.blender.architecture.city import district
from modules.blender.architecture.facade import finish, skyline, windows
from modules.blender.cameras.camera import rail
from modules.blender.environment.environment import dusk
from modules.blender.environment.grove import grove
from modules.blender.geometry.layout import blocks
from modules.blender.materials.surface import bronze as patinated
from modules.blender.materials.surface import pbr, wet
from modules.blender.traffic.traffic import animate, lane
from modules.blender.vfx.water import fountain, ripples

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start, scene.frame_end = 0, 47
scene.render.resolution_x, scene.render.resolution_y = 540, 960
scene.render.engine = "CYCLES"
dusk(
    hdri=cache / "assets/traffic/modern_buildings_night_1k.hdr",
    rotation=1.73,
    strength=0.53,
    cloud_cover=0.79,
)
data = json.loads(source.read_text())
ring = data["water"][0]
cx, cy = [(min(p[i] for p in ring) + max(p[i] for p in ring)) / 2 for i in range(2)]
center = (cx, cy)
skyline(center)
rng = random.Random(26)
grove(
    [(cx + rng.uniform(-95, 95), cy - rng.uniform(62, 90), rng.uniform(6, 11)) for _ in range(75)],
    22,
    wind=0.006,
)
street = cache / "assets/streets"
wall = pbr(
    "Poured concrete",
    {
        "Base Color": street / "concrete_wall_005_diff_1k.jpg",
        "Height": street / "concrete_wall_005_disp_1k.jpg",
    },
    scale=0.24,
)
district(dict(buildings=data["buildings"], paths=[]), wall, wall)
facade = windows(data["buildings"], 17, observer=(cx, cy + 59, 1.7))
for mat in facade.data.materials:
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if "glass" in mat.name.lower():
        bsdf.inputs["Roughness"].default_value = 0.30
    if bsdf.inputs["Emission Strength"].default_value > 0:
        bsdf.inputs["Emission Strength"].default_value *= 0.61
road = pbr(
    "Asphalt",
    {
        key: cache / "assets/traffic" / f"asphalt_02_{suffix}_2k.jpg"
        for key, suffix in (("Base Color", "diff"), ("Normal", "nor_gl"), ("Roughness", "rough"))
    },
    normal_strength=0.33,
)
wet(road, amount=0.64)
bpy.ops.mesh.primitive_plane_add(size=700)
ground = bpy.context.object
ground.data.materials.append(road)
for uv in ground.data.uv_layers.active.data:
    uv.uv *= 145
paving = pbr(
    "Pavement",
    {
        "Base Color": street / "concrete_pavement_03_diff_1k.jpg",
        "Height": street / "concrete_pavement_03_disp_1k.jpg",
    },
    scale=0.5,
)
blocks("Kerb", (90, 6, 0.15), [(cx, cy + 54, 0)], paving)


def cylinder(name, r, h, x, y, z, mat, n=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=(x, y, z + h / 2))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


bronze = patinated("Patinated bronze", patina=0.642)
gold = finish("Amber", (1, 0.46, 0.12), glow=8)
water = ripples("Pool water", fps=24)
cylinder("Pool", 40, 0.36, cx, cy, 0, paving, 256)
cylinder("Water", 39.55, 0.04, cx, cy, 0.36, water, 256)
for r, h, z in ((6, 0.5, 0.4), (4.4, 0.4, 0.9), (3.8, 0.3, 1.3)):
    cylinder("Plinth", r, h, cx, cy, z, wall)
for x in (-0.97, 0.97):
    blocks("Pedestal", (0.9, 2.1, 8.1), [(cx + x, cy, 1.55)], wall, bevel=0.06)
blocks("Crown", (4.4, 2.6, 0.45), [(cx, cy, 9.62)], wall)
statue(cache, center, bronze)
ochre = finish("Tactile paving", (0.68, 0.36, 0.036), rough=0.55)
blocks(
    "Tactile tile",
    (0.298, 0.3, 0.012),
    [(cx + i * 0.30, cy + 51.52, 0.15) for i in range(-26, 27)],
    ochre,
    bevel=0.003,
)
for row in range(-2, 3):
    blocks(
        "Tactile ridge",
        (0.275, 0.026, 0.009),
        [(cx + i * 0.30, cy + 51.52 + row * 0.055, 0.162) for i in range(-26, 27)],
        ochre,
        bevel=0.003,
    )
fountain(center, radius=16, z=0.4, count=96, light=0.82)
markings(center)
for i in range(48):
    a = i * tau / 48
    x, y = cx + 15 * cos(a), cy + 15 * sin(a)

    if i % 4 == 0:
        light("Pool light", (x, y, 0.61), 100, (0.18, 0.68, 1), 0.55)
for x in (-4, 4):
    light("Monument", (cx + x, cy + 5, 2), 1800, (1, 0.64, 0.31), 2, (cx, cy, 9))
light("Statues", (cx + 4, cy + 6, 16), 1480, (1, 0.73, 0.44), 4, (cx, cy, 13))
light("Rim", (cx - 3, cy - 5, 14), 3770, (0.26, 0.65, 1), 3, (cx, cy, 13))
hero = cars.model(1, "Iron", hero=True)
models = [cars.model(i % 3, c) for i, c in enumerate(("Ivory", "Iron", "Indigo", "Tamarind", "Smoked pearl"))]
for j, (r, speed, count) in enumerate(((42, 5, 20), (45.3, 6.2, 24), (48.6, 7.3, 19))):
    for i, a in enumerate(lane(r, speed, count, 10 + j)):
        close = j == 2 and sin(a) > 0.84 and -20 < r * cos(a) < 5
        chassis = node("Traffic", None)
        body, window = cars.vehicle(hero if close else models[(i + j) % 5], chassis, (0, 0, 0), 0)
        wheels = [w for w in body.children if w.name.startswith("Rolling alloy")]
        for w in wheels:
            w.parent = chassis
        if close:
            driver(cache, body, i % 2 == 0)
            light(
                "Dashboard", (0.39, 0.52, 1.17), 1.4, (0.32, 0.65, 1), 0.24, (0.42, 0.05, 1.25), parent=body
            )
        lamps = []
        if sin(a) > 0.80:
            light("Headlamps", (0, 2.25, 0.55), 70, (1, 0.85, 0.65), 0.6, (0, 5, 0.05), parent=body)
            lamps.append(light("Brake", (0, -2.28, 0.55), 30, (1, 0.012, 0.006), 0.5, parent=body))
        animate(chassis, wheels, center, r, speed, a, 0, 48, 24, variation=0.08, body=body, lamps=lamps)
for i in range(24):
    a = tau * i / 24
    x, y = cx + 51 * cos(a), cy + 51 * sin(a)
    if sin(a) > 0.95:
        continue
    cylinder("Post", 0.07, 7, x, y, 0, bronze, 10)
    cylinder("Luminaire", 0.33, 0.18, x, y, 7, gold, 12)
    light("Lantern", (x, y, 6.7), 510, (1, 0.59, 0.23), 0.5)
walker(cache, cx - 2.08, cy + 52, 0, True, (0.81, 0.34, 0.14), 24, 48)
walker(cache, cx + 2.42, cy + 53, pi, False, (0.12, 0.32, 0.52), 24, 48)
light("Softbox", (cx - 3, cy + 55, 5.2), 460, (1, 0.66, 0.46), 4, (cx, cy + 52, 1))
rail(
    (cx + 0.53, cy + 59.75, 1.60),
    (cx + 0.1, cy + 59.2, 1.72),
    (cx - 0.22, cy + 58.82, 1.93),
    (cx, cy, 4.6),
    0,
    48,
    lens=39,
    ease=0.55,
    f_stop=7.1,
)
scene.camera.data.clip_end = 1200
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 3
scene.cycles.volume_bounces = 1
scene.cycles.sample_clamp_indirect = 4
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.36
scene.frame_set(12)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
