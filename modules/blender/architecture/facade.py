"""Camera-aware facade panels and distant silhouettes on metred footprints."""

import math
import random

import bpy

from modules.blender.architecture.city import district, mesh


def finish(name, rgb, *, glow=0, metal=0, rough=0.43):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    for key, value in {
        "Base Color": (*rgb, 1),
        "Roughness": rough,
        "Metallic": metal,
        "Emission Color": (*rgb, 1),
        "Emission Strength": glow,
    }.items():
        bsdf.inputs[key].default_value = value
    return mat


def _panels(name, coords, faces, slots, materials):
    obj = mesh(name, coords, faces, materials[0])
    if obj:
        for mat in materials[1:]:
            obj.data.materials.append(mat)
        obj.data.polygons.foreach_set("material_index", slots)
    return obj


def windows(buildings, seed, radius=360, *, observer=(0, 0, 1.7), night=True):
    """Model fins, awnings and illuminated rooms near the camera, flat glass farther away."""
    if radius <= 0 or len(observer) != 3:
        raise ValueError("Expected a positive facade radius and an XYZ observer")
    mats = [
        finish("Smoked glass", (0.022, 0.053, 0.091), metal=0.72, rough=0.17),
        finish("Azure glass", (0.047, 0.089, 0.125), metal=0.62, rough=0.21),
        finish("Spandrel", (0.041, 0.063, 0.083), metal=0.32),
        finish("Alloy trim", (0.26, 0.29, 0.32), metal=0.73, rough=0.29),
        finish("Lobby", (1, 0.65, 0.29), glow=3),
        finish("Occupied", (0.96, 0.58, 0.29), glow=1.5),
        finish("Fluorescent", (0.60, 0.77, 0.95), glow=1.4),
        finish("Curtain", (0.45, 0.32, 0.21), glow=0.73),
    ]
    coords, faces, slots = [], [], []
    for entry in buildings:
        ring, height = entry["ring"], entry["height"]
        if len(ring) < 3 or not math.isfinite(height) or height <= 0:
            raise ValueError("Invalid facade footprint or height")
        if min(math.dist(p, observer[:2]) for p in ring) > radius:
            continue
        rng = random.Random(f"{seed}-{entry['id']}")
        edges = list(zip(ring, ring[1:] + ring[:1]))
        side = 1 if sum(x * v - y * u for (x, y), (u, v) in edges) > 0 else -1
        tower = height > 28
        floors = max(1, round(height / (3.7 if tower else 3.3)))
        h = height / floors
        tint = rng.choice([0, 1])
        ledges = rng.choice([2, 3, 4])
        for (x, y), (u, v) in edges:
            length = math.hypot(u - x, v - y)
            if length < 2.4:
                continue
            dx, dy = (u - x) / length, (v - y) / length
            distance = math.dist(((x + u) / 2, (y + v) / 2), observer[:2])
            outward = side * ((observer[0] - x) * dy - (observer[1] - y) * dx)
            detail = distance < 225 and outward > 0
            cols = max(1, int(length / (1.95 if tower else 2.8)))
            width = length / cols

            def panel(a, b, z0, z1, depth, slot, top_depth=None):
                k = len(coords)
                for along, z, offset in (
                    (a, z0, depth),
                    (b, z0, depth),
                    (b, z1, top_depth if top_depth is not None else depth),
                    (a, z1, top_depth if top_depth is not None else depth),
                ):
                    coords.append(
                        (x + along * dx + side * dy * offset, y + along * dy - side * dx * offset, z)
                    )
                faces.append((k, k + 1, k + 2, k + 3) if side == 1 else (k + 3, k + 2, k + 1, k))
                slots.append(slot)

            if detail and tower:
                panel(0, length, 0, height, 0.028, 2)
                for i in range(0, cols + 1, ledges):
                    a = min(length - 0.092, i * width)
                    panel(a, a + 0.092, 0, height, 0.114, 3)
            for j in range(floors):
                z = j * h
                if detail:
                    if j % ledges == 0 or j == floors - 1:
                        panel(0, length, z + 0.91 * h, z + 0.95 * h, 0.136, 3)
                        panel(0, length, z + 0.91 * h, z + 0.91 * h, 0.045, 2, 0.136)
                    if j == 0:
                        panel(0, length, 0.89 * h, 0.89 * h, 0.03, 3, 0.82)
                        panel(0, length, 0.89 * h, 0.94 * h, 0.82, 2)
                probability = 0.74 if j == 0 else rng.uniform(0.04, 0.59)
                group = rng.choice((1, 2, 3, 5))
                room = tint
                for i in range(cols):
                    if i % group == 0:
                        occupied = night and rng.random() < probability
                        room = rng.choice((4, 5, 5, 6, 7)) if occupied else tint
                    margin = 0.045 if tower else max(0.16, width * 0.115)
                    left, right = i * width + margin, (i + 1) * width - margin
                    low = z + h * (0.07 if not j else 0.19 if tower else 0.25)
                    high = z + h * (0.855 if tower else 0.81)
                    panel(left, right, low, high, 0.062, room)
                    if detail and room >= 4:
                        # Physically separate blind and divider planes from glass.
                        shade = rng.choice((0, 0, 0.11, 0.27, 0.46, 0.69))
                        if shade:
                            panel(left, right, high - shade * (high - low), high, 0.071, 7)
                        if rng.random() < 0.4:
                            mid = (left + right) / 2
                            panel(mid - 0.034, mid + 0.034, low, high, 0.083, 2)
    return _panels("Facade", coords, faces, slots, mats)


