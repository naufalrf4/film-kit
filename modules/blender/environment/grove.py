"""Linked tropical trees for set dressing. Coordinates and final height use metres."""

import math
import random

import bpy
from mathutils import Vector

from modules.blender.architecture.facade import finish


def _bark_and_leaves():
    from modules.blender.materials.surface import _bump, _mix, _noise, _range

    bark = finish("Bark", (0.094, 0.061, 0.034), rough=0.86)
    tree = bark.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    crevice = _noise(tree, position, 17, detail=3, stretch=(1, 1, 0.19))
    color = _mix(tree, _range(tree, crevice, 0, 1), (0.049, 0.032, 0.019), (0.146, 0.101, 0.065))
    tree.links.new(color, bsdf.inputs["Base Color"])
    _bump(tree, crevice, 0.003, bsdf)
    mats = [bark]
    for name, rgb in (
        ("Lower leaves", (0.028, 0.066, 0.017)),
        ("Broadleaf", (0.043, 0.117, 0.025)),
        ("Upper leaves", (0.088, 0.182, 0.037)),
        ("Fresh leaves", (0.158, 0.261, 0.059)),
    ):
        mat = finish(name, rgb, rough=0.57)
        tree = mat.node_tree
        output = tree.nodes.get("Material Output")
        bsdf = tree.nodes.get("Principled BSDF")
        transmitted = tree.nodes.new("ShaderNodeBsdfTranslucent")
        transmitted.inputs["Color"].default_value = (*rgb, 1)
        mix = tree.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = 0.27
        tree.links.new(bsdf.outputs[0], mix.inputs[1])
        tree.links.new(transmitted.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], output.inputs["Surface"])
        mats.append(mat)
    return mats


def _tree_data(seed, materials, detail):
    rng = random.Random(seed)
    vertices, faces, slots = [], [], []

    def branch(start, end, radius, tip):
        axis = (end - start).normalized()
        right = axis.orthogonal().normalized()
        across = axis.cross(right)
        start_at = len(vertices)
        for point, r in ((start, radius), (end, tip)):
            for j in range(6):
                a = math.tau * j / 6
                vertices.append(point + r * (math.cos(a) * right + math.sin(a) * across))
        for j in range(6):
            k, n = start_at + j, start_at + (j + 1) % 6
            faces.append((k, n, n + 6, k + 6))
            slots.append(0)

    def spray(origin, axis, reach, tone):
        lateral = axis.cross(Vector((0, 0, 1))).normalized()
        tip = origin + axis * reach
        if detail:
            branch(origin, tip, reach * 0.012, reach * 0.003)
        else:
            along = axis * reach
            k = len(vertices)
            vertices.extend(
                (
                    origin,
                    origin + along * 0.44 + lateral * 0.21 * reach,
                    tip,
                    origin + along * 0.58 - lateral * 0.21 * reach,
                )
            )
            faces.append((k, k + 1, k + 2, k + 3))
            slots.append(max(1, tone - 1))
        for n in range(7 if detail else 4):
            direction = 1 if n % 2 else -1
            side = lateral * direction
            p = origin.lerp(tip, rng.uniform(0.26, 0.89))
            size = reach * rng.uniform(0.22, 0.46)
            v = (
                axis * 0.51 + side * rng.uniform(0.64, 0.91) + Vector((0, 0, rng.uniform(-0.49, 0.55)))
            ) * size
            broad = v.cross(Vector((0, 0, 1))) * rng.uniform(0.23, 0.37)
            k = len(vertices)
            color = min(4, max(1, tone + rng.choice((-1, 0, 0, 0, 1))))
            if detail:
                # Two curved surfaces meet at the midrib. The tips hang under gravity.
                curve = Vector((0, 0, -0.13 * size))
                broad *= 0.77
                ridge = p + v * 0.49 - curve * 0.23
                tip_end = p + v + curve
                vertices.extend(
                    (
                        p,
                        p + v * 0.22 + broad * 0.80,
                        p + v * 0.52 + broad,
                        p + v * 0.78 + broad * 0.53 + curve * 0.45,
                        tip_end,
                        p + v * 0.76 - broad * 0.58 + curve * 0.34,
                        p + v * 0.47 - broad,
                        p + v * 0.21 - broad * 0.66,
                        ridge,
                    )
                )
                for j in range(8):
                    faces.append((k + j, k + (j + 1) % 8, k + 8))
                    slots.append(color)
            else:
                vertices.extend((p, p + v * 0.49 + broad, p + v, p + v * 0.52 - broad))
                faces.append((k, k + 1, k + 2, k + 3))
                slots.append(color)

    origin = Vector((0, 0, 0))
    height = rng.uniform(0.23, 0.38)
    lower = Vector((rng.uniform(-0.011, 0.011), rng.uniform(-0.011, 0.011), height * 0.34))
    crotch = Vector((rng.uniform(-0.044, 0.044), rng.uniform(-0.044, 0.044), height))
    stem = rng.uniform(0.016, 0.026)
    branch(origin, lower, stem * 1.51, stem)
    branch(lower, crotch, stem, stem * 0.76)
    for i in range(6):
        angle = i * math.tau / 6
        p = Vector((math.cos(angle), math.sin(angle), 0)) * rng.uniform(0.045, 0.074)
        branch(origin.lerp(lower, 0.72), p + Vector((0, 0, 0.004)), 0.013, 0.003)
    width = rng.uniform(0.23, 0.32)
    heading = rng.random() * math.tau
    for i in range(12):
        a = i * 2.39996 + heading + rng.uniform(-0.41, 0.41)
        crown = i / 11
        radial = Vector((math.cos(a), math.sin(a), 0))
        scale = width * (1 - 0.78 * crown**4) * rng.uniform(0.74, 1.15)
        base = lower.lerp(crotch, rng.uniform(0.73, 1))
        center = radial * scale + Vector((0, 0, 0.49 + 0.37 * crown + rng.uniform(-0.044, 0.049)))
        elbow = base.lerp(center, 0.52) + radial * rng.uniform(-0.056, 0.062)
        elbow.z += rng.uniform(-0.021, 0.064)
        branch(base, elbow, stem * 0.53, stem * 0.29)
        branch(elbow, center, stem * 0.29, 0.0043)
        for j in range(11 if detail else 7):
            angle = j * 2.39996 + rng.random() * 0.45
            span = rng.uniform(0.021, 0.125)
            tuft = center + Vector(
                (span * math.cos(angle), span * math.sin(angle), rng.uniform(-0.08, 0.081))
            )
            if detail:
                branch(center, tuft, 0.0026, 0.001)
            for k in range(15 if detail else 10):
                angle = k * 2.39996 + rng.uniform(-0.5, 0.5)
                elevation = rng.uniform(-0.94, 1)
                axis = Vector((math.cos(angle), math.sin(angle), elevation)).normalized()
                reach = rng.uniform(0.069, 0.104) if detail else rng.uniform(0.083, 0.138)
                tone = max(1, min(4, round(1.61 + crown + elevation + rng.uniform(-0.6, 0.91))))
                spray(tuft, axis, reach, tone)
    height = max(vertex.z for vertex in vertices)
    mesh = bpy.data.meshes.new("Broadleaf")
    mesh.from_pydata([(p.x / height, p.y / height, max(p.z, 0) / height) for p in vertices], [], faces)
    mesh.update()
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", slots)
    return mesh


