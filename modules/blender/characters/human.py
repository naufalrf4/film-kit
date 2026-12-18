"""Grounded walking, seated driving and contact checks for a metred -Y biped."""

import json
from math import cos, hypot, isfinite, pi, sin, sqrt, tau

from filmkit.motion import contacts

from modules.blender.characters.performance import stride_time

STANCE = 0.535


def step(cycle, stride):
    """Local ankle travel, clearance, shoe pitch and support state for one stride."""
    t = cycle % 1
    u = max(0, (t - STANCE) / (1 - STANCE))
    swing = u * u * (3 - 2 * u)
    arc = sin(pi * u) ** 1.35
    return stride * (t - STANCE / 2 - swing), 0.085 * arc, 0.27 * sin(tau * u) * arc, t <= STANCE


def _shoe(actor):
    """Make only the rigid sole follow the foot bone. Keep ankle cuff deformation."""
    shoe = actor.meshes["Cloth_shoes"]
    heights = {}
    for side, sign in (("l", 1), ("r", -1)):
        bone = "foot_" + side
        verts = [v for v in shoe.data.vertices if v.co.x * sign > 0]
        if not verts or bone not in shoe.vertex_groups:
            raise ValueError("Expected separate left and right foot groups on one shoe mesh")
        low = min(v.co.z for v in verts)
        indices = [v.index for v in verts if v.co.z <= low + 0.046]
        for group in shoe.vertex_groups:
            if group.name in actor.root.data.bones:
                group.remove(indices)
        shoe.vertex_groups[bone].add(indices, 1, "REPLACE")
        heights[sign] = actor.root.data.bones[bone].head_local.z - low
    return shoe, heights


def _reach(root, side):
    bones = root.data.bones
    hip, knee, ankle = (bones[part + "_" + side].head_local for part in ("thigh", "calf", "foot"))
    return hip.copy(), (knee - hip).length + (ankle - knee).length - 0.006


def _prepare(actor):
    if hasattr(actor, "check_motion"):
        actor.check_motion()
    return actor.root


def _mark_keys(actor, frame, previous):
    root = actor.root
    root.keyframe_insert("location", frame=frame)
    for bone in getattr(actor, "motion_bones", root.pose.bones):
        # q and -q encode the same orientation. Avoid an unwinding limb at subframes.
        if bone.name in previous and previous[bone.name].dot(bone.rotation_quaternion) < 0:
            bone.rotation_quaternion.negate()
        previous[bone.name] = bone.rotation_quaternion.copy()
        bone.keyframe_insert("rotation_quaternion", frame=frame)
    eyes = getattr(actor, "eye_keys", None)
    if eyes is None:
        # External character adapters predate Biped and may use different eye controls.
        eyes = (key for keys in actor.keys for key in keys if key.name.startswith(("blink_", "look_")))
    for key in eyes:
        key.keyframe_insert("value", frame=frame)
    for key in getattr(actor, "_hair_motion", ()):
        key.keyframe_insert("value", frame=frame)


