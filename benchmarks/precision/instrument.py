"""Original marine compass. Only the stepped bezel crosses the GLB boundary."""

from math import cos, exp, pi, radians, sin, tau

import bpy
from form import mesh, surface
from meridian import PROFILE, SEGMENTS

from modules.forma.exchange import solid


def turned(name, profile, mat, count=SEGMENTS):
    coords = [(cos(tau * j / count), sin(tau * j / count)) for j in range(count)]
    verts = [(r * x, r * y, z) for r, z in profile for x, y in coords]
    faces = []
    for i in range(len(profile)):
        lo, hi = i * count, ((i + 1) % len(profile)) * count
        for j in range(count):
            k = (j + 1) % count
            faces.append((lo + j, lo + k, hi + k, hi + j))
    obj = mesh(name, (0, 0, 0), verts, faces, mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.set_sharp_from_angle(angle=radians(25))
    return obj


def disc(name, r, bottom, top, mat, bevel=0.0001):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=128, radius=r, depth=top - bottom, location=(0, 0, (bottom + top) / 2)
    )
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    obj.data.set_sharp_from_angle(angle=radians(25))
    mod = obj.modifiers.new("Edge reflection", "BEVEL")
    mod.width, mod.segments, mod.harden_normals = bevel, 3, True
    return obj


def line(radius, width, z, mat):
    return turned("Inlay", [(radius - width / 2, z), (radius + width / 2, z), (radius, z + width / 4)], mat)


def repeats(obj, count):
    for i in range(1, count):
        copy = obj.copy()
        bpy.context.scene.collection.objects.link(copy)
        copy.rotation_euler.z += tau * i / count


def index(name, y, length, width, z, depth, mat, bevel, *, diamond=False):
    w = width / 2
    outline = [(-w, y), (w, y), (w, y + length), (-w, y + length)]
    if diamond:
        outline = [(0, y), (w, y + length * 0.63), (0, y + length), (-w, y + length * 0.63)]
    verts = [(x, p, h) for h in (z, z + depth) for x, p in outline]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    return mesh(name, (0, 0, 0), verts, faces, mat, bevel)


def lance(name, angle, base, w, reach, z, height, left, right):
    """Folded metal. Change the material on one flank so its edge survives a small preview."""
    verts = [
        (0, 0, z),
        (w, base, z),
        (0, reach, z),
        (-w, base, z),
        (0, base, z + height),
        (0, base, z - height * 0.12),
    ]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    obj = mesh(name, (0, 0, 0), verts, faces, left)
    obj.data.materials.append(right)
    obj.data.polygons[0].material_index = obj.data.polygons[1].material_index = 1
    obj.rotation_euler.z = angle
    return obj


def guilloche(mat):
    # Each oscillating line gets its own angular offset, like a rose engine.
    verts, faces = [], []
    count = 144
    for i in range(count):
        a = tau * i / count
        radius = 0.022 + 0.0063 * cos(8 * a)
        for r in (radius - 0.00007, radius + 0.00007):
            verts.append((r * cos(a), r * sin(a), 0.00848))
        j, k = 2 * i, 2 * ((i + 1) % count)
        faces.append((j, j + 1, k + 1, k))
    strand = mesh("Guilloche", (0, 0, 0), verts, faces, mat)
    for i in range(1, 10):
        copy = strand.copy()
        bpy.context.scene.collection.objects.link(copy)
        copy.rotation_euler.z = tau * i / 80


