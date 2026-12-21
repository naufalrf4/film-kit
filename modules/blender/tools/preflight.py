"""Reject unportable Blender scenes before staging them."""

import json
import sys
from pathlib import Path

import bpy

scene = bpy.context.scene
if (
    not scene.camera
    or (scene.sequence_editor and scene.sequence_editor.strips_all)
    or bpy.data.sounds
    or bpy.data.texts
):
    raise ValueError("Use a camera scene without sequencer, sounds or text blocks")
if "--" in sys.argv:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from modules.blender.rendering.quality import verify_bake

    verify_bake(scene, json.loads(sys.argv[sys.argv.index("--") + 1]))
if any(n.type == "OUTPUT_FILE" for group in bpy.data.node_groups for n in group.nodes):
    raise ValueError("Remove compositor file outputs")

# Unassigned and damaged textures can evade the external-path check.
groups = [*bpy.data.node_groups]
for owner in (*bpy.data.materials, *bpy.data.worlds):
    if owner.node_tree:
        groups.append(owner.node_tree)
checked = set()
for group in groups:
    for node in group.nodes:
        if node.type not in {"TEX_IMAGE", "TEX_ENVIRONMENT"} or not any(
            out.is_linked for out in node.outputs
        ):
            continue
        image = node.image
        if image is None:
            raise ValueError(f"Missing texture on {group.name}/{node.name}")
        if image in checked:
            continue
        checked.add(image)
        if image.source in {"SEQUENCE", "MOVIE"}:
            raise ValueError(f"Bake image sequences and movies before shipping: {image.name}")
        if not image.packed_files and image.source != "GENERATED":
            raise ValueError(f"Texture is not packed: {image.name}")
        if min(image.size) < 1:
            raise ValueError(f"Unreadable image: {image.name}")
paths = [p for p in bpy.utils.blend_paths(absolute=True, packed=False) if p]
if paths or bpy.data.libraries:
    raise ValueError("Pack external resources and make libraries local before staging")
print("Checked images", len(checked))
print("Portable scene", bpy.app.version_string)