def walk(
    actor,
    start,
    direction,
    phase,
    fps,
    stop,
    *,
    ground=0,
    first=0,
    speed=1.16,
    cadence=1.0,
    heading=None,
    performance=None,
):
    """Bake a flat stride with an absolute metre scale and a one-frame IK sample step."""
    if (
        direction not in (-1, 1)
        or fps < 8
        or stop <= first
        or cadence <= 0
        or speed <= 0
        or len(start) != 2
        or type(first) is not int
        or type(stop) is not int
    ):
        raise ValueError("Invalid walking direction, time range or speed")
    if performance and (first, stop, fps) != (performance.first, performance.stop, performance.fps):
        raise ValueError("Match walk range and rate to the performance")
    yaw = direction * pi / 2 if heading is None else heading
    if not all(map(isfinite, (*start, phase, fps, ground, speed, cadence, yaw))):
        raise ValueError("Expected finite walk parameters")
    stride = speed / cadence
    if not 0.65 <= stride <= 1.45 or not 0.65 <= cadence <= 1.35:
        raise ValueError("Outside walking range. Use a separate run or shuffle rig.")
    root = _prepare(actor)
    if any(abs(s - 1) > 0.0001 for s in root.scale):
        raise ValueError("Apply armature scale before binding the walk")
    shoe, heights = _shoe(actor)
    reach = {1: _reach(root, "l"), -1: _reach(root, "r")}
    # Pre-shape the hip arc so reaching full stride does not introduce a vertical jerk.
    reach_peak = max(
        hip.z - heights[sign] - sqrt(length**2 - (stride * STANCE / 2 + abs(hip.y)) ** 2)
        for sign, (hip, length) in reach.items()
    )
    peak = max(0.036, reach_peak + 0.01 + max(0.0, stride - 1.2) * 0.03)
    root.rotation_euler.z = yaw
    root["filmkit_walk"] = json.dumps(
        {
            "first": first,
            "stop": stop,
            "fps": fps,
            "phase": phase,
            "stance": STANCE,
            "timing": performance.phase if performance else None,
            "cadence": cadence,
            "shoe": shoe.name,
            "ground": ground,
        }
    )
    rotations = {}
    for frame in range(first, stop):
        t = (frame - first) / fps
        beat = performance.pose(frame) if performance else None
        if beat:
            t = stride_time(t, (stop - first - 1) / fps, performance.phase)
        cycle = t * cadence + phase / tau
        a = cycle * tau
        sway = 0.017 * sin(a) + (0.009 * beat["weight"] if beat else 0)
        ankles, shoes = {}, {}
        # Lower both hips just enough to stay inside each leg's IK reach at heel strike.
        clearance = 0.023 + (peak - 0.023) * (0.5 + 0.5 * cos(2 * a - 0.22))
        for sign in (1, -1):
            travel, lift, pitch, _ = step(cycle + (sign < 0) * 0.5, stride)
            x = sign * 0.102 - sway
            z = heights[sign] + lift
            hip, length = reach[sign]
            d = hypot(x - hip.x, travel - hip.y)
            clearance = max(clearance, hip.z - z - sqrt(max(0.0, length**2 - d**2)))
            ankles[sign] = (x, travel, z)
            shoes[sign] = (pitch, 0.0, 0.0)
        for side, (x, y, z) in ankles.items():
            ankles[side] = (x, y, z + clearance)
        root.location = (
            start[0] + sin(yaw) * speed * t + cos(yaw) * sway,
            start[1] - cos(yaw) * speed * t + sin(yaw) * sway,
            ground - clearance,
        )
        swing = cos(a - 0.18)
        blink = max(0.0, 1 - abs((t + phase * 0.1) % 3.35 - 1.42) / 0.095)
        head = (0.015 - 0.009 * cos(2 * a), 0.012 * sin(a), direction * 0.085 - 0.05 * swing)
        torso = (0.046 + 0.008 * cos(2 * a), -0.026 * sin(a), 0.067 * swing)
        left, right = swing, swing
        if beat:
            left = swing * (1 + performance.bias)
            right = cos(a - 0.18 - performance.bias) * (1 - performance.bias)
            head = tuple(a + b for a, b in zip(head, beat["head"]))
            torso = tuple(a + b for a, b in zip(torso, beat["torso"]))
        actor.pose(
            left_foot=ankles[1],
            right_foot=ankles[-1],
            left_shoe=shoes[1],
            right_shoe=shoes[-1],
            left=(0.234, -0.073 + 0.174 * left, 0.85 + 0.025 * left * left - 0.008 * left),
            right=(-0.234, -0.073 - 0.174 * right, 0.85 + 0.025 * right * right + 0.008 * right),
            left_dir=(-0.04, 0.18 * left - 0.22, -1),
            right_dir=(0.04, -0.18 * right - 0.22, -1),
            head=head,
            torso=torso,
            look=beat["look"] if beat else (0, 0),
            hair_swing=0.38 + 0.25 * sin(2 * a - 0.38),
            grip=0.32,
            blink=beat["blink"] if beat else blink,
        )
        _mark_keys(actor, frame, rotations)
    return root


def stand(actor, start, performance, *, ground=0, heading=0, left_hand=None, right_hand=None):
    """Keep soles planted. A directed hand can move independently of gaze and body weight."""
    for hand in (left_hand, right_hand):
        if hand is not None and (hand.frames[0] < performance.first or hand.frames[-1] >= performance.stop):
            raise ValueError("Gesture keys outside the performance")
    if len(start) != 2 or not all(map(isfinite, (*start, ground, heading))):
        raise ValueError("Expected finite XY, ground and heading")
    root = _prepare(actor)
    shoe, heights = _shoe(actor)
    reach = {1: _reach(root, "l"), -1: _reach(root, "r")}
    root.rotation_euler.z = heading
    root["filmkit_walk"] = json.dumps(
        dict(
            first=performance.first,
            stop=performance.stop,
            fps=performance.fps,
            phase=0,
            cadence=0,
            stance=1,
            shoe=shoe.name,
            ground=ground,
        )
    )
    rotations = {}
    for frame in range(performance.first, performance.stop):
        beat = performance.pose(frame)
        shift = 0.054 * beat["weight"]
        feet = {}
        drop = 0.016
        for sign in (1, -1):
            hip, length = reach[sign]
            x, y = sign * 0.105 - shift, sign * 0.047
            d = hypot(x - hip.x, y - hip.y)
            drop = max(drop, hip.z - heights[sign] - sqrt(max(0, length**2 - d**2)))
            feet[sign] = (x, y)
        root.location = (start[0] + cos(heading) * shift, start[1] + sin(heading) * shift, ground - drop)
        lift = 0.003 * beat["breath"]
        left = (
            left_hand.sample(frame)
            if left_hand
            else ((0.241, -0.068 - 0.24 * shift, 0.82 + lift), (-0.075, -0.14, -1), 0, 0.29, 0)
        )
        right = (
            right_hand.sample(frame)
            if right_hand
            else ((-0.238, -0.092 + 0.18 * shift, 0.83 + lift), (0.065, -0.17, -1), 0, 0.29, 0)
        )
        actor.pose(
            left_foot=(*feet[1], heights[1] + drop),
            right_foot=(*feet[-1], heights[-1] + drop),
            left=left[0],
            right=right[0],
            left_dir=left[1],
            right_dir=right[1],
            left_twist=left[2],
            right_twist=right[2],
            grip=(left[3], right[3]),
            shoulders=(left[4], right[4]),
            relax=(left_hand is not None, right_hand is not None),
            head=beat["head"],
            torso=beat["torso"],
            blink=beat["blink"],
            look=beat["look"],
        )
        _mark_keys(actor, frame, rotations)
    return root