def build(glb, sha256=None):
    def lathe():
        return turned("Meridian", PROFILE, surface("Meridian alloy", (0.656, 0.196, 0.0153), 1, 0.26))

    rim = solid(
        glb,
        build=lathe,
        sha256=sha256,
        bounds=((-0.048, -0.048, 0.002), (0.048, 0.048, 0.0117)),
        pbr=(1, 0.26),
        genus=1,
        landmarks=[(r, 0, z) for r, z in PROFILE],
    )
    print("Provenance", rim["filmkit_source"], rim.get("filmkit_sha256", ""), "genus", rim["filmkit_genus"])
    brass = surface("Spun brass", (0.86, 0.485, 0.157), 0.98, 0.255, grain=7200)
    champagne = surface("Champagne", (0.995, 0.772, 0.429), 0.89, 0.26)
    oxide = surface("Oxidised recess", (0.10, 0.040, 0.015), 0.91, 0.36)
    midnight = surface("Midnight enamel", (0.003, 0.014, 0.023), 0.69, 0.32, coat=0.06, grain=3800)
    inset = surface("Azimuth", (0.004, 0.026, 0.039), 0.73, 0.34, grain=2600)
    ivory = surface("Ivory lacquer", (0.90, 0.758, 0.474), 0.32, 0.295, coat=0.27)
    red = surface("Vermilion", (0.82, 0.019, 0.005), 0.22, 0.30, coat=0.1)
    red_dark = surface("Vermilion shadow", (0.34, 0.009, 0.004), 0.23, 0.28)
    for mat in (red, red_dark):
        mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.18
    silver = surface("Palladium", (0.73, 0.831, 0.856), 0.82, 0.22)
    silver_dark = surface("Slate", (0.20, 0.34, 0.39), 0.68, 0.34)
    rim.data.materials[0] = brass

    disc("Foot", 0.045, 0, 0.002, oxide, 0.00055)
    disc("Skirt", 0.0462, 0.0009, 0.002, brass, 0.00034)
    disc("Face", 0.0415, 0.0041, 0.00839, midnight)
    disc("Rose field", 0.0303, 0.00839, 0.00846, inset, 0.00003)
    repeats(index("Coin edge", 0.04726, 0.00062, 0.00092, 0.00453, 0.00376, brass, 0.00024), 144)
    guilloche(surface("Engine turning", (0.079, 0.163, 0.163), 0.55, 0.37))
    line(0.04647, 0.00035, 0.01065, oxide)
    for r, w in (
        (0.04036, 0.00023),
        (0.035, 0.00022),
        (0.03055, 0.00029),
        (0.0299, 0.00013),
        (0.017, 0.0002),
    ):
        line(r, w, 0.00846, brass)

    # Each family shares one mesh. 60 short marks plus 12 raised hour markers.
    for i in range(1, 6):
        length = 0.00312 if i == 3 else 0.00187
        mark = index("Minute", 0.0397 - length, length, 0.00034, 0.00839, 0.00018, ivory, 0.00006)
        mark.rotation_euler.z = radians(5 * i)
        repeats(mark, 12)
    repeats(index("Hour", 0.0355, 0.00425, 0.00118, 0.00839, 0.00048, champagne, 0.00012), 12)
    repeats(index("Facet", 0.03115, 0.00318, 0.00157, 0.00839, 0.00029, brass, 0.00006, diamond=True), 12)
    for i in range(8):
        major = i % 2 == 0
        lance(
            "Compass rose",
            pi * i / 4,
            0.008,
            0.00325,
            0.029 if major else 0.021,
            0.00863,
            0.00039,
            champagne if major else brass,
            oxide if major else silver_dark,
        )

    pivot = bpy.data.objects.new("Needle swivel", None)
    bpy.context.scene.collection.objects.link(pivot)
    for angle, colors in ((0, (red, red_dark)), (pi, (silver, silver_dark))):
        needle = lance("Magnet", angle, 0.003, 0.00415, 0.034, 0.01012, 0.00102, *colors)
        needle.parent = pivot
    disc("Pivot", 0.00465, 0.00848, 0.0115, oxide, 0.00032)
    disc("Pivot rim", 0.00434, 0.0111, 0.0123, brass, 0.00038)
    disc("Bearing", 0.00285, 0.01228, 0.01251, midnight, 0.0001)
    disc("Pin", 0.0019, 0.01248, 0.01327, champagne, 0.00038)
    for frame in range(72):
        time = max(0, frame - 5) / 24
        pivot.rotation_euler.z = radians(
            -20 + 56 * exp(-1.86 * time) * (cos(6 * time) + 0.31 * sin(6 * time))
        )
        pivot.keyframe_insert("rotation_euler", index=2, frame=frame)
