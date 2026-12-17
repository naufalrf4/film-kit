"""Conservative camera coverage, evaluated mesh integrity and material review priorities."""

from array import array
from collections import defaultdict
from hashlib import sha256
from math import isfinite

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .graph import inspect

GEOMETRY = {"MESH", "FONT", "CURVE", "SURFACE", "CURVES", "META", "VOLUME", "POINTCLOUD", "GREASEPENCIL"}


def _area(scene, camera, obj, matrix):
    """Use the full frame for unknown or near-plane crossing bounds. Occlusion is not a cull."""
    if all(tuple(p) == (-1, -1, -1) for p in obj.bound_box):
        return 1.0
    pts = [world_to_camera_view(scene, camera, matrix @ Vector(p)) for p in obj.bound_box]
    if not all(isfinite(x) for p in pts for x in p):
        raise ValueError(f"Nonfinite bounds for {obj.name}")
    x, y, z = zip(*pts)
    if min(z) > camera.data.clip_end or max(z) < camera.data.clip_start:
        return 0
    if min(z) <= camera.data.clip_start:
        return 1.0

    def extent(a):
        return max(0, min(1, max(a)) - max(0, min(a)))

    return extent(x) * extent(y)


def _geometry(mesh):
    """Record only polygon slots that survive deformation and render masks."""
    slots = defaultdict(list)
    issues = set()
    edges = set()
    volume = 0.0
    for poly in mesh.polygons:
        slots[poly.material_index].append(poly.index)
        if not isfinite(poly.area) or poly.area <= 1e-13 or not 0.99 <= poly.normal.length <= 1.01:
            issues.add("degenerate_face_or_normal")
        loop = list(poly.vertices)
        if loop:
            volume += poly.area * poly.normal.dot(mesh.vertices[loop[0]].co) / 3
        for pair in zip(loop, loop[1:] + loop[:1]):
            if pair in edges:
                issues.add("check_winding_or_nonmanifold")
            edges.add(pair)
    if volume < -1e-12 and all((j, i) in edges for i, j in edges):
        issues.add("inward_closed_normals")
    return slots, sorted(issues)


def _uv(mesh, indices, name):
    layer = mesh.uv_layers.get(name) if name else next((u for u in mesh.uv_layers if u.active_render), None)
    if not layer:
        return "missing_uv"
    coords = layer.uv
    for idx in indices:
        corners = [coords[j].vector for j in mesh.polygons[idx].loop_indices]
        if not all(isfinite(v) for p in corners for v in p):
            return "nonfinite_uv"
        if not any(
            abs((a - corners[0]).cross(b - corners[0])) > 1e-12 for a, b in zip(corners[1:], corners[2:])
        ):
            return "collapsed_uv"
    return None


def protected_skin(obj):
    """Return base vertices masked out despite belonging to the artist's protected group."""
    mesh = obj.original
    name = mesh.get("filmkit_protect")
    if not name:
        return []
    protect = mesh.vertex_groups.get(name)
    if not protect:
        raise ValueError(f"Unknown protected vertex group on {mesh.name}")
    masks = [m for m in mesh.modifiers if m.type == "MASK" and m.show_render and m.mode == "VERTEX_GROUP"]
    results = []
    for v in mesh.data.vertices:
        weights = {g.group: g.weight for g in v.groups}
        if weights.get(protect.index, 0) <= 0:
            continue
        for mask in masks:
            group = mesh.vertex_groups.get(mask.vertex_group)
            if group and (weights.get(group.index, 0) > mask.threshold) == mask.invert_vertex_group:
                results.append(v.index)
                break
    return results


def _surface(obj):
    if obj.type != "MESH":
        raise ValueError("Use explicit evaluated mesh pairs for collision checks")
    return BVHTree.FromPolygons(
        [obj.matrix_world @ v.co for v in obj.data.vertices], [tuple(p.vertices) for p in obj.data.polygons]
    )


