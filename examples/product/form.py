"""Machined parts for the original studio prop, dimensions in metres."""

import math

import bpy
from mathutils import Vector


def surface(name, color, metal=0, rough=0.38, *, coat=0, grain=0, glow=0):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    if grain:
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 2
        tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs[0])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.035 / grain
        bump.inputs["Strength"].default_value = 0.45
        tree.links.new(noise.outputs[0], bump.inputs["Height"])
        tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])
        ramp = tree.nodes.new("ShaderNodeMapRange")
        ramp.inputs["To Min"].default_value = max(0.02, rough - 0.13)
        ramp.inputs["To Max"].default_value = min(1, rough + 0.13)
        tree.links.new(noise.outputs[0], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], bsdf.inputs["Roughness"])
    return mat


def mesh(name, location, verts, faces, mat, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if bevel:
        mod = obj.modifiers.new("Machined edges", "BEVEL")
        mod.width, mod.segments, mod.harden_normals = bevel, 4, True
        mod = obj.modifiers.new("Weighted faces", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
    return obj


def bezel(name, location, dims, radius, mat, bevel=0.0002):
    """Extruded rounded rectangle in the XZ plane."""
    w, d, h = dims
    if not 0 < radius <= min(w, h) / 2:
        raise ValueError(name)
    profile = []
    for j, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(13):
            a = math.pi / 2 * (j + k / 12)
            profile.append(
                (sx * (w / 2 - radius) + radius * math.cos(a), sz * (h / 2 - radius) + radius * math.sin(a))
            )
    n = len(profile)
    verts = [(x, y, z) for y in (-d / 2, d / 2) for x, z in profile]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return mesh(name, location, verts, faces, mat, bevel)


def dial(name, location, radius, depth, mat, bevel=0.00022, teeth=0):
    count = 4 * teeth if teeth else 96
    ring = []
    for i in range(count):
        a = math.tau * i / count
        r = radius - (0.00032 if teeth and i % 4 == 0 else 0)
        ring.append((r * math.cos(a), r * math.sin(a)))
    verts = [(x, y, z) for y in (-depth / 2, depth / 2) for x, z in ring]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    faces += [(i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count)]
    return mesh(name, location, verts, faces, mat, bevel)


def rod(name, a, b, radius, mat):
    vec = Vector(b) - Vector(a)
    obj = dial(name, (Vector(a) + Vector(b)) / 2, radius, vec.length, mat, radius * 0.16)
    obj.rotation_euler = vec.to_track_quat("Y", "Z").to_euler()
    return obj


def print_on(name, font, text, pos, size, mat, spacing=1):
    face = bpy.data.curves.new(name, "FONT")
    face.body, face.font, face.size, face.space_character = text, font, size, spacing
    face.align_x, face.align_y = "CENTER", "CENTER"
    face.materials.append(mat)
    obj = bpy.data.objects.new(name, face)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler.x = math.pi / 2
    return obj
