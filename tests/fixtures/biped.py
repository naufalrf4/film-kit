"""A lightweight skinned Blender armature generated entirely in memory."""


def fixture():
    import bpy

    rig = bpy.data.objects.new("Walker", bpy.data.armatures.new("Bones"))
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones

    def bone(name, a, b, parent=None):
        entry = bones.new(name)
        entry.head, entry.tail = a, b
        if parent:
            entry.parent = bones[parent]

    prev = None
    for i, name in enumerate(("spine_01", "spine_02", "spine_03", "neck_01", "head")):
        bone(name, (0, 0, 0.86 + 0.15 * i), (0, 0, 1.01 + 0.15 * i), prev)
        prev = name
    vertices = []
    for side, sign in (("l", 1), ("r", -1)):
        thigh = (0.10 * sign, 0, 0.866)
        knee = (0.14 * sign, -0.037, 0.474)
        ankle = (0.18 * sign, -0.022, 0.069)
        shoulder = (0.17 * sign, -0.019, 1.32)
        elbow = (0.33 * sign, -0.02, 1.14)
        wrist = (0.45 * sign, -0.18, 1.015)
        bone("thigh_" + side, thigh, knee)
        bone("calf_" + side, knee, ankle, "thigh_" + side)
        bone("foot_" + side, ankle, (0.18 * sign, -0.14, 0.012), "calf_" + side)
        bone("clavicle_" + side, (0, 0, 1.31), shoulder, "spine_03")
        bone("upperarm_" + side, shoulder, elbow, "clavicle_" + side)
        bone("lowerarm_" + side, elbow, wrist, "upperarm_" + side)
        bone("hand_" + side, wrist, (0.49 * sign, -0.22, 0.94), "lowerarm_" + side)
        for i, digit in enumerate(("index", "middle", "ring", "pinky")):
            tip = (0.49 * sign, -0.23 + 0.017 * i, 0.94)
            bone(digit + "_01_" + side, tip, (0.508 * sign, tip[1] + 0.01 * (i - 1), 0.91), "hand_" + side)
        vertices.extend(
            [
                ((0.18 + x) * sign, y, 0.0)
                for x, y in ((-0.03, -0.19), (0.03, -0.19), (0.03, 0.04), (-0.03, 0.04))
            ]
        )
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh = bpy.data.meshes.new("Soles")
    mesh.from_pydata(vertices, [], [(0, 1, 2, 3), (4, 5, 6, 7)])
    shoes = bpy.data.objects.new("Shoes", mesh)
    bpy.context.scene.collection.objects.link(shoes)
    shoes.modifiers.new("Skin", "ARMATURE").object = rig
    shoes.parent = rig
    for side in ("l", "r"):
        shoes.vertex_groups.new(name="foot_" + side)
    return rig, shoes
