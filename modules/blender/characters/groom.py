"""Tapered strand detail between ordered, artist-directed guides in rest space."""

from array import array
from math import isfinite, pi, sin
from random import Random

import bpy
from mathutils import Matrix, Vector


def hair(name, *, melanin=0.68, redness=0.32, roughness=0.39, variation=0.13):
    """A Cycles fibre shader. Melanin selects pigment, not a display RGB colour."""
    if not all(0 <= v <= 1 for v in (melanin, redness, roughness, variation)):
        raise ValueError("Use finite pigment and scattering values in [0,1]")
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    tree = mat.node_tree
    node = tree.nodes.new("ShaderNodeBsdfHairPrincipled")
    node.model = "CHIANG"
    node.parametrization = "MELANIN"
    for label, value in (
        ("Melanin", melanin),
        ("Melanin Redness", redness),
        ("Roughness", roughness),
        ("Radial Roughness", roughness),
        ("Random Color", variation),
        ("Random Roughness", variation),
    ):
        node.inputs[label].default_value = value
    tree.links.new(node.outputs[0], tree.get_output_node("CYCLES").inputs["Surface"])
    mat["filmkit_texture_exception"] = "Pigment and radial scattering vary by strand in Principled Hair"
    return mat


def strands(
    name, guides, material, *, between=12, radius_m=0.000045, flyaway_m=0.001, seed=1, rig=None, bone="head"
):
    """Interpolate neighbouring guides of equal point count, varying tips while anchoring the roots.

    Coordinates are Blender units, in armature rest space when using a bone. This rigid
    binding is for close-cropped hair, scalp detail or fur patches on a single rigid part.
    """
    if (
        type(between) is not int
        or between < 1
        or type(seed) is not int
        or not isfinite(radius_m)
        or radius_m <= 0
        or not isfinite(flyaway_m)
        or flyaway_m < 0
        or not material
        or rig is not None
        and (rig.type != "ARMATURE" or bone not in rig.data.bones)
    ):
        raise ValueError("Check strand settings, material and optional support bone")
    rows = [[Vector(p) for p in guide] for guide in guides]
    if len(rows) < 2 or len(rows[0]) < 3:
        raise ValueError("Provide at least two guides with three or more points")
    count = len(rows[0])
    for row in rows:
        if (
            len(row) != count
            or any(len(p) != 3 or not all(map(isfinite, p)) for p in row)
            or any((a - b).length < 1e-8 for a, b in zip(row, row[1:]))
        ):
            raise ValueError("Match guide lengths and remove coincident or invalid points")
    rng = Random(seed)
    unit = bpy.context.scene.unit_settings.scale_length
    coords, radii = array("f"), array("f")
    for a, b in zip(rows, rows[1:]):
        for n in range(between):
            mix = (n + rng.random()) / between
            width = radius_m * rng.uniform(0.74, 1.23) / unit
            lift = Vector([rng.uniform(-1, 1) for _ in range(3)]) * (flyaway_m / unit) * rng.random() ** 3
            phase = rng.uniform(-pi, pi)
            for i, (left, right) in enumerate(zip(a, b)):
                t = i / (count - 1)
                point = left.lerp(right, mix)
                coords.extend(point + lift * (t * sin(phase + 4 * t)))
                radii.append(width * (1 - 0.96 * t**4))
    data = bpy.data.hair_curves.new(name)
    data.add_curves([count] * ((len(rows) - 1) * between))
    data.attributes["position"].data.foreach_set("vector", coords)
    data.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", radii)
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if rig is not None:
        support = rig.data.bones[bone]
        obj.parent = rig
        obj.parent_type = "BONE"
        obj.parent_bone = bone
        pivot = support.matrix_local @ Matrix.Translation((0, support.length, 0))
        obj.matrix_parent_inverse = pivot.inverted()
    return obj