def _sway(tree, amount, rng):
    """One relative deformation per linked prototype. Roots stay at rest."""
    tree.shape_key_add(name="Still")
    gust = tree.shape_key_add(name="Wind")
    gust.slider_min = -1
    for vertex in gust.data:
        x, y, z = vertex.co
        bend = max(0, (z - 0.28) / 0.72) ** 2 * amount
        vertex.co.x += bend * (1 + 0.12 * math.sin(13 * y))
        vertex.co.y += bend * 0.34 * math.cos(7 * x + 4 * z)
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base
    period = rng.uniform(3.1, 5.5)
    phase = rng.random() * math.tau
    step = max(1, round(fps * 0.34))
    for frame in range(scene.frame_start, scene.frame_end + step + 1, step):
        a = phase + math.tau * frame / (fps * period)
        gust.value = 0.81 * math.sin(a) + 0.19 * math.sin(2.6 * a)
        gust.keyframe_insert("value", frame=frame)


def grove(centers, seed, *, detail=False, variants=4, wind=0):
    """Place linked canopy variants. Return the first tree for inspection, or None."""
    centers = list(centers)
    if not centers:
        return None
    if not 0 <= wind <= 0.08:
        raise ValueError("Wind is a canopy displacement fraction between 0 and .08")
    if (
        not isinstance(variants, int)
        or variants < 1
        or any(h <= 0 or not all(math.isfinite(v) for v in (x, y, h)) for x, y, h in centers)
    ):
        raise ValueError("Invalid tree location, height or variant count")
    materials = _bark_and_leaves()
    choices = [_tree_data(f"{seed}:{i}", materials, detail) for i in range(min(len(centers), variants))]
    rng = random.Random(seed)
    trees = []
    for i, (x, y, h) in enumerate(centers):
        tree = bpy.data.objects.new("Canopy", choices[i % len(choices)])
        bpy.context.scene.collection.objects.link(tree)
        tree.location = (x, y, 0)
        tree.rotation_euler.z = rng.random() * math.tau
        tree.scale = (h * rng.uniform(0.82, 1.12), h * rng.uniform(0.82, 1.12), h)
        if wind and i < len(choices):
            _sway(tree, wind, random.Random(f"{seed}-gust-{i}"))
        trees.append(tree)
    return trees[0]


