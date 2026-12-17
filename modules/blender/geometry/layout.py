import random

import bpy


def blocks(name, size, centers, material, *, seed=0, height_variation=0, bevel=0.015):
    """Linked mesh instances. Centers are XY and base Z, not mid-height."""
    if min(size) <= 0 or not 0 <= height_variation < 1 or not 0 <= bevel < min(size) / 2:
        raise ValueError("Invalid block dimensions")
    rng = random.Random(seed)
    x, y, h = size
    mesh = bpy.data.meshes.new(name)
    vertices = [(u * x / 2, v * y / 2, z) for z in (0, h) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    result = []
    for point in centers:
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = point
        obj.scale.z = 1 + rng.uniform(-height_variation, height_variation)
        if bevel:
            edge = obj.modifiers.new("Edge", "BEVEL")
            edge.width, edge.segments = bevel, 3
        result.append(obj)
    return result
