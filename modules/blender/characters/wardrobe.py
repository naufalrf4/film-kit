"""Check suspected clothing openings from the shot camera without editing vertex weights."""

from array import array
from collections import Counter
from math import isfinite

import bpy
from mathutils import Vector


def _rays(scene, graph, region, step):
    cam = scene.camera.evaluated_get(graph)
    data = cam.data
    if data.type not in ("ORTHO", "PERSP"):
        raise ValueError("Inspect openings with a perspective or orthographic camera")
    world = cam.matrix_world.normalized()
    width, height = scene.render.resolution_x, scene.render.resolution_y
    top_right, bottom_right, bottom_left, top_left = data.view_frame(scene=scene)
    left, top, w, h = region
    for y in range(top, top + h, step):
        v = (y + 0.5) / height
        a, b = top_left.lerp(bottom_left, v), top_right.lerp(bottom_right, v)
        for x in range(left, left + w, step):
            local = a.lerp(b, (x + 0.5) / width)
            if data.type == "PERSP":
                start = local * (data.clip_start / -local.z)
                end = local * (data.clip_end / -local.z)
            else:
                start = Vector((local.x, local.y, -data.clip_start))
                end = Vector((local.x, local.y, -data.clip_end))
            delta = world.to_3x3() @ (end - start)
            yield x, y, world @ start, delta.normalized(), delta.length


def _masks(skin):
    masks = [m for m in skin.modifiers if m.type == "MASK" and (m.show_render or m.show_viewport)]
    if (
        not masks
        or not all(m.show_render and m.show_viewport for m in masks)
        or not skin.visible_get()
        or skin.hide_render
    ):
        raise ValueError("Expected visible skin with matching active clothing masks")
    return masks


def _source_issue(skin, unmasked, masks):
    """Allow only a known deformation stack and verify the original face-to-vertex layout."""
    for mod in skin.modifiers:
        if mod.type != "MASK" and (mod.show_render or mod.show_viewport):
            if mod.type != "ARMATURE" or mod.show_render != mod.show_viewport:
                return f"unverified_modifier:{mod.type}"
    for mask in masks:
        if mask.mode != "VERTEX_GROUP" or mask.use_smooth or mask.vertex_group not in skin.vertex_groups:
            return f"unverified_mask:{mask.name}"
    base, mesh = skin.data, unmasked.data
    if base.is_editmode or len(base.vertices) != len(mesh.vertices) or len(base.edges) != len(mesh.edges):
        return "unverified_topology"
    for field, key in (("polygons", "loop_start"), ("loops", "vertex_index")):
        before, after = getattr(base, field), getattr(mesh, field)
        if len(before) != len(after):
            return "unverified_topology"
        original = array("i", [0]) * len(before)
        evaluated = array("i", [0]) * len(after)
        before.foreach_get(key, original)
        after.foreach_get(key, evaluated)
        if original != evaluated:
            return "unverified_topology"
    return None


def _sources(skin, masks, failed, polygon, issue):
    counts = Counter(row[-1] for row in failed)
    unmapped = counts.pop(None, 0)
    faces = []
    representative = None
    if counts:
        rules = [
            (skin.vertex_groups[m.vertex_group].index, m.threshold, m.invert_vertex_group) for m in masks
        ]
        for index in sorted(counts):
            hidden = []
            for vertex in skin.data.polygons[index].vertices:
                weights = {g.group: g.weight for g in skin.data.vertices[vertex].groups}
                if any((weights.get(group, 0) > threshold) == invert for group, threshold, invert in rules):
                    hidden.append(vertex)
            hidden.sort()
            faces.append(dict(polygon=index, hidden_vertices=hidden, samples=counts[index]))
            if polygon == index:
                representative = hidden
    return dict(
        source_polygon=polygon,
        hidden_vertices=representative,
        source_faces=faces,
        unmapped_samples=unmapped,
        source_issue=issue or ("unmapped_raycast" if unmapped else None),
    )


def inspect_opening(scene, skin, frames, region, *, step=4, depth_m=0.01):
    """Flag skin replaced by deep geometry or background. Coordinates use the full frame, top left.

    Ray casts see opaque geometry in the active view layer. Evaluate optical effects, cloth
    transparency, intersections, hair cards and render-only modifiers on the final images.
    """
    fields = tuple(region)
    frames = list(frames)
    if (
        len(fields) != 4
        or any(type(n) is not int or n < 0 for n in fields)
        or min(fields[2:]) < 1
        or fields[0] + fields[2] > scene.render.resolution_x
        or fields[1] + fields[3] > scene.render.resolution_y
        or type(step) is not int
        or step < 1
        or not isfinite(depth_m)
        or depth_m <= 0
    ):
        raise ValueError("Set a positive sampling distance and an integer region inside the full frame")
    if not frames or any(type(n) is not int or not scene.frame_start <= n <= scene.frame_end for n in frames):
        raise ValueError("Select frames inside the shot")
    if skin.type != "MESH" or skin.library or scene != bpy.context.scene or not scene.camera:
        raise ValueError("Use the active scene, a camera and a local skinned mesh")
    masks = _masks(skin)
    original = scene.frame_current, scene.frame_subframe
    metre = scene.unit_settings.scale_length
    findings = []
    frames_without_skin = []
    tested = 0
    exposed = 0
    try:
        for frame in frames:
            scene.frame_set(frame)
            if _masks(skin) != masks:
                raise ValueError("Cannot probe animated mask visibility")
            candidates = []
            try:
                for m in masks:
                    m.show_viewport = False
                graph = bpy.context.evaluated_depsgraph_get()
                unmasked = skin.evaluated_get(graph)
                issue = _source_issue(skin, unmasked, masks)
                for x, y, org, direction, length in _rays(scene, graph, fields, step):
                    hit, point, _, index, obj, matrix = scene.ray_cast(graph, org, direction, distance=length)
                    tested += 1
                    if hit and obj == skin:
                        # Never treat -1 or an instance's evaluated face as a base polygon.
                        if (
                            issue
                            or not 0 <= index < len(skin.data.polygons)
                            or matrix != unmasked.matrix_world
                        ):
                            index = None
                        candidates.append((x, y, org, direction, length, (point - org).length, index))
            finally:
                for m in masks:
                    m.show_viewport = True
                bpy.context.view_layer.update()
            if not candidates:
                frames_without_skin.append(frame)
                continue
            exposed += len(candidates)
            graph = bpy.context.evaluated_depsgraph_get()
            failed = []
            for x, y, org, direction, length, expected, index in candidates:
                hit, point, _, _, obj, _ = scene.ray_cast(graph, org, direction, distance=length)
                delta = ((point - org).length - expected) * metre if hit else None
                if not hit or delta > depth_m:
                    failed.append((x, y, delta, obj.name if hit else None, index))
            if failed:
                x, y, d, behind, index = max(failed, key=lambda r: r[2] if r[2] is not None else float("inf"))
                findings.append(
                    dict(
                        frame=frame,
                        code="possible_wardrobe_gap",
                        samples=len(failed),
                        pixel=[x, y],
                        depth_m=d,
                        behind=behind,
                        **_sources(skin, masks, failed, index, issue),
                    )
                )
    finally:
        scene.frame_set(original[0], subframe=original[1])
    return dict(
        subject=skin.name,
        region=fields,
        step=step,
        depth_m=depth_m,
        frames=frames,
        rays=tested,
        unmasked_skin_hits=exposed,
        frames_without_skin=frames_without_skin,
        findings=findings,
    )
