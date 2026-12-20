"""Measure topology, orientation, dimensions and neutral PBR response before look development."""

import math

import bmesh
from mathutils import Vector


def geometry(obj, bounds, landmarks, genus, tolerance):
    if obj.type != "MESH" or obj.modifiers or obj.data.shape_keys or obj.animation_data:
        raise ValueError("Expected a static mesh with applied modifiers")
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        mesh.transform(obj.matrix_world)
        if not mesh.faces or not all(math.isfinite(v) for vert in mesh.verts for v in vert.co):
            raise ValueError("Invalid solid coordinates")
        # glTF splits vertices at hard normals. Weld only the inspection copy.
        face_count = len(mesh.faces)
        bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=1e-8)
        if (
            len(mesh.faces) != face_count
            or any(not e.is_manifold or not e.is_contiguous for e in mesh.edges)
            or any(not v.is_manifold for v in mesh.verts)
            or any(f.calc_area() <= 0 for f in mesh.faces)
            or not mesh.calc_volume(signed=True) > 0
        ):
            raise ValueError("Check watertightness, face area and outward normals")
        pending = set(mesh.verts)
        stack = [pending.pop()]
        while stack:
            for edge in stack.pop().link_edges:
                for vertex in edge.verts:
                    if vertex in pending:
                        pending.remove(vertex)
                        stack.append(vertex)
        if pending:
            raise ValueError("Expected one connected solid")
        holes = 1 - (len(mesh.verts) - len(mesh.edges) + len(mesh.faces)) // 2
        if genus is not None and holes != genus:
            raise ValueError(f"Expected genus {genus}, got {holes}")
        measured = [tuple(fn(v.co[k] for v in mesh.verts) for k in range(3)) for fn in (min, max)]
        for found, target in zip(measured, bounds, strict=True):
            if len(target) != 3 or not all(abs(a - b) <= tolerance for a, b in zip(found, target)):
                raise ValueError(f"Check metres, origin and Z-up orientation. Bounds {measured}")
        for point in landmarks:
            target = Vector(point)
            if not any((v.co - target).length <= tolerance for v in mesh.verts):
                raise ValueError(f"Missing orientation landmark {point}")
        return holes
    finally:
        mesh.free()


def material(obj, pbr):
    mat = obj.active_material
    if len(obj.material_slots) != 1 or not mat or not mat.node_tree:
        raise ValueError("Expected one PBR material")
    shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not shader or not shader.outputs[0].is_linked:
        raise ValueError("Expected a connected Principled BSDF")
    for field, value in zip(("Metallic", "Roughness"), pbr, strict=True):
        slot = shader.inputs[field]
        if slot.is_linked or not 0 <= value <= 1 or not math.isclose(slot.default_value, value, abs_tol=1e-5):
            raise ValueError(f"Unexpected {field} on {obj.name}")
