"""Metred mapping for sloping roof panels and raised ridge caps."""

import math

import bpy
from mathutils import Vector


def tile_uv(obj):
    """Project each roof slope into a dedicated UV layer. Apply scale first."""
    if obj.type != "MESH" or any(abs(s - 1) > 1e-5 for s in obj.scale):
        raise ValueError("Roof must be a mesh with applied scale")
    data = obj.data
    uv = data.uv_layers.get("Roof metres") or data.uv_layers.new(name="Roof metres")
    z = Vector((0, 0, 1))
    for poly in data.polygons:
        if not poly.area:
            raise ValueError("Check roof for degenerate panels")
        along = z.cross(poly.normal)
        if along.length < 1e-5:
            along = Vector((1, 0, 0))
        else:
            along.normalize()
        slope = poly.normal.cross(along)
        for index in poly.loop_indices:
            p = data.vertices[data.loops[index].vertex_index].co
            uv.data[index].uv = (p.dot(along), p.dot(slope))
    return obj


def seam_caps(obj, mat, *, radius=0.09):
    """Cap hips and crests where adjoining slopes face distinct compass bearings."""
    if radius <= 0 or not math.isfinite(radius):
        raise ValueError("Expected a positive ridge radius")
    sides = {}
    for poly in obj.data.polygons:
        if abs(poly.normal.z) < 0.01 or abs(poly.normal.z) > 0.99999:
            continue
        direction = poly.normal.xy.normalized()
        for edge in poly.edge_keys:
            sides.setdefault(edge, []).append(direction)
    hips = [edge for edge, pair in sides.items() if len(pair) == 2 and pair[0].dot(pair[1]) < 0.84]
    if not hips:
        return None
    data = bpy.data.curves.new("Raised ridge caps", "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    data.use_fill_caps = True
    data.materials.append(mat)
    for edge in hips:
        spline = data.splines.new("POLY")
        spline.points.add(1)
        for point, index in zip(spline.points, edge):
            point.co = (*obj.data.vertices[index].co, 1)
    caps = bpy.data.objects.new("Raised ridge caps", data)
    bpy.context.scene.collection.objects.link(caps)
    caps.parent = obj
    return caps
