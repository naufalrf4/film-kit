"""Prepare one diagnostic pass of the packed Solo study, before checkpoint.py."""

import math
import sys

import bpy


def base_coat(material):
    """Keep authored metals and coatings. Suppress grain, joints and wear on this pass."""
    tree = material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    color = bsdf.inputs["Base Color"]
    source = color.links[0].from_node
    if source.type == "TEX_BRICK":
        sockets = source.inputs["Color1"], source.inputs["Color2"]
    elif source.type == "MIX_RGB":
        sockets = source.inputs[1], source.inputs[2]
    else:
        raise ValueError(f"Inspect the revised base material: {material.name}")
    color.default_value = tuple((a + b) / 2 for a, b in zip(*(s.default_value for s in sockets)))
    for name in ("Base Color", "Roughness", "Normal"):
        for link in list(bsdf.inputs[name].links):
            tree.links.remove(link)
    bsdf.inputs["Roughness"].default_value = 0.39


def isolate(stage):
    scene = bpy.context.scene
    if not bpy.app.background or not bpy.data.filepath or "Pendhapa" not in scene.objects:
        raise ValueError("Open the saved Solo benchmark in a fresh background process")
    scene.cycles.device = "CPU"
    if stage == "lighting":
        return
    for obj in scene.objects:
        kind = obj.name.split(".")[0]
        if obj.type == "LIGHT":
            obj.hide_render = True
        if stage not in {"sky", "scatter"} and kind in {"Canopy", "Clipped hedge", "Grass patch"}:
            obj.hide_render = True
        if stage in {"clay", "wire", "material", "wear"} and kind in {"Buildings", "Roads", "Roof", "Facade"}:
            obj.hide_render = True
    lamp = bpy.data.materials["Opal glass"].node_tree.nodes["Principled BSDF"]
    lamp.inputs["Emission Strength"].default_value = 0
    if stage == "sky":
        return
    scene.objects["Aerial perspective"].hide_render = True
    scene.world = bpy.data.worlds.new("Neutral sky")
    scene.world.color = (0.35, 0.35, 0.35)
    sun = scene.objects["Late sun"]
    sun.hide_render = False
    sun.data.energy, sun.data.color, sun.data.angle = 2.3, (1, 1, 1), math.radians(6)
    sun.rotation_euler = (math.radians(46), 0, math.radians(-31))
    if stage in {"material", "wear"}:
        ground = bpy.data.materials.new("Neutral ground")
        ground.diffuse_color = (0.25, 0.25, 0.25, 1)
        for name in ("Plane", "Drive", "Edging"):
            scene.objects[name].data.materials[0] = ground
    if stage == "material":
        for name in ("Tratag", "Eaves", "Tosan", "Posts", "Seam caps", "Sirap"):
            base_coat(bpy.data.materials[name])


if __name__ == "__main__":
    isolate(sys.argv[sys.argv.index("--") + 2])
