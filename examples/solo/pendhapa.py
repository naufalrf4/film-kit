"""Pendhapa Ageng study. Local axes follow the mapped south eave."""

import math

import bpy
from mathutils import Vector

from modules.blender.architecture.city import mesh
from modules.blender.architecture.roof import seam_caps, tile_uv
from modules.blender.cameras.camera import rail
from modules.blender.environment.grove import grass_patch, grove, hedge
from modules.blender.geometry.layout import blocks
from modules.blender.lighting.studio import panel
from modules.blender.materials.surface import painted, roof_tiles, stone, wood


def build(footprint, visitor=None):
    corners = [Vector(p) for p in footprint[:4]]
    middle = sum(corners, Vector((0, 0))) / 4
    across = (corners[1] - corners[2]).normalized()
    along = Vector((-across.y, across.x))
    angle = math.atan2(across.y, across.x)

    def xy(x, y):
        return middle + across * x + along * y

    def xyz(x, y, h):
        return (*xy(x, y), h)

    def boxes(name, dims, bases, mat, edge=0.01):
        objs = blocks(name, dims, [xyz(*p) for p in bases], mat, bevel=edge)
        for obj in objs:
            obj.rotation_euler.z = angle
        return objs

    def tubes(name, paths, radius, mat):
        data = bpy.data.curves.new(name, "CURVE")
        data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", radius, 1
        data.use_fill_caps = True
        data.materials.append(mat)
        for path in paths:
            line = data.splines.new("POLY")
            line.points.add(len(path) - 1)
            for vertex, pt in zip(line.points, path):
                vertex.co = (*xyz(*pt), 1.0)
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def level(name, w, d, y, bottom, top, mat):
        boxes(name, (w, d, top - bottom), [(0, y, bottom)], mat, 0.012)

    mint = painted("Tratag", (0.29, 0.55, 0.49), metal=0.21)
    sage = painted("Eaves", (0.22, 0.40, 0.36))
    gold = painted("Tosan", (0.69, 0.39, 0.075), metal=0.73)
    timber = wood("Posts", axis="Z", color=(0.083, 0.034, 0.012))
    green = stone("Terrace tile", (0.067, 0.157, 0.125), scale=2.9, roughness=(0.19, 0.31), relief=0.0004)
    warm = stone("Red tile", (0.275, 0.075, 0.04), scale=5, roughness=(0.3, 0.45))
    marble = stone("Stone floor", (0.56, 0.53, 0.47), scale=0.58, roughness=(0.16, 0.23), relief=0.0001)
    granite = stone("Stone coping", (0.32, 0.33, 0.29), scale=4)
    roof = roof_tiles("Sirap", color=(0.086, 0.108, 0.131))
    ridge = painted("Seam caps", (0.115, 0.14, 0.163), metal=0.26)
    # Main hall 50 × 45 m. Covered galleries on east, west and south add 6.2 m.
    level("Terrace", 62.4, 51.2, 0, 0, 0.34, green)
    level("Marble", 50, 45, 3.1, 0.34, 0.383, marble)
    level("Pengrawit", 35, 30, 3.1, 0.383, 1.083, marble)
    for j in range(4):
        level("Inner stair", 8, 0.34, -12.07 - j * 0.34, 0.38, 1.083 - (j + 1) * 0.14, marble)

    # Each cross section is half width, half depth, vertical offset and height.
    sections = [
        (31.65, 26.03, 0, 4.56),
        (25.25, 22.75, 3.10, 5.23),
        (22.25, 19.7, 3.10, 5.87),
        (18, 15.5, 3.10, 6.98),
        (14.15, 11.63, 3.10, 8.29),
        (10.74, 8.24, 3.10, 9.91),
        (8.12, 5.62, 3.10, 11.59),
        (5.34, 2.84, 3.10, 14.79),
        (2.6, 0.1, 3.10, 17.2),
    ]
    verts, faces = [], []
    for i, (w, d, y, z) in enumerate(sections):
        verts.extend(xyz(s * w, t * d + y, z) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
        if i:
            for k in range(4):
                u = (i - 1) * 4 + k
                v = (i - 1) * 4 + (k + 1) % 4
                faces.append((u, v, v + 4, u + 4))
    faces.append(tuple(range(len(verts) - 4, len(verts))))
    cover = tile_uv(mesh("Pendhapa", verts, faces, roof))
    seam_caps(cover, ridge, radius=0.105)
    cover.modifiers.new("Roof boards", "SOLIDIFY").thickness = 0.09
    for w, d, y, z in (sections[0], sections[1], sections[3]):
        for side in (-1, 1):
            boxes("Eave", (2 * w, 0.17, 0.237), [(0, y + side * d, z - 0.23)], sage)
            boxes("Eave", (0.17, 2 * d, 0.237), [(side * w, y, z - 0.23)], sage)
            boxes("Drip edge", (2 * w + 0.2, 0.225, 0.066), [(0, y + side * d, z - 0.055)], mint)
            boxes("Drip edge", (0.225, 2 * d + 0.2, 0.066), [(side * w, y, z - 0.055)], mint)
    outer = [(x * 6.14, s * 25, 0) for x in range(-5, 6) for s in (-1, 1)]
    outer += [(s * 30.7, 5 * y, 0) for y in range(-4, 5) for s in (-1, 1)]
    outer = [(x, y, z) for x, y, z in outer if abs(x) > 1 or y > 0]
    for low, height, size, mat in (
        (0.34, 0.28, 0.39, sage),
        (0.62, 0.11, 0.29, mint),
        (0.73, 3.58, 0.17, mint),
        (3.73, 0.09, 0.25, sage),
        (4.27, 0.13, 0.39, mint),
    ):
        boxes("Cast column", (size, size, height), [(x, y, low) for x, y, _ in outer], mat)
    arches = []
    for x, y, _ in outer:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if abs(x + dx * 1.53) > 30.8 or abs(y + dy * 1.53) > 25.15:
                continue
            arches.append(
                [
                    (
                        x + dx * 1.48 * (1 - math.cos(a)),
                        y + dy * 1.48 * (1 - math.cos(a)),
                        3.26 + 1.04 * math.sin(a),
                    )
                    for a in (i * math.pi / 24 for i in range(13))
                ]
            )
    tubes("Cast braces", arches, 0.046, mint)
    for side in (-1, 1):
        boxes("Lateral beam", (0.19, 50.54, 0.24), [(side * 30.7, 0, 4.25)], sage)
        boxes("Cross beam", (61.5, 0.21, 0.24), [(0, side * 25, 4.25)], sage)
    for w, d, z in ((24.6, 22, 5.1), (17.15, 14.6, 6.9), (5.65, 5.24, 11.2)):
        n = max(1, round(w / 5.65))
        posts = [
            (w * i / n, 3.1 + d * sign, 1.083 if w < 17.5 else 0.383)
            for i in range(-n, n + 1)
            for sign in (-1, 1)
        ]
        posts += [(sign * w, 3.1 + d * i / n, posts[0][2]) for sign in (-1, 1) for i in range(-n + 1, n)]
        boxes("Teak posts", (0.36, 0.36, z - posts[0][2]), posts, timber, 0.026)
        boxes("Post band", (0.43, 0.43, 0.14), [(x, y, z - 0.45) for x, y, _ in posts], gold)
        for sign in (-1, 1):
            boxes("Beam", (w * 2, 0.34, 0.30), [(0, 3.1 + d * sign, z - 0.30)], timber)
            boxes("Beam", (0.34, d * 2, 0.3), [(sign * w, 3.1, z - 0.3)], timber)

    # Four iron supports carry the projecting gable. Relief is an approximation at this distance.
    level("Tosan floor", 12.8, 6.45, -28.82, 0, 0.34, warm)
    for j in range(2):
        level("Approach", 12.8, 0.38, -32.23 - j * 0.38, 0, 0.34 - (j + 1) * 0.114, granite)
    posts = [(x, y) for x in (-5.94, 5.94) for y in (-25.95, -31.69)]
    for h, rise, radius, mat in (
        (0.34, 0.41, 0.36, granite),
        (0.75, 0.14, 0.272, gold),
        (0.89, 0.58, 0.174, gold),
        (1.47, 0.13, 0.212, gold),
        (1.60, 2.52, 0.098, gold),
        (4.12, 0.12, 0.175, gold),
        (4.24, 0.22, 0.142, gold),
        (4.46, 0.21, 0.24, gold),
    ):
        tubes("Tosan iron", [[(x, y, h), (x, y, h + rise)] for x, y in posts], radius, mat)
    front, back = -32.3, -21.45
    verts = [xyz(x, y, z) for y in (front, back) for x, z in ((-6.55, 4.65), (0, 6.41), (6.55, 4.65))]
    gable = tile_uv(mesh("Tosan roof", verts, [(0, 1, 4, 3), (1, 2, 5, 4)], roof))
    gable.modifiers.new("Backing", "SOLIDIFY").thickness = 0.13
    inset = painted("Deep gilding", (0.17, 0.061, 0.012), metal=0.48)
    mesh("Pediment", verts[:3], [(0, 2, 1)], inset)
    tubes(
        "Gilded frame",
        [
            [(-6.6, front - 0.05, 4.6), (0, front - 0.05, 6.46), (6.6, front - 0.05, 4.6)],
            [(-6.6, front - 0.05, 4.6), (6.6, front - 0.05, 4.6)],
        ]
        + [[(x, front, 4.6), (x, back, 4.6)] for x in (-6.33, 6.33)],
        0.093,
        gold,
    )
    leaves = []
    for side in (-1, 1):
        for k in range(14):
            x = 0.48 + k * 0.389
            h = max(0.05, 1.39 - x * 0.26)
            for mirror in (1, -1):
                leaves.append(
                    [
                        (
                            side * (x + 0.27 * t + 0.077 * mirror * math.sin(t * math.pi)),
                            front - 0.076,
                            4.77 + h * t,
                        )
                        for t in [i / 8 for i in range(9)]
                    ]
                )
        for z in (4.77, 4.84):
            leaves.append([(0, front - 0.078, z), (side * 5.98, front - 0.078, z)])
    for j in range(12):
        a = math.tau * j / 12
        leaves.append(
            [(0.52 * math.cos(a) * r, front - 0.133, 5.46 + 0.52 * math.sin(a) * r) for r in (0.23, 0.91)]
        )
    tubes("Raised ironwork", leaves, 0.027, gold)
    tubes(
        "Crest",
        [
            [
                (0.49 * math.cos(math.tau * i / 32), front - 0.145, 5.46 + 0.49 * math.sin(math.tau * i / 32))
                for i in range(33)
            ]
        ],
        0.067,
        gold,
    )
    hanging = painted("Opal glass", (0.89, 0.63, 0.29), roughness=0.18)
    shader = hanging.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, 0.45, 0.11, 1)
    shader.inputs["Emission Strength"].default_value = 4.5
    for x in (-13, 0, 13):
        for y in (-14, 1, 16):
            tubes("Lamp chain", [[(x, y, 4.37), (x, y, 7.5)]], 0.02, timber)
            tubes("Lamp", [[(x, y, 4.04), (x, y, 4.43)]], 0.19, hanging)
            tubes("Lamp cover", [[(x, y, 4.41), (x, y, 4.52)]], 0.28, gold)
            panel("Hall light", xyz(x, y, 4.03), xyz(x, y - 1.1, 0.7), (1.1, 1.1), 230, (1, 0.54, 0.24))
    for x in (-7, 7):
        panel("Bounce", xyz(x, -21, 3.8), xyz(x, -5, 1.1), (7, 3), 520, (1, 0.69, 0.36))
    for side in (-1, 1):
        tubes("Finial", [[(side * 6.18, front, 4.63), (side * 6.18, front, 5.41)]], 0.062, gold)
        for i in range(4):
            x = side * (8 + i * 5.2)
            grove([(*xy(x, -27.1), 2.15 + 0.27 * math.cos(i))], seed=i + 47)
        hedge(xy(side * 7.3, -27.6), xy(side * 29, -27.6), height=0.71, width=0.92, seed=27, flowers=True)
    level("Drive", 77, 5.3, -35.41, 0, 0.042, stone("Drive", (0.13, 0.124, 0.11), scale=11, relief=0.006))
    level("Edging", 77, 0.23, -38.1, 0, 0.112, granite)
    for j in range(5):
        grass = grass_patch(xy(-5, -40 - j * 4), (18, 4), seed=5 + j, density=115 + j * 21, height=0.069)
        grass.rotation_euler.z = angle
    grove([(*xy(-10.2, -48), 13), (*xy(-15, -41), 11), (*xy(12, -46), 14)], seed=53, detail=True, wind=0.011)
    hedge(xy(-12, -54.45), xy(-5.55, -54.15), height=0.57, width=0.66, seed=73, flowers=True)
    hedge(xy(-3.65, -54.15), xy(1, -54.4), height=0.53, width=0.59, seed=39, flowers=True)
    panel("Gable bounce", xyz(5, -40, 5.9), xyz(0, -32, 3.87), (9, 5), 620, (1, 0.74, 0.43))
    if visitor is not None:
        from modules.blender.characters.human import audit_walk, walk

        root = walk(
            visitor,
            xy(-1.3, -35.4),
            1,
            0.7,
            24,
            48,
            ground=0.043,
            speed=1.11,
            cadence=1.03,
            heading=angle + math.pi / 2,
        )
        contact = audit_walk(root)
        print("Visitor contact", contact)
        if contact["issues"]:
            raise ValueError("Inspect the visitor's stance")
    rail(
        xyz(-8.1, -58.1, 1.43),
        xyz(-6, -57.54, 1.84),
        xyz(-4.35, -56.2, 2.14),
        xyz(-0.46, -26, 6.34),
        0,
        48,
        lens=31,
        f_stop=1.6,
        ease=0.53,
    )
