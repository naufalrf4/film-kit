"""Camera-scale interpretation of the two figures. Axes follow the south-facing lens."""

from math import cos, pi, sin, tau

import bpy
from mathutils import Vector
from shots.delivery.actors import Actor

from modules.blender.architecture.city import mesh


def _dress(root, material):
    vertices, faces = [], []
    segments = 48
    for row, (z, r) in enumerate(
        ((1.105, 0.137), (1.04, 0.142), (0.94, 0.172), (0.82, 0.202), (0.65, 0.239), (0.532, 0.274))
    ):
        for i in range(segments):
            a = i * tau / segments
            fold = (sin(9 * a + z) + 0.65 * cos(5 * a - 3 * z)) * 0.004 * row
            vertices.append(
                (
                    (r + fold) * cos(a) + 0.006 * row,
                    (r * 0.85 + fold) * sin(a),
                    z + (0.033 * cos(a) + 0.017 * sin(3 * a)) * (row / 5) ** 3,
                )
            )
            if row:
                u = row * segments + i
                v = row * segments + (i + 1) % segments
                faces.append((u, v, v - segments, u - segments))
    obj = mesh("Draped bronze", vertices, faces, material)
    obj.parent = root
    obj.modifiers.new("Hem", "SOLIDIFY").thickness = 0.013


def _bouquet(actor, material):
    bpy.context.view_layer.update()
    hand = actor.root.pose.bones["hand_l"]
    grip = hand.head.lerp(hand.tail, 0.69)
    stems = bpy.data.curves.new("Stems", "CURVE")
    stems.dimensions = "3D"
    stems.bevel_depth, stems.bevel_resolution = 0.009, 1
    stems.materials.append(material)
    obj = bpy.data.objects.new("Spray", stems)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = actor.root
    for i in range(14):
        angle = i * 2.4
        offset = Vector((0.083 + 0.122 * cos(angle), 0.097 * sin(angle), 0.235 + 0.052 * sin(i * 3.1)))
        if i < 4:
            offset *= 0.82
        position = grip + offset
        line = stems.splines.new("POLY")
        line.points.add(1)
        line.points[0].co = (*(grip - 0.53 * offset), 1)
        line.points[1].co = (*position, 1)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.048 + 0.019 * cos(i))
        flower = bpy.context.object
        flower.parent, flower.location = actor.root, position
        flower.data.materials.append(material)


def statue(cache, center, bronze):
    for sign in (-1, 1):
        female = sign < 0
        actor = Actor(cache, "Welcome", female=female, hair="short02", detail=False)
        actor.pose(
            right=(-0.497, -0.153, 1.868),
            right_dir=(-0.61, -0.12, 0.81),
            left=(0.676, -0.049, 1.28) if female else (0.685, 0.156, 1.43),
            left_dir=(0.92, -0.09, -0.25) if female else (0.91, 0.12, 0.017),
            left_foot=(0.162, -0.189, 0.086),
            right_foot=(-0.163, 0.191, 0.088),
            head=(-0.12, 0.022, 0.065),
            torso=(0.055, -0.054, 0.035),
            grip=(0.76 if female else 0.11, 0.015),
            right_twist=-0.45,
        )
        actor.root.rotation_euler.z = pi
        actor.root.scale = (2.75 if female else 2.88,) * 3
        actor.root.location = (center[0] + sign * 0.86, center[1], 10.08)
        for obj in actor.meshes.values():
            for slot in obj.material_slots:
                slot.material = bronze
        if female:
            _dress(actor.root, bronze)
            _bouquet(actor, bronze)
