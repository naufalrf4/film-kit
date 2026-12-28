"""Blender entry point. Pass KIT FONTS OUTPUT.blend after --."""

import sys
from pathlib import Path

import bpy

kit, fonts, output = [Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1 :]]
sys.path[:0] = [str(kit), str(Path(__file__).parent)]
from form import surface
from radio import build

from modules.blender.cameras.camera import rail
from modules.blender.lighting.studio import panel, sweep

if output.exists() or not bpy.app.background or bpy.data.filepath:
    raise ValueError("Use a fresh process and output")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.09, 0.12, 0.16)
scene.render.fps = 24
scene.frame_start, scene.frame_end = 0, 71
scene.render.resolution_x, scene.render.resolution_y = 540, 960
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.4
scene.cycles.max_bounces = 6
scene.view_settings.look = "AgX - Medium High Contrast"
focus = build(fonts)
sweep(3, -1.4, 0.32, 0.27, 1.5, surface("Seamless", (0.028, 0.017, 0.012), 0.13, 0.27, grain=720))
panel("Key", (-0.28, -0.22, 0.42), (0, 0, 0.06), (0.39, 0.15), 5.3, (1, 0.83, 0.65))
panel("Fill", (0.28, -0.34, 0.15), (0, 0, 0.09), (0.14, 0.23), 1.9, (0.72, 0.87, 1))
panel("Rim", (0.18, 0.13, 0.25), (0, 0, 0.07), (0.055, 0.35), 6.6, (1, 0.59, 0.28))
panel("Ceiling", (-0.05, 0.08, 0.48), (0, 0, 0.08), (0.45, 0.055), 1.15, (1, 0.95, 0.86))
panel("Sweep", (-0.2, 0.15, 0.17), (0.04, 0.58, 0.22), (0.21, 0.07), 3.4, (1, 0.52, 0.25))
for frame, point in ((0, (0.053, -0.045, 0.095)), (22, (0.046, -0.043, 0.083)), (58, (0.002, -0.04, 0.079))):
    focus.location = point
    focus.keyframe_insert("location", frame=frame)
rail(
    (0.116, -0.255, 0.115),
    (0.383, -0.438, 0.201),
    (0.165, -0.641, 0.165),
    (0.055, -0.044, 0.085),
    0,
    72,
    aim_end=(0, 0, 0.075),
    lens=59,
    lens_end=49,
    focus=focus,
    f_stop=8,
    ease=1,
)
scene.frame_set(24)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output))
