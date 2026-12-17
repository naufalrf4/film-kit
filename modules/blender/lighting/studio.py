"""Small-object studio. Use metres, watts, and scene-linear colours."""

import math

import bpy
from mathutils import Vector


def panel(name, position, target, size, power, tint=(1, 1, 1)):
    if min(size) <= 0 or power < 0 or Vector(position) == Vector(target):
        raise ValueError("Check panel area, power and aim")
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy, data.color = power, tint
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    return obj


def sweep(width, start, bend, radius, top, material, steps=32):
    """Seamless curved floor/wall, with camera on the negative Y side."""
    if width <= 0 or start >= bend or not top > radius > 0 or steps < 3:
        raise ValueError("Invalid studio sweep")
    profile = [(start, 0)]
    for i in range(steps + 1):
        a = i * math.pi / (2 * steps)
        profile.append((bend + radius * math.sin(a), radius * (1 - math.cos(a))))
    profile.append((bend + radius, top))
    data = bpy.data.meshes.new("Cyclorama")
    verts = [(x, y, z) for y, z in profile for x in (-width / 2, width / 2)]
    data.from_pydata(verts, [], [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)])
    data.materials.append(material)
    for polygon in data.polygons:
        polygon.use_smooth = True
    obj = bpy.data.objects.new(data.name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj
