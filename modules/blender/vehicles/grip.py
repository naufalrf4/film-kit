"""Measure actual contact between a skinned driver and a steering rim."""

from math import cos, isfinite, sin


def _steering_surface(mesh, wheel, radius, tilt):
    """Extract the linked rim from a baked car mesh, ignoring its spokes and cabin."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    crown = wheel + Vector((0, radius * sin(tilt), radius * cos(tilt)))
    seed = min(mesh.vertices, key=lambda vertex: (vertex.co - crown).length_squared)
    adjacency = {}
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency.setdefault(a, []).append(b)
        adjacency.setdefault(b, []).append(a)
    component, pending = {seed.index}, [seed.index]
    while pending:
        for i in adjacency.get(pending.pop(), ()):
            if i not in component:
                component.add(i)
                pending.append(i)
    lookup = {v: i for i, v in enumerate(sorted(component))}
    points = [mesh.vertices[i].co.copy() for i in lookup]
    faces = [[lookup[i] for i in p.vertices] for p in mesh.polygons if p.vertices[0] in component]
    if (
        not faces
        or max(abs((p - wheel).length - radius) for p in points) > 0.24 * radius
        or not all(any(sign * (p.x - wheel.x) > radius * 0.8 for p in points) for sign in (-1, 1))
    ):
        raise ValueError("Expected a separate connected steering rim near the wheel centre")
    return BVHTree.FromPolygons(points, faces)


def _hand_regions(skin):
    regions = ("hand", "thumb", "index", "middle", "ring", "pinky")
    groups = {key: {name: [] for name in regions} for key in ("l", "r")}
    names = {g.index: g.name for g in skin.vertex_groups}
    for v in skin.data.vertices:
        # Mask and clothing groups often outweigh the actual skinning influence.
        bone = max(
            (g for g in v.groups if g.weight > 0 and names[g.group].endswith(("_l", "_r"))),
            key=lambda g: g.weight,
            default=None,
        )
        if bone:
            name = names[bone.group]
            part = name.split("_")[0]
            if part in regions:
                groups[name[-1]][part].append(v.index)
    if any(not ids for hand in groups.values() for ids in hand.values()):
        raise ValueError("Expected evaluated hand and finger skin weights on both sides")
    return groups


def _grip_distances(surface, to_car, vertices, groups):
    def signed(i):
        point = to_car @ vertices[i].co
        near, normal, _, distance = surface.find_nearest(point)
        return -distance if (point - near).dot(normal) < 0 else distance

    return {part: min(map(signed, ids)) for part, ids in groups.items()}


def audit_driver(
    root,
    skin,
    first,
    stop,
    *,
    wheel=(0.415, 0.548, 0.966),
    radius=0.164,
    tilt=0.27,
    gap=0.004,
    compression=0.003,
    details=False,
):
    """Measure posed skin against a rigid, outward-facing rim in the parent car mesh."""
    import bpy
    from mathutils import Vector

    car = root.parent
    if root.type != "ARMATURE" or skin.type != "MESH":
        raise ValueError("Expected a driver armature and its skin mesh")
    parts = ("hand", "index_01", "middle_01", "pinky_01")
    if any(name + "_" + side not in root.pose.bones for name in parts for side in ("l", "r")):
        raise ValueError("Missing wrist or knuckle bones for palm orientation")
    if (
        not car
        or car.type != "MESH"
        or type(first) is not int
        or type(stop) is not int
        or first >= stop
        or radius <= 0
        or min(gap, compression) < 0
    ):
        raise ValueError("Expected a car mesh, wheel radius, positive interval and tolerances")
    if not all(map(isfinite, (*wheel, radius, tilt, gap, compression))):
        raise ValueError("Expected finite wheel measurements")
    scene = bpy.context.scene
    before = scene.frame_current, scene.frame_subframe
    centre = Vector(wheel)
    report = {"frames": stop - first, "issues": [], "hands": {}}
    if details:
        report["samples"] = []
    try:
        for frame in range(first, stop):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            vehicle = car.evaluated_get(graph)
            if any(abs(s - 1.0) > 1e-4 for s in vehicle.matrix_world.to_scale()):
                raise ValueError("Apply the car scale before measuring contact in metres")
            actor = root.evaluated_get(graph)
            body = skin.evaluated_get(graph)
            vertices = body.data.vertices
            if frame == first:
                surface = _steering_surface(vehicle.data, centre, radius, tilt)
                groups = _hand_regions(body)
                size = len(vertices)
            if len(vertices) != size:
                raise ValueError("Hand mesh topology changed during audit")
            local = vehicle.matrix_world.inverted()
            to_car, rig = local @ body.matrix_world, local @ actor.matrix_world
            for side, sign in (("l", -1), ("r", 1)):
                wrist, index, middle, pinky = (rig @ actor.pose.bones[k + "_" + side].head for k in parts)
                forward = (middle - wrist).normalized()
                normal = sign * (index - pinky).cross(forward).normalized()
                inward = normal.dot((centre - middle).normalized())
                lateral = sign * (wrist.x - centre.x)
                distances = _grip_distances(surface, to_car, vertices, groups[side])
                fingers = sorted(distances[p] for p in ("index", "middle", "ring", "pinky"))
                # A grip needs the palm, the thumb and two opposing fingers. Others may relax.
                clear = max(0.0, distances["hand"], distances["thumb"], fingers[1])
                depth = max(0.0, -min(distances.values()))
                values = {
                    "max_gap_m": clear,
                    "max_region_gap_m": max(0.0, *distances.values()),
                    "max_penetration_m": depth,
                    "min_side_m": lateral,
                    "min_forward_cos": forward.y,
                    "min_inward_cos": inward,
                }
                stats = report["hands"].setdefault(side, values.copy())
                for key, value in values.items():
                    stats[key] = (min if key.startswith("min") else max)(stats[key], value)
                for bad, kind in (
                    (lateral <= 0 or forward.y < 0.4 or inward < 0.25, "orientation"),
                    (clear > gap, "grip_gap"),
                    (depth > compression, "rim_penetration"),
                ):
                    if bad:
                        report["issues"].append({"frame": frame, "side": side, "type": kind})
                if details:
                    report["samples"].append({"frame": frame, "side": side, "regions_m": distances, **values})
    finally:
        scene.frame_set(before[0], subframe=before[1])
    return report