def skyline(center, *, seed=3, distance=380):
    """Two offset rows to the south, with solid silhouettes and clustered office lights."""
    if not math.isfinite(distance) or not 0 < distance <= 3000:
        raise ValueError("Expected skyline distance in (0, 3000] metres")
    rng = random.Random(seed)
    group = None
    for row, multiplier in enumerate((1.43, 1.0)):
        blocks, towers = [], []
        offset = -distance * 0.70
        while offset < distance * 0.70:
            width = rng.uniform(16, 36)
            depth = width * rng.uniform(0.55, 0.89)
            yaw = rng.choice([-1, 1]) * rng.uniform(0.08, 0.46)
            x = center[0] + offset + width / 2
            y = center[1] - distance * multiplier - rng.uniform(0, 22)
            floors = rng.randint(8, 25) + (5 if not row else 0)
            # Keep the centre of the skyline below the landmark's silhouette.
            visible_edge = abs(x - center[0]) - (width + depth * abs(math.sin(yaw))) * 0.5
            if visible_edge < distance * 0.062:
                floors = min(floors, 10 if row else 13)
            height = floors * 3.53

            def volume(w, d, h):
                ring = [
                    (x + u * math.cos(yaw) - v * math.sin(yaw), y + u * math.sin(yaw) + v * math.cos(yaw))
                    for u, v in ((-w, -d), (w, -d), (w, d), (-w, d))
                ]
                blocks.append(dict(ring=ring, height=h, id=f"far-{row}-{len(blocks)}"))

            volume(width * 0.5, depth * 0.5, height)
            towers.append(blocks[-1])
            volume(width * rng.uniform(0.18, 0.41), depth * 0.31, height + rng.uniform(1.8, 5.5))
            if rng.random() < 0.37:
                volume(0.126, 0.12, height + rng.uniform(7.0, 12.0))
            offset += width + depth * abs(math.sin(yaw)) + rng.uniform(4, 12)

        wall = finish("Distant core", (0.075, 0.101, 0.153), glow=0.34 if row else 0.74)
        body, _ = district(dict(buildings=blocks, paths=[]), wall, None)
        body.name = "Illustrative skyline"
        panels = windows(towers, seed, distance * 2 + 100, observer=(*center, 1.7))
        panels.parent = body
        for mat in panels.data.materials:
            shader = mat.node_tree.nodes.get("Principled BSDF")
            strength = shader.inputs["Emission Strength"]
            if strength.default_value:
                strength.default_value *= 0.30 if row else 0.24
            else:
                shader.inputs["Emission Color"].default_value = (0.075, 0.11, 0.168, 1)
                strength.default_value = 0.26 if row else 0.59
        if group is None:
            group = body
        else:
            body.parent = group
    return group
