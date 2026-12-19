"""Build a flat GIS inspection scene. Arguments: local.json new.blend."""

import json
import sys
from pathlib import Path

import bpy

root = Path.cwd()
sys.path[:0] = [str(root), str(Path(__file__).resolve().parents[3])]
from modules.blender.architecture.city import district
from modules.blender.cameras.camera import dolly
from modules.blender.environment.environment import exterior
from modules.blender.materials.surface import stone

source, target = map(Path, sys.argv[sys.argv.index("--") + 1 :])
if not bpy.app.background or bpy.data.filepath or target.exists() or target.suffix != ".blend":
    raise ValueError("Use --factory-startup and an unused .blend path")
data = json.loads(source.read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
district(data, stone("Wall", (0.45, 0.38, 0.28)), stone("Road", (0.045, 0.05, 0.06)))
bpy.ops.mesh.primitive_plane_add(size=11000)
bpy.context.object.data.materials.append(stone("Ground", (0.1, 0.13, 0.08)))
exterior()
dolly((65, -180, 360), (45, -145, 310), (0, 0, 2), 0, 75, lens=30)
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
