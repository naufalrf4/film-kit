"""UV-anchored, deformable cloth. Numeric color inputs are scene-linear."""

from math import isfinite

import bpy


def cloth(name, color, *, repeats=180, depth_m=0.00012, sheen=0.24):
    """Woven yarns, broad dye variation and grazing fibres on one UV tile."""
    if (
        not isinstance(color, (tuple, list))
        or len(color) != 3
        or any(not isfinite(c) or not 0 <= c <= 1 for c in color)
        or not 0 <= sheen <= 1
        or not 1 <= repeats <= 4000
        or not 0 < depth_m <= 0.005
    ):
        raise ValueError("Use a linear RGB tint, positive weave frequency and fine relief")
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    tree = mat.node_tree
    node = tree.nodes.new
    link = tree.links.new
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs["Sheen Weight"].default_value = sheen
    shader.inputs["Sheen Roughness"].default_value = 0.62
    uv = node("ShaderNodeTexCoord").outputs["UV"]
    dye = node("ShaderNodeTexNoise")
    link(uv, dye.inputs["Vector"])
    dye.inputs["Scale"].default_value = 9
    dye.inputs["Detail"].default_value = 4
    tint = node("ShaderNodeMixRGB")
    tint.inputs[1].default_value = tuple(c * 0.74 for c in color) + (1,)
    tint.inputs[2].default_value = tuple(c * 1.24 for c in color) + (1,)
    link(dye.outputs["Fac"], tint.inputs[0])
    link(tint.outputs[0], shader.inputs["Base Color"])
    rough = node("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.43
    rough.inputs["To Max"].default_value = 0.73
    link(dye.outputs["Fac"], rough.inputs[0])
    link(rough.outputs[0], shader.inputs["Roughness"])
    thread = node("ShaderNodeMath")
    thread.operation = "MULTIPLY"
    for i, axis in enumerate("XY"):
        wave = node("ShaderNodeTexWave")
        wave.bands_direction = axis
        wave.inputs["Scale"].default_value = repeats * (1 if not i else 0.89)
        wave.inputs["Distortion"].default_value = 0.4
        link(uv, wave.inputs["Vector"])
        link(wave.outputs["Fac"], thread.inputs[i])
    bump = node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = depth_m
    bump.inputs["Strength"].default_value = 0.39
    link(thread.outputs[0], bump.inputs["Height"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat
