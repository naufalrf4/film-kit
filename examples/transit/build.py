"""Blok M station study. Run with KIT MAP_WITH_TRACKS FONTS OUTPUT."""

import json
import math
import sys
from pathlib import Path

import bpy

kit, source, fonts, output = [Path(x).resolve() for x in sys.argv[sys.argv.index("--") + 1 :]]
sys.path[:0] = [str(kit), str(kit / "examples/product"), str(Path(__file__).parent)]
import station
import vehicle
from form import surface

from modules.blender.architecture.city import district
from modules.blender.cameras.camera import rail
from modules.blender.environment.environment import golden_hour, haze
from modules.blender.lighting.studio import panel
from modules.blender.materials.surface import stone


def crossing(points, northing):
    """Interpolate at a platform cross section. Positive tangent always points north."""
    for left, right in zip(points, points[1:]):
        (x, y), (u, v) = sorted((left, right), key=lambda p: p[1])
        if y <= northing < v:
            return x + (northing - y) * (u - x) / (v - y), -math.atan2(u - x, v - y)
    raise ValueError("Rail geometry does not cross the station")


if output.exists() or not bpy.app.background or bpy.data.filepath:
    raise ValueError("Use factory startup and an unused output path")
data = json.loads(source.read_text())
tracks = {track["id"]: track["points"] for track in data["tracks"]}
buildings = {building["id"]: building["ring"] for building in data["buildings"]}
platform = buildings["661773063"]
rail_height = 14.6  # Art direction. An OSM layer gives ordering, not elevation.
northing = -28.0
cuts = [crossing(tracks[key], northing) for key in ("898547116", "512998830", "898547118")]
west, angle = cuts[0]
centres = [(x - west) * math.cos(angle) for x, _ in cuts]
if min(b - a for a, b in zip(centres, centres[1:])) < 4:
    raise ValueError("Inspect revised track ordering and island widths")
extents = [y - northing for _, y in platform]
start, stop = min(extents), max(extents)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.frame_start, scene.frame_end = 0, 47
scene.render.fps = 24
font = bpy.data.fonts.load(str(fonts / "NotoSans-Medium.ttf"))
steel = surface("Satin truss", (0.52, 0.53, 0.55), 0.54, 0.35, grain=100)
floor = surface("Brushed stone", (0.20, 0.22, 0.245), 0.14, 0.25, grain=93)
ivory = surface("Canopy", (0.66, 0.64, 0.59), 0.12, 0.48, grain=88)
concrete = stone("Poured", (0.29, 0.27, 0.244), scale=5, roughness=(0.49, 0.82), relief=0.003)
station.platform(start, stop, centres, floor, concrete)
station.canopy(start, stop, ivory, steel)
vehicle.arrive(vehicle.build(font), scene.render.fps, 41)
panel("Open sky", (-2, -4.5, 4.88), (0.25, 0, 2.55), (4.6, 1.38), 245, (0.68, 0.83, 1))
panel("Warm bounce", (3.74, -2.32, 3.98), (0.8, 1, 2.44), (1.09, 4.2), 188, (1, 0.74, 0.49))
rail(
    (2.16, -7.25, 2.81), (2.23, -6.92, 2.72), (2.32, -6.32, 2.7), (-0.84, 0, 2.52), 0, 48, lens=28, f_stop=4.5
)
root = bpy.data.objects.new("Blok M western platform", None)
for obj in list(scene.objects):
    if obj.parent is None:
        obj.parent = root
scene.collection.objects.link(root)
root.location = (west, northing, rail_height)
root.rotation_euler.z = angle
data["buildings"] = [b for b in data["buildings"] if b["id"] != "661773063"]
district(data, concrete, floor)
station.mall(buildings["121870309"], font, steel, rail_height)
golden_hour(elevation=18, azimuth=7, energy=7.2, fill=1.62, cloud_cover=0.51)
haze((18, 0, 23), (280, 300, 90), density=0.00052)
scene.render.engine = "CYCLES"
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.38
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 6
scene.cycles.volume_bounces = 1
scene.cycles.sample_clamp_indirect = 4
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.07
scene.frame_set(32)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output))