def audit(scene, frames, *, heroes=(), pairs=()):
    """Audit the current view layer, not an editor selection. Restore the caller's frame."""
    frames = list(frames)
    if not frames or frames != sorted(set(frames)) or not scene.camera:
        raise ValueError("Expected a camera and increasing sample frames")
    for name in [*heroes, *(name for pair in pairs for name in pair)]:
        if name not in scene.objects:
            raise ValueError(f"Unknown audit object: {name}")
    records, materials, flags = {}, {}, {}
    static, static_uv, skin = {}, {}, {}
    mapping_origins = {}
    metre = scene.unit_settings.scale_length
    previous = scene.frame_current, scene.frame_subframe
    w, h = scene.render.resolution_x, scene.render.resolution_y
    scale = scene.render.resolution_percentage / 100

    def flag(subject, code, category="technical", mat=None):
        issue = flags.setdefault(
            (subject, code, mat),
            dict(
                subject=subject, code=code, category=category, material=mat, first=frame, last=frame, count=0
            ),
        )
        if issue["last"] != frame or issue["count"] == 0:
            issue.update(last=frame, count=issue["count"] + 1)

    def bounds(obj, matrix):
        if all(tuple(p) == (-1, -1, -1) for p in obj.bound_box):
            return None
        # Lengths of the transformed local box edges, stable under rigid motion.
        return [
            round((matrix.to_3x3() @ (Vector(obj.bound_box[i]) - Vector(obj.bound_box[0]))).length * metre, 6)
            for i in (4, 3, 1)
        ]

    def graph_facts(subject, mat, world=False):
        label = mat.name if mat else "(none)"
        key = ("world/" if world else "surface/") + label
        if key not in materials:
            materials[key] = inspect(mat, world=world)
        facts = materials[key]
        for category in ("technical", "visual"):
            for code in facts[category]:
                flag(subject, code, category, label)
        return facts

    try:
        for frame in frames:
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            cam = scene.camera.evaluated_get(graph)
            if cam.data.type not in ("ORTHO", "PERSP"):
                raise ValueError("Unsupported camera. Use a separate panoramic audit")
            if scene.world or not scene.render.film_transparent:
                graph_facts("@world", scene.world, True)
            layer = bpy.context.view_layer
            if layer.material_override:
                flag("@layer", "material_override", "visual", layer.material_override.name)
            sources = set()
            deformed, deformed_uv, positions = {}, {}, {}
            for item in graph.object_instances:
                obj = item.object
                if (
                    obj.type not in GEOMETRY
                    or not item.show_self
                    or obj.hide_render
                    or not obj.visible_camera
                ):
                    continue
                if item.is_instance and item.parent and item.parent.hide_render:
                    continue
                sources.add(obj.original.name)
                area = _area(scene, cam, obj, item.matrix_world)
                if not area:
                    continue
                name = obj.original.name
                if item.is_instance:
                    ids = ".".join(str(v) for v in item.persistent_id if v != 2147483647)
                    name = f"{item.parent.name if item.parent else '@instance'}/{name}/{ids}"
                record = records.setdefault(
                    name,
                    dict(
                        name=name,
                        source=obj.original.name,
                        first=frame,
                        last=frame,
                        bounds_m=bounds(obj, item.matrix_world),
                        samples=0,
                        max_coverage=0,
                        materials=set(),
                        hero=obj.original.name in heroes,
                    ),
                )
                record.update(
                    last=frame, samples=record["samples"] + 1, max_coverage=max(area, record["max_coverage"])
                )
                if abs(item.matrix_world.to_3x3().determinant()) < 1e-12:
                    flag(name, "singular_scale")
                elif item.matrix_world.to_3x3().determinant() < 0:
                    flag(name, "mirrored_transform", "visual")
                slots = {index: [] for index in range(len(obj.material_slots))}
                if obj.type == "MESH":
                    original = obj.original
                    dynamic = bool(
                        original.modifiers or original.data.shape_keys or original.data.animation_data
                    )
                    identity = (
                        original.data.as_pointer(),
                        obj.name if dynamic else None,
                        frame if dynamic else None,
                    )
                    geo, uv = (deformed, deformed_uv) if dynamic else (static, static_uv)
                    if any(
                        mod.show_render != mod.show_viewport
                        or (mod.type == "SUBSURF" and mod.show_render and mod.render_levels != mod.levels)
                        for mod in original.modifiers
                    ):
                        flag(name, "viewport_render_difference", "visual")
                    if identity not in geo:
                        geo[identity] = _geometry(obj.data)
                    slots, geometry_issues = geo[identity]
                    if not slots:
                        flag(name, "no_evaluated_faces", "visual")
                    for code in geometry_issues:
                        flag(name, code, "visual" if code.startswith("check_") else "technical")
                    if original.name not in skin or original.animation_data:
                        # Check before the topology-changing mask. A vertex which has
                        # already disappeared cannot identify a hole in the final mesh.
                        skin[original.name] = protected_skin(original)
                    if skin[original.name]:
                        flag(name, "protected_skin_masked")
                else:
                    flag(name, "inspect_nonmesh_geometry", "visual")
                for index, polys in slots.items() or [(0, [])]:
                    mat = layer.material_override or (
                        obj.material_slots[index].material if index < len(obj.material_slots) else None
                    )
                    facts = graph_facts(name, mat)
                    if not mat:
                        continue
                    record["materials"].add(mat.name)
                    if obj.type == "MESH":
                        for channel in facts["uv"]:
                            key = (identity, index, channel)
                            if key not in uv:
                                uv[key] = _uv(obj.data, polys, channel)
                            if uv[key]:
                                flag(name, uv[key], mat=mat.name)
                        if facts["world_space"]:
                            # A static bevel changes topology, not the mapping over time. Compare
                            # evaluated positions as well as transforms (parents and instances move).
                            if dynamic and identity not in positions:
                                points = array("f", [0.0]) * (3 * len(obj.data.vertices))
                                obj.data.vertices.foreach_get("co", points)
                                positions[identity] = sha256(points).digest()
                            location = tuple(tuple(row) for row in item.matrix_world), positions.get(identity)
                            if mapping_origins.setdefault(name, location) != location:
                                flag(name, "check_world_mapping_in_motion", "visual", mat.name)
                    for image, size in facts["images"].items():
                        if size[0] * size[1] < w * h * scale**2 * area * 0.5:
                            flag(name, f"check_texel_density:{image}", "visual", mat.name)
            for obj in scene.objects:
                if (
                    obj.type in GEOMETRY
                    and not obj.hide_render
                    and obj.visible_camera
                    and obj.name not in sources
                    and not all(c.hide_render for c in obj.users_collection)
                ):
                    flag(obj.name, "not_in_evaluated_layer")
            trees = {}
            for a, b in pairs:
                for name in (a, b):
                    if name not in trees:
                        trees[name] = _surface(scene.objects[name].evaluated_get(graph))
                if trees[a].overlap(trees[b]):
                    flag(f"{a}/{b}", "intersecting_surfaces", "visual")
    finally:
        scene.frame_set(previous[0], subframe=previous[1])
    found = {item["source"] for item in records.values()}
    for name in set(heroes) - found:
        flag(name, "hero_outside_camera", "visual")
    for record in records.values():
        record["materials"] = sorted(record["materials"])
        record["priority"] = round(
            (1 + 3 * record["hero"]) * record["max_coverage"] * record["samples"] / len(frames), 5
        )
    for item in flags.values():
        item["priority"] = records.get(item["subject"], {}).get("priority", 1.0)
    return dict(
        frames=len(frames),
        first=frames[0],
        last=frames[-1],
        layer=bpy.context.view_layer.name,
        coverage="conservative bounds",
        size=[round(w * scale), round(h * scale)],
        pixel_aspect=[scene.render.pixel_aspect_x, scene.render.pixel_aspect_y],
        metres_per_unit=metre,
        materials=materials,
        objects=sorted(records.values(), key=lambda r: -r["priority"]),
        issues=sorted(
            flags.values(), key=lambda r: (r["category"], -r["priority"], r["first"], r["subject"], r["code"])
        ),
    )
