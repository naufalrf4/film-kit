"""Close platform study. Local X east, Y along track, Z above the rail head."""

import math

import bpy
from form import bezel, print_on, surface
from mathutils import Vector

from modules.blender.architecture.city import mesh
from modules.blender.geometry.layout import blocks
from modules.blender.lighting.studio import panel


def metalwork(name, paths, radius, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2 if radius > 0.04 else 1
    data.use_fill_caps = True
    data.materials.append(material)
    for path in paths:
        curve = data.splines.new("POLY")
        curve.points.add(len(path) - 1)
        for pt, xyz in zip(curve.points, path):
            pt.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def platform(start, stop, rail_centres, girder, concrete):
    silver = surface("Rail bright", (0.27, 0.29, 0.32), 0.86, 0.26)
    joint = surface("Plate", (0.058, 0.065, 0.072), 0.67, 0.51)
    yellow = surface("Platform marking", (0.84, 0.47, 0.024), 0.07, 0.38, grain=170)
    length = stop - start
    middle = (start + stop) * 0.5

    def span(name, x, width, z, thickness, mat, edge=0.008):
        blocks(name, (width, length, thickness), [(x, middle, z)], mat, bevel=edge)

    span("Viaduct", sum(rail_centres) / len(rail_centres), 32, -1.19, 0.81, concrete, 0.056)
    for center in rail_centres:
        span("Ballast", center, 3.1, -0.398, 0.19, concrete)
        for sign in (-1, 1):
            x = center + sign * (1.067 + 0.062) / 2  # Gauge is measured between the two inner rail edges.
            span("Rail foot", x, 0.145, -0.159, 0.024, joint)
            span("Base plate", x, 0.188, -0.177, 0.018, silver, 0.005)
            span("Web", x, 0.028, -0.14, 0.10, joint, 0.004)
            span("Head", x, 0.062, -0.046, 0.046, silver)
            span("Rail bed", x, 0.39, -0.231, 0.048, concrete)
    # Confine individual fasteners and sleepers to the track beside the lens.
    depths = [-12 + i * 0.64 for i in range(85)]
    blocks("Sleeper", (2.34, 0.204, 0.084), [(0, y, -0.237) for y in depths], girder, bevel=0.012)
    blocks(
        "Fasteners",
        (0.047, 0.09, 0.094),
        [(x, y, -0.168) for y in depths for x in (-0.668, -0.461, 0.461, 0.668)],
        joint,
        bevel=0.008,
    )
    for left, right in zip(rail_centres, rail_centres[1:]):
        center = (left + right) * 0.5
        width = right - left - 3.24
        span("Island", center, width, -0.38, 1.44, concrete, 0.042)
        span("Tiled island", center, width, 1.06, 0.04, girder)
        for side in (-1, 1):
            span("Coping", center + side * (width * 0.5 - 0.116), 0.222, 1.082, 0.024, silver)
    span("Safety line", 1.896, 0.081, 1.1, 0.004, yellow, 0.001)
    span("Tactile strip", 2.66, 0.28, 1.1, 0.009, yellow, 0.002)
    for i in range(5):
        span("Tactile ridge", 2.54 + i * 0.058, 0.019, 1.109, 0.008, yellow, 0.003)

    blocks(
        "Clips",
        (0.045, 0.131, 0.032),
        [(x, y, -0.126) for y in depths for x in (-0.656, -0.473, 0.473, 0.656)],
        silver,
        bevel=0.005,
    )
    blocks(
        "Stud",
        (0.026, 0.026, 0.019),
        [(x, y, -0.096) for y in depths for x in (-0.656, -0.473, 0.473, 0.656)],
        joint,
        bevel=0.002,
    )
    glass = surface("Low iron safety glass", (0.985, 0.999, 0.999), 0, 0.008, coat=0.01)
    bsdf = glass.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["IOR"].default_value = 1.36
    posts = [-12.34 + i * 1.87 for i in range(36)]
    blocks("Post", (0.10, 0.084, 1.22), [(1.78, y, 1.11) for y in posts], silver, bevel=0.008)
    blocks("Foot", (0.164, 0.166, 0.22), [(1.78, y, 1.11) for y in posts], joint, bevel=0.014)
    blocks("Glass", (0.014, 1.773, 1.04), [(1.78, y + 0.935, 1.234) for y in posts[:-1]], glass, bevel=0.002)
    blocks("Header", (0.032, 1.79, 0.034), [(1.78, y + 0.935, 2.26) for y in posts[:-1]], joint, bevel=0.004)
    blocks("Decal", (0.008, 1.77, 0.028), [(1.788, y + 0.935, 1.86) for y in posts[:-1]], yellow, bevel=0.001)
    for z in (1.33, 2.16):
        blocks("Clamps", (0.086, 0.153, 0.103), [(1.78, y, z) for y in posts], joint, bevel=0.008)
    span("Wind barrier", -2.31, 0.18, -0.4, 2.63, concrete)
    span("Wind coping", -2.31, 0.23, 2.23, 0.09, silver)
    span("Raceway", -2.186, 0.075, 0.94, 0.074, joint)
    metalwork("Conduit", [[(-2.17, -22, z), (-2.17, 66, z)] for z in (0.692, 0.78, 1.52)], 0.019, silver)
    blocks(
        "Bracket", (0.095, 0.088, 1.026), [(-2.179, y, 0.58) for y in range(-16, 54, 2)], silver, bevel=0.007
    )
    blocks(
        "Fixing",
        (0.02, 0.033, 0.033),
        [(-2.125, y, z) for y in range(-16, 54, 2) for z in (0.64, 1.12, 1.58)],
        joint,
        bevel=0.005,
    )
    blocks(
        "Tie hole",
        (0.009, 0.042, 0.042),
        [(-2.222, y, level) for y in range(-16, 40) for level in (1.25, 2.01, 0.27)],
        joint,
        bevel=0.003,
    )
    blocks(
        "Retaining lip",
        (0.03, 0.14, 0.13),
        [(-2.193, y, 2.16) for y in range(-18, 55, 3)],
        silver,
        bevel=0.006,
    )
    blocks(
        "Parapet joint", (0.012, 0.018, 1.44), [(-2.219, y, 0.775) for y in range(-18, 65, 3)], joint, bevel=0
    )


def canopy(start, stop, ivory, steel):
    shadow = surface("Gasket", (0.032, 0.039, 0.044), 0.4, 0.36)
    led = surface("Warm line", (0.90, 0.73, 0.51), glow=4)
    length = stop - start
    middle = (start + stop) * 0.5
    # Sweeping ribs and sheet panels follow one profile, with no camera-facing cards.
    steps = 48

    def arc(t):
        return -1.39 + 18 * t, 5.96 + 2.18 * math.sin(math.pi * t) ** 0.78

    profile = [arc(i / steps) for i in range(steps + 1)]
    verts = [(x, y, z) for x, z in profile for y in (start, stop)]
    shell = mesh("Station vault", verts, [(i, i + 2, i + 3, i + 1) for i in range(0, 2 * steps, 2)], ivory)
    shell.modifiers.new("Canopy skin", "SOLIDIFY").thickness = 0.056
    ribs = [-10 + i * 8 for i in range(12)]
    metalwork("Tapered canopy frames", [[(x, y, z - 0.14) for x, z in profile] for y in ribs], 0.144, steel)
    metalwork("Soffit", [[(profile[0][0], start, 5.78), (profile[0][0], stop, 5.78)]], 0.123, steel)
    metalwork(
        "Seams", [[(x, start, z - 0.025), (x, stop, z - 0.025)] for x, z in profile[::3]], 0.018, shadow
    )
    metalwork(
        "Transverse seams",
        [[(x, y, z - 0.015) for x, z in profile] for y in range(-20, 73, 2)],
        0.010,
        shadow,
    )
    for x in (4.13, 10.26):
        metalwork("Supports", [[(x, y, -0.36), (x, y, 7.12)] for y in ribs], 0.213, steel)
        metalwork(
            "Collars",
            [[(x, y, z), (x, y, z + 0.088)] for y in ribs for z in (1.146, 5.62, 6.03)],
            0.225,
            shadow,
        )
        for sign in (-1, 1):
            metalwork("Strut", [[(x, y, 5.75), (x + sign * 1.46, y, 7.17)] for y in ribs], 0.102, steel)
    for x in (2.82, 6.82):
        blocks("Light trough", (0.184, length, 0.078), [(x, middle, 5.39)], steel, bevel=0.012)
        blocks(
            "Downlight", (0.124, 3.75, 0.025), [(x, y + 2, 5.37) for y in range(-14, 64, 4)], led, bevel=0.006
        )
        for y in (-6, 2, 10, 18):
            panel("Strip", (x, y, 5.35), (x, y, 1.10), (0.32, 3.48), 86, (1, 0.84, 0.70))
    metalwork("Contact line", [[(0, start, 5.06), (0, stop, 5.06)]], 0.013, shadow)
    metalwork("Messenger", [[(0, start, 5.54), (0, stop, 5.54)]], 0.017, shadow)
    metalwork("Droppers", [[(0, y, 5.06), (0, y, 5.54)] for y in range(-22, 73, 5)], 0.009, shadow)


def mall(ring, font, wall, rail_height):
    # Match the sign and recesses to the long east-facing panel of the mapped shell.
    edges = [(Vector(a), Vector(b)) for a, b in zip(ring, ring[1:] + ring[:1]) if min(a[0], b[0]) > 20]
    a, b = max(edges, key=lambda pair: (pair[1] - pair[0]).length)
    if a.y > b.y:
        a, b = b, a
    tangent = (b - a).normalized()
    normal = Vector((tangent.y, -tangent.x))
    yaw = math.atan2(tangent.y, tangent.x)
    mid = (a + b) * 0.5
    length = (b - a).length

    def xyz(along, depth, z):
        v = mid + tangent * along + normal * depth
        return (*v, z)

    def box(name, size, positions, mat, bevel=0.01):
        for obj in blocks(name, size, [xyz(*p) for p in positions], mat, bevel=bevel):
            obj.rotation_euler.z = yaw

    enamel = surface("Pearl tile", (0.61, 0.64, 0.67), 0.12, 0.48, grain=98)
    cool = surface("Tile variation", (0.49, 0.52, 0.55), 0.13, 0.42, grain=97)
    trim = surface("Brackets", (0.055, 0.075, 0.094), 0.68, 0.25)
    aqua = surface("Wayfinding teal", (0.012, 0.27, 0.29), 0.33, 0.28, coat=0.35)
    lettering = surface("Sign ivory", (0.94, 0.82, 0.56), 0.24, 0.21, glow=0.54)
    gold = surface("Brushed sign", (0.85, 0.426, 0.063), 0.43, 0.26, coat=0.3)
    width = length / 26
    for index, mat in enumerate((enamel, cool)):
        box(
            "Cladding",
            (width - 0.026, 0.084, 1.287),
            [
                ((i - 12.5) * width, 0.08, j * 1.31 + 7.25)
                for i in range(26)
                for j in range(21)
                if (int((i * 5 + j * 3) % 17 == 0)) == index
            ],
            mat,
            0.006,
        )
    box("Fin", (0.048, 0.17, 27.33), [((i - 6.5) * width * 2, 0.143, 7.28) for i in range(14)], trim, 0.006)
    box("Trim", (length, 0.14, 0.055), [(0, 0.135, 7.26 + j * 3.93) for j in range(8)], trim, 0.004)
    box(
        "Anchor",
        (0.175, 0.208, 0.181),
        [((i - 6.5) * width * 2, 0.197, 7.26 + j * 3.93) for i in range(14) for j in range(8)],
        wall,
        0.021,
    )
    for offset in (-15.3, 2.2, 17.67):
        box("Light well", (4, 0.22, 5.5), [(offset, 0.21, 28.67)], trim, 0.025)
        box(
            "Sunshade", (4.17, 0.46, 0.052), [(offset, 0.31, 28.75 + k * 0.25) for k in range(22)], cool, 0.01
        )
    # Continue the facade around the mapped corner north of the sign.
    index = next(i for i, p in enumerate(ring) if Vector(p) == b)
    corner = max((Vector(ring[(index + step) % len(ring)]) for step in (-1, 1)), key=lambda p: p.y)
    kink = corner - b
    outside = Vector((kink.y, -kink.x)).normalized()
    yaw2 = math.atan2(kink.y, kink.x)

    def wing(label, size, offsets, material):
        centers = [(*(b + kink * along + outside * depth), z) for along, depth, z in offsets]
        for part in blocks(label, size, centers, material, bevel=0.006):
            part.rotation_euler.z = yaw2

    wing("Louvres", (kink.length, 0.209, 0.12), [(0.5, 0.153, 8.5 + i * 0.41) for i in range(63)], cool)
    wing("Mullions", (0.129, 0.39, 26), [(i / 7, 0.166, 8.34) for i in range(8)], trim)
    wing("Panel gap", (kink.length, 0.10, 0.067), [(0.5, 0.315, 8.45 + i * 3.2) for i in range(9)], trim)
    z = rail_height + 7.21
    anchor = 16.8
    plate = bezel("Sign", xyz(anchor, 0.355, z), (8.3, 0.35, 2.42), 0.77, aqua, 0.026)
    plate.rotation_euler.z = yaw
    for body, size, level, mat in (("BLOK M", 1.74, z, lettering), ("PLAZA", 1.84, z + 2.24, gold)):
        label = print_on("Mall name", font, body, xyz(anchor, 0.59, level), size, mat, 1.05)
        label.rotation_euler.z = yaw
        label.data.extrude = 0.113
        label.data.bevel_depth = 0.008
        if body == "PLAZA":
            label.data.shear = 0.18
