"""Create a small calibration scene in a fresh Blender background process."""

import argparse
import sys
from pathlib import Path

import bpy

root = Path.cwd()
sys.path[:0] = [str(root), str(Path(__file__).resolve().parents[3])]
from modules.blender.cameras.camera import coverage, dolly
from modules.blender.environment.environment import dusk
from modules.blender.geometry.layout import blocks
from modules.blender.materials.surface import stone

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("shot")
parser.add_argument("output", type=Path)
parser.add_argument("--cut")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
path = args.output.resolve()
if not bpy.app.background or bpy.data.filepath or path.exists() or path.suffix != ".blend":
    raise ValueError("Start with --factory-startup and choose an unused .blend path")
from filmkit.plan import read

spec = read(root, args.cut)
shot = next(s for s in spec["shots"] if s["id"] == args.shot)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
dusk(strength=0.64)
scene.render.resolution_x, scene.render.resolution_y = spec["width"], spec["height"]
scene.render.fps = spec["fps"]
scene.render.fps_base = 1
scene.render.resolution_percentage = 100
scene.frame_start, scene.frame_end = shot["in"], shot["out"] - 1
floor = stone("Rain", (0.05, 0.06, 0.08), scale=1, roughness=(0.025, 0.32))
wall = stone("Basalt", (0.19, 0.16, 0.13), relief=0.008)
blocks(
    "Tile",
    (1.98, 1.98, 0.12),
    [(x, y, -0.12) for x in range(-6, 7, 2) for y in range(-8, 15, 2)],
    floor,
    bevel=0.006,
)
pillars = blocks(
    "Pier",
    (0.85, 0.85, 5),
    [(x, y, 0) for x in (-2, 2) for y in range(-4, 12, 2)],
    wall,
    seed=spec["render"]["seed"],
    height_variation=0.16,
)
assert all(p.data == pillars[0].data for p in pillars)
blocks("Portal", (3, 0.5, 4), [(0, 10, 0)], wall)
for x in (-1.65, 1.65):
    light = bpy.data.lights.new("Amber", "POINT")
    light.energy, light.color, light.shadow_soft_size = 650, (1, 0.32, 0.075), 0.4
    obj = bpy.data.objects.new("Amber", light)
    scene.collection.objects.link(obj)
    obj.location = (x, 8.6, 1)
if "camera" in shot:
    coverage(shot, (0, 9, 1.8))
else:
    dolly((0.4, -6, 1.35), (0, -3, 1.15), (0, 9, 1.8), shot["in"], shot["out"], lens=32)
scene.frame_set(shot["in"])
bpy.ops.wm.save_as_mainfile(filepath=str(path))
