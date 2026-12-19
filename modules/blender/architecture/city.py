"""Static blockout. Keep batches spatially small when authoring a moving camera."""

import math

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


def mesh(name, verts, faces, material):
    if not faces:
        return None
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def district(data, wall, asphalt):
    verts, faces = [], []
    for entry in data["buildings"]:
        ring = entry["ring"]
        area = sum(a * d - b * c for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]))
        if not area:
            raise ValueError(f"Degenerate footprint {entry['id']}")
        if area < 0:
            ring = ring[::-1]
        n, base = len(ring), len(verts)
        for z in (0, entry["height"]):
            verts.extend((x, y, z) for x, y in ring)
        roof = tessellate_polygon([[Vector(p) for p in ring]])
        if len(roof) != n - 2:
            raise ValueError(f"Invalid roof {entry['id']}")
        faces.extend(tuple(base + n + i for i in tri) for tri in roof)
        for i in range(n):
            left, right = base + i, base + (i + 1) % n
            faces.append((left, right, right + n, left + n))
    for ring in data.get("water", []):
        polygons = tessellate_polygon([[Vector(p) for p in ring]])
        mat = bpy.data.materials.new("Water")
        if mat.node_tree is None:
            mat.use_nodes = True
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.025, 0.16, 0.18, 1)
        mesh("Water", [(x, y, 0.03) for x, y in ring], polygons, mat)
    buildings = mesh("Buildings", verts, faces, wall)
    verts, faces = [], []
    for tri in data.get("road_faces", []):
        base = len(verts)
        verts.extend((x, y, 0.01) for x, y in tri)
        a, b, c = map(Vector, tri)
        order = (0, 1, 2) if (b - a).cross(c - a) > 0 else (0, 2, 1)
        faces.append(tuple(base + i for i in order))
    for road in [] if faces else data["paths"]:
        for (x, y), (u, v) in zip(road["points"], road["points"][1:]):
            length = math.hypot(u - x, v - y)
            if not length:
                continue
            k = road["width"] / (2 * length)
            dx, dy = (y - v) * k, (u - x) * k
            base = len(verts)
            verts.extend(
                [
                    (x - dx, y - dy, 0.01),
                    (u - dx, v - dy, 0.01),
                    (u + dx, v + dy, 0.01),
                    (x + dx, y + dy, 0.01),
                ]
            )
            faces.append(tuple(range(base, base + 4)))
    return buildings, mesh("Roads", verts, faces, asphalt)