def _ground_cover(name, vertices, faces, slots, materials, position, angle=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    for mat in materials:
        data.materials.append(mat)
    data.polygons.foreach_set("material_index", slots)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler.z = angle
    return obj


def hedge(start, end, *, height=0.58, width=0.75, seed=0, flowers=False):
    """Clipped shrub border on local +X, anchored at start. Endpoints are XY."""
    if (
        len(start) != 2
        or len(end) != 2
        or min(height, width) <= 0
        or not all(math.isfinite(n) for n in (*start, *end, height, width))
    ):
        raise ValueError("Expected XY hedge endpoints and positive dimensions")
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if not 0.02 <= length <= 500:
        raise ValueError("Expected a hedge between 2 cm and 500 m in length")
    if width < 0.05 or length * (height * 2 + width) * 190 > 300_000:
        raise ValueError("Expected shrub width >= 5 cm with at most 300,000 leaves")
    verts, faces, ids = [], [], []
    mats = _bark_and_leaves()
    if flowers:
        mats.append(finish("Flower", (0.78, 0.093, 0.049), rough=0.59))
    rng = random.Random(seed)
    groups = max(2, math.ceil(length / min(0.41, width * 0.52)))
    # Rounded lower canopy blocks the ground through the leaf clusters.
    for i in range(groups + 1):
        x = i * length / groups
        for side, level in (
            (-0.82, 0),
            (-1, 0.49),
            (-0.86, 0.86),
            (-0.53, 0.96),
            (0.53, 0.96),
            (0.86, 0.86),
            (1, 0.49),
            (0.82, 0),
        ):
            verts.append((x, side * width * rng.uniform(0.38, 0.48), level * height * rng.uniform(0.90, 1)))
        if i:
            for j in range(7):
                k = (i - 1) * 8 + j
                faces.append((k, k + 8, k + 9, k + 1))
                ids.append(1 if j in (0, 6) else rng.choice((1, 2, 2)))
    faces.extend((tuple(reversed(range(8))), tuple(range(groups * 8, groups * 8 + 8))))
    ids.extend((1, 1))
    for _ in range(round(length * (height * 2 + width) * 190)):
        x = rng.uniform(0, length)
        a = rng.uniform(-1, 1)
        y = width * 0.45 * a
        if rng.random() < 0.47:
            level = 1 - 0.155 * a * a + rng.uniform(-0.048, 0.04)
        else:
            level = rng.uniform(0.16, 0.88)
            y = math.copysign(width * (0.48 - 0.14 * (level - 0.48) ** 2), a)
        z = level * height
        size = min(height * 0.16, width * 0.17, rng.uniform(0.05, 0.113))
        floral = flowers and level > 0.46 and rng.random() < 0.047
        if floral:
            size *= 0.65
        theta = rng.random() * math.tau
        p = Vector((x, y, z))
        along = Vector((size * math.cos(theta), size * math.sin(theta), size * rng.uniform(0.2, 0.94)))
        across = Vector((-along.y, along.x, rng.uniform(-0.24, 0.24) * size)) * 0.43
        k = len(verts)
        verts.extend((p, p + along * 0.5 + across, p + along, p + along * 0.5 - across))
        faces.append((k, k + 1, k + 2, k + 3))
        ids.append(5 if floral else rng.choice((1, 2, 2, 3, 3, 4) if level > 0.72 else (1, 1, 2, 3)))
    return _ground_cover("Clipped hedge", verts, faces, ids, mats, (*start, 0), math.atan2(dy, dx))


def grass_patch(center, size, *, seed=0, density=75, height=0.11, z=0.002):
    """Small rectangular hero patch. Rotate the returned object around its XY centre."""
    if (
        len(center) != 2
        or len(size) != 2
        or min(*size, density, height) <= 0
        or not all(math.isfinite(n) for n in (*center, *size, density, height, z))
    ):
        raise ValueError("Expected an XY patch, positive density and height")
    x, y = size
    count = max(1, round(x * y * density))
    if count > 100_000:
        raise ValueError("Split grass into visible patches or reduce density")
    verts, faces, ids = [], [], []
    mats = _bark_and_leaves()
    rng = random.Random(seed)
    for _ in range(count):
        base = Vector((rng.uniform(-x / 2, x / 2), rng.uniform(-y / 2, y / 2), 0))
        angle = rng.random() * math.tau
        h = height * rng.uniform(0.51, 1.3)
        for blade in range(rng.randint(3, 6)):
            theta = angle + blade * 2.39996
            along = Vector((math.cos(theta), math.sin(theta), 0))
            side = Vector((-along.y, along.x, 0)) * rng.uniform(0.0015, 0.0045)
            stalk = h * rng.uniform(0.64, 1)
            root = base + along * rng.uniform(0.003, 0.037)
            mid = root + along * (stalk * 0.17) + Vector((0, 0, stalk * 0.57))
            tip = root + along * (stalk * 0.52) + Vector((0.13 * stalk, 0, stalk))
            k = len(verts)
            verts.extend((root - side, root + side, mid + side * 0.71, mid - side * 0.71, tip))
            faces.extend(((k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)))
            ids.extend([rng.choice((1, 2, 2, 3)), rng.choice((2, 3, 3, 4))])
    return _ground_cover("Grass patch", verts, faces, ids, mats, (*center, z))
