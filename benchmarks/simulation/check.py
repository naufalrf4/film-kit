"""Check the packaged keys in a reopened local study. The worker only needs the Blend and stamp."""

import json
import sys
from pathlib import Path

import bpy

kit = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(kit))
from filmkit.plan import bake_stamps, read

from modules.blender.rendering.quality import verify_bake
from modules.blender.simulation.rigid import audit

root = Path(bpy.data.filepath).parent
spec = read(root)
shot = spec["shots"][0]
scene = bpy.context.scene
verify_bake(scene, bake_stamps(root, spec, shot))
print("RIGID REPLAY", json.dumps(audit(scene, root, spec, shot)))
