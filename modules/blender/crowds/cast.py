"""Reusable collection actors for background people, vehicles and street props."""

import math
from pathlib import Path

import bpy


def load_collection(source, name):
    """Append one local collection, including its baked, in-place animation."""
    with bpy.data.libraries.load(str(Path(source).resolve()), link=False) as (available, chosen):
        if name not in available.collections:
            raise ValueError(f"Missing collection {name}")
        chosen.collections = [name]
    return chosen.collections[0]


def place(collection, route, *, scale=1):
    """Use exact local frame positions and yaw in degrees. Model faces +Y."""
    if not route or scale <= 0:
        raise ValueError("Expected a positive scale and a route")
    actor = bpy.data.objects.new(collection.name, None)
    actor.instance_type = "COLLECTION"
    actor.instance_collection = collection
    actor.scale = (scale,) * 3
    previous = None
    for frame, x, y, z, yaw in route:
        if type(frame) is not int or (previous is not None and frame <= previous):
            raise ValueError("Route frames must increase")
        actor.location = (x, y, z)
        actor.rotation_euler.z = math.radians(yaw)
        if len(route) > 1:
            actor.keyframe_insert("location", frame=frame)
            actor.keyframe_insert("rotation_euler", frame=frame)
        previous = frame
    if len(route) > 1:
        for layer in actor.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = "LINEAR"
    bpy.context.scene.collection.objects.link(actor)
    return actor


def crowd(variants, start, end, *, first, stop, fps, spacing=3, speed=1.2, seed=17):
    """Straight, one-way stream of in-place walk cycles, local +Y forward."""
    import random

    from mathutils import Vector

    delta = Vector(end) - Vector(start)
    if not variants or fps <= 0 or speed <= 0 or spacing < 1 or first >= stop - 1 or delta.length < spacing:
        raise ValueError("Invalid crowd path")
    rng = random.Random(seed)
    forward = delta.normalized()
    yaw = math.degrees(math.atan2(-forward.x, forward.y))
    travel = speed * (stop - 1 - first) / fps
    result = []
    for i in range(int(delta.length / spacing)):
        point = Vector(start) + forward * (i + rng.uniform(0.1, 0.5)) * spacing
        target = point + forward * travel
        result.append(
            place(
                rng.choice(variants),
                [(first, *point, yaw), (stop - 1, *target, yaw)],
                scale=rng.uniform(0.95, 1.05),
            )
        )
    return result


def _projected_size(scene, camera, center, radius):
    """Bound a sphere by a camera-aligned cube. Both depth planes matter off axis."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    axes = camera.matrix_world.to_quaternion()
    # The two opposite corners of each plane contain its X and Y extrema.
    screen = [
        world_to_camera_view(scene, camera, center + axes @ Vector((xy, xy, z)))
        for z in (-radius, radius)
        for xy in (-radius, radius)
    ]
    if any(not math.isfinite(n) for point in screen for n in point):
        return None
    if any(point.z <= camera.data.clip_start for point in screen):
        return None
    x, y, _ = zip(*screen)
    render = scene.render
    return (
        max((max(x) - min(x)) * render.resolution_x, (max(y) - min(y)) * render.resolution_y)
        * render.resolution_percentage
        / 100
    )


def place_lod(near, far, route, *, radius, threshold_px=64, scale=1, first=None, stop=None):
    """Pick one collection for the shot. Radius encloses every pose around the local origin."""
    scene = bpy.context.scene
    first = scene.frame_start if first is None else first
    stop = scene.frame_end + 1 if stop is None else stop
    if type(first) is not int or type(stop) is not int or first >= stop:
        raise ValueError("Expected an increasing [first, stop) frame range")
    if any(not math.isfinite(n) or n <= 0 for n in (radius, scale, threshold_px)):
        raise ValueError("Use a positive finite local radius, scale and threshold")
    if any(
        not isinstance(c, bpy.types.Collection) or c.hide_render or not c.all_objects for c in (near, far)
    ):
        raise ValueError("Expected two renderable collections")
    actor = place(near, route, scale=scale)
    actor["lod_tier"] = "near"
    saved = scene.frame_current, scene.frame_subframe
    peak = 0
    try:
        for frame in range(first, stop):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            camera = scene.camera.evaluated_get(graph) if scene.camera else None
            if (
                not camera
                or camera.type != "CAMERA"
                or camera.data.type not in {"PERSP", "ORTHO"}
                or scene.render.use_multiview
                or scene.render.use_border
                or not camera.matrix_world.to_3x3().normalized().is_orthogonal
            ):
                actor["lod_reason"] = "projection"
                return actor
            center = actor.evaluated_get(graph).matrix_world.translation
            pixels = _projected_size(scene, camera, center, radius * scale)
            if pixels is None:
                actor["lod_reason"] = "depth"
                return actor
            peak = max(peak, pixels)
    finally:
        scene.frame_set(saved[0], subframe=saved[1])
    actor["lod_max_px"] = peak
    actor["lod_reason"] = "size"
    if peak < threshold_px:
        actor.instance_collection = far
        actor["lod_tier"] = "far"
    return actor
