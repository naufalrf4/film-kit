"""blender -b --factory-startup --disable-autoexec -t 2 -P build.py -- NEW.blend [--glb PART.glb]"""

import argparse
import sys
from pathlib import Path

import bpy

here = Path(__file__).resolve().parent
kit = here.parents[1]
sys.path[:0] = [str(here), str(here.parent / "product"), str(kit)]
from form import surface
from instrument import build

from modules.blender.cameras.camera import rail
from modules.blender.lighting.studio import panel

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
parser.add_argument("--glb", type=Path, help="Use a Forma part. Omit for the Blender lathe.")
parser.add_argument("--sha256", help="Expected GLB digest from the approved catalog receipt.")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
output = args.output.absolute()
if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise ValueError("Start a fresh background Blender process with --factory-startup")
if output.suffix != ".blend" or output.is_symlink() or output.exists():
    raise ValueError("Choose an unused .blend path")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Meridian"
scene.world = bpy.data.worlds.new("Ambient")
scene.world.color = (0.10, 0.12, 0.17)
scene.render.engine = "CYCLES"
scene.render.fps = 24
scene.frame_start, scene.frame_end = 0, 71
scene.render.resolution_x, scene.render.resolution_y = 720, 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "16"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.max_bounces = 5
scene.cycles.use_denoising = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.35
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
build(args.glb, args.sha256)

bpy.ops.mesh.primitive_plane_add(size=2)
floor = bpy.context.object
floor.name = "Slate"
slate = surface("Deep petrol", (0.002, 0.0075, 0.011), 0, 0.82, grain=2100)
slate.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.085
floor.data.materials.append(slate)
aim = (0, -0.0007, 0.008)
panel("Window", (-0.088, -0.018, 0.158), aim, (0.101, 0.123), 0.62, (1, 0.875, 0.725))
panel("Cool edge", (0.115, 0.07, 0.075), aim, (0.035, 0.158), 0.49, (0.56, 0.84, 1))
panel("Warm edge", (-0.038, 0.104, 0.055), aim, (0.131, 0.018), 0.29, (1, 0.68, 0.41))
panel("Strip", (0.065, -0.119, 0.048), aim, (0.016, 0.145), 0.135, (1, 0.91, 0.83))
rail((0.020, -0.169, 0.265), (0.058, -0.163, 0.266), (0.082, -0.131, 0.274), aim, 0, 72, lens=74, lens_end=76)
scene.frame_set(36)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output))