def audit_walk(root, ground=None):
    """Check evaluated sole vertices and cumulative drift for each support interval."""
    import bpy

    config = json.loads(root["filmkit_walk"])
    shoe = bpy.data.objects[config["shoe"]]
    scene = bpy.context.scene
    groups = {}
    for side, sign in (("left", 1), ("right", -1)):
        verts = [v for v in shoe.data.vertices if v.co.x * sign > 0]
        low = min(v.co.z for v in verts)
        groups[side] = [v.index for v in verts if v.co.z <= low + 0.046]

    def samples():
        first = config["first"]
        for frame in range(first, config["stop"]):
            scene.frame_set(frame)
            obj = shoe.evaluated_get(bpy.context.evaluated_depsgraph_get())
            if len(obj.data.vertices) != len(shoe.data.vertices):
                raise ValueError("Shoe topology must remain stable during contact review")
            matrix = obj.matrix_world
            elapsed = stride_time(
                (frame - first) / config["fps"],
                (config["stop"] - first - 1) / config["fps"],
                config.get("timing"),
            )
            cycle = elapsed * config["cadence"] + config["phase"] / tau
            feet = {}
            for side, indices in groups.items():
                pts = [matrix @ obj.data.vertices[i].co for i in indices]
                support = (cycle + (side == "right") * 0.5) % 1 <= config.get("stance", STANCE)
                feet[side] = (
                    sum(p.x for p in pts) / len(pts),
                    sum(p.y for p in pts) / len(pts),
                    min(p.z for p in pts),
                    support,
                )
            yield frame, feet

    before, subframe = scene.frame_current, scene.frame_subframe
    try:
        return contacts(samples(), config["ground"] if ground is None else ground)
    finally:
        scene.frame_set(before, subframe=subframe)


def _grasp(root):
    """Leave room for the rim between the opposed thumb and the curled fingers."""
    from mathutils import Quaternion

    for side, sign in (("l", 1), ("r", -1)):
        for digit, amount in (("index", 0.832), ("ring", 0.91), ("pinky", 0.82)):
            for joint in range(1, 4):
                bone = root.pose.bones.get(f"{digit}_0{joint}_{side}")
                if bone:
                    q = bone.rotation_quaternion
                    bone.rotation_quaternion = Quaternion(q.axis, q.angle * amount)
        thumb = root.pose.bones.get("thumb_01_" + side)
        if thumb:
            basis = thumb.bone.matrix_local.to_quaternion()
            oppose = Quaternion((1, 0, 0), 0.131) @ Quaternion((0, 0, 1), -0.211 * sign)
            thumb.rotation_quaternion = basis.inverted() @ oppose @ basis


def seat_driver(
    actor,
    car,
    *,
    seat=(0.423, 0.038, -0.218),
    wheel=(0.415, 0.548, 0.966),
    radius=0.164,
    tilt=0.27,
    glance=(),
):
    """Pose a passenger-car driver in a +Y vehicle. Glance pairs are (frame, yaw radians)."""
    if radius <= 0 or not all(map(isfinite, (*seat, *wheel, radius, tilt))):
        raise ValueError("Expected finite seat and steering wheel positions in car space")
    root = _prepare(actor)
    root.parent = car
    root.location = seat
    root.rotation_euler.z = pi
    # Target the wrists behind the tilted rim, leaving space for the curled palm.
    dx = wheel[0] - seat[0]
    dy = wheel[1] - seat[1]
    dz = wheel[2] - seat[2]
    rise = radius * 0.48
    hands = [
        (side * radius * 0.96 - dx, -dy - rise * sin(tilt) + 0.0977, dz + rise * cos(tilt) - 0.0009)
        for side in (1, -1)
    ]
    previous, rotations = None, {}
    for frame, yaw in glance or [(None, 0.0)]:
        if not isfinite(yaw) or abs(yaw) > 0.9 or (previous is not None and frame <= previous):
            raise ValueError("Expected increasing frames and a subtle glance")
        actor.pose(
            left=hands[0],
            right=hands[1],
            left_dir=(0.365, -1, 0.082),
            right_dir=(-0.365, -1, 0.082),
            left_twist=0.204,
            right_twist=-0.204,
            left_foot=(0.12, -0.61, 0.59),
            right_foot=(-0.14, -0.60, 0.60),
            torso=(0.044, 0, yaw * 0.12),
            head=(0.01, 0, yaw),
            look=(yaw * 0.6, 0.03),
            grip=0.648,
        )
        _grasp(root)
        if frame is not None:
            _mark_keys(actor, frame, rotations)
        previous = frame
    return root
