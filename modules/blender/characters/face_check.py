"""Check evaluated speech controls and the signed lip gap of a calibrated deforming rig."""

from math import isfinite

import bpy
from filmkit.articulation import CONTACTS
from filmkit.lips import controls as speech_controls
from filmkit.lips import poses
from filmkit.plan import digest
from mathutils import Vector

from .channels import intervals
from .contact import Contact
from .speech import EXPRESSION_KEYS, speech_mapping


def _span(mesh, a, b, actor, unit):
    if (
        mesh.type != "MESH"
        or mesh.find_armature() != actor.root
        or a == b
        or any(type(i) is not int or not 0 <= i < len(mesh.data.vertices) for i in (a, b))
        or any(m.show_viewport != m.show_render for m in mesh.modifiers)
    ):
        raise ValueError("Select two distinct rest vertices on a rigid part attached to this actor")
    delta = mesh.data.vertices[a].co - mesh.data.vertices[b].co
    length = (mesh.matrix_world.to_3x3() @ delta).length * unit
    if not isfinite(length) or length <= 0:
        raise ValueError("Invalid rest length for a rigid span")
    return dict(mesh=mesh.name, pair=[a, b], rest_m=length, error_m=0, worst_frame=None)


def _measure_span(mesh, record, graph, frame, unit):
    current = mesh.evaluated_get(graph)
    verts = current.data.vertices
    if len(verts) != len(mesh.data.vertices):
        raise ValueError("Check rigid spans before topology-changing modifiers")
    a, b = record["pair"]
    length = (current.matrix_world.to_3x3() @ (verts[a].co - verts[b].co)).length * unit
    if not isfinite(length):
        raise ValueError("Nonfinite rigid span")
    error = abs(length - record["rest_m"])
    if error > record["error_m"] or record["worst_frame"] is None:
        record.update(error_m=error, worst_frame=frame, measured_m=length)


def audit(
    actor,
    track,
    role,
    *,
    names=None,
    lips=None,
    pairs=(),
    closed_m=0.002,
    open_m=0.035,
    expressions=None,
    contacts=(),
    separations=(),
    substeps=1,
    rigid=(),
    rigid_tolerance_m=0.0001,
):
    """Use lips=(mesh, upper, lower), plus optional lateral pairs of vertex indices.

    Indices refer to the unmasked deformation cage. Tolerances are in metres.
    """
    scene = bpy.context.scene
    channels = speech_controls(track, role)
    mapping = speech_mapping(actor, channels, names)
    if (
        not 0 <= closed_m < open_m
        or not isfinite(open_m)
        or not 0 <= rigid_tolerance_m < float("inf")
        or scene.render.fps != track["fps"]
        or scene.render.fps_base != 1
    ):
        raise ValueError("Check lip tolerances and shot rate")
    if pairs and not lips:
        raise ValueError("Provide the central landmarks before adding lateral pairs")
    landmarks = []
    if lips:
        mesh, upper, lower = lips
        landmarks = [(upper, lower), *pairs]
        indices = [n for a, b in landmarks for n in (a, b)]
        if (
            any(type(n) is not int or not 0 <= n < len(mesh.data.vertices) for n in indices)
            or len(set(indices)) != len(indices)
            or not any(
                m.type == "ARMATURE" and m.object == actor.root and m.show_viewport and m.show_render
                for m in mesh.modifiers
            )
            or "head" not in actor.root.pose.bones
        ):
            raise ValueError("Use distinct landmarks on the active face of the bound actor")
    keys = [[block[name] for block in actor.keys if name in block] for name in mapping.values()]
    result = dict(
        role=role,
        track=digest(track),
        frames=0,
        active_frames=0,
        closures=[],
        issues=[],
        missing=[name for name, group in zip(channels, keys) if not group],
    )
    if not keys[0]:
        raise ValueError("No jaw control on actor")
    unit = scene.unit_settings.scale_length
    spans = [(mesh, _span(mesh, a, b, actor, unit)) for mesh, a, b in rigid]
    checks = [
        Contact(actor.root, a, ga, b, gb, channels=channels, channel=channel, limit_m=limit)
        for channel, a, ga, b, gb, limit in contacts
    ]
    guards = [Contact(actor.root, *args) for args in separations]
    steps = intervals(substeps)
    if guards:
        result["separations"] = [guard.report for guard in guards]
    result.update(substeps=substeps, geometry_samples=0)
    checkpoints = {}
    for name, points in (expressions or {}).items():
        controls = [block[name] for block in actor.keys if name in block]
        if not controls:
            result["missing"].append(name)
        for frame, amount in points:
            if not track["first"] <= frame < track["stop"]:
                raise ValueError("Acting key outside speech audit interval")
            checkpoints.setdefault(frame, []).append((name, controls, amount))
    neutral = {}
    if expressions is not None:
        # Only check this rig's performance controls. Identity, correctives, gaze and speech are separate.
        driven = set(expressions) | set(mapping.values())
        for block in actor.keys:
            registered = block[0].id_data.get("filmkit_expression_controls", {})
            for name in sorted((EXPRESSION_KEYS | set(registered) | set(CONTACTS)) - driven):
                if name in block:
                    neutral.setdefault(name, []).append(block[name])
                elif name in registered:
                    result["missing"].append(name)
        result["neutral_controls"] = dict.fromkeys(neutral, 0.0)
    previous = scene.frame_current, scene.frame_subframe
    distances = [[] for _ in landmarks]
    jaw = []
    try:
        for frame, expected in poses(track, role):
            scene.frame_set(frame)
            result["frames"] += 1
            result["active_frames"] += int(max(expected) > 0.05)
            for name, controls in neutral.items():
                peak = max(abs(k.value) if isfinite(k.value) else 1 for k in controls)
                prior = result["neutral_controls"][name]
                if prior <= 0.001 < peak:
                    result["issues"].append(dict(frame=frame, code="undirected_expression", channel=name))
                result["neutral_controls"][name] = max(peak, prior)
            for name, controls, target in checkpoints.get(frame, []):
                if any(k.mute or not isfinite(k.value) or abs(k.value - target) > 0.001 for k in controls):
                    result["issues"].append(dict(frame=frame, code="expression_mismatch", channel=name))
            for name, group, value in zip(channels, keys, expected, strict=True):
                if any(k.mute or not isfinite(k.value) or abs(k.value - value) > 0.001 for k in group):
                    result["issues"].append(dict(frame=frame, code="control_mismatch", channel=name))
            closure = expected[3] >= 0.9
            if closure:
                result["closures"].append(frame)
            if not (lips or spans or checks or guards):
                continue
            jaw.append(expected[0])
            for offset in (0, *steps) if frame + 1 < track["stop"] else (0,):
                if offset:
                    scene.frame_set(frame, subframe=offset)
                instant = frame + offset
                result["geometry_samples"] += 1
                graph = bpy.context.evaluated_depsgraph_get()
                for idx, check in enumerate(checks):
                    if code := check.measure(graph, instant, None if offset else expected, unit):
                        result["issues"].append(dict(frame=instant, code=code, contact=idx))
                for idx, guard in enumerate(guards):
                    if code := guard.measure(graph, instant, None, unit):
                        result["issues"].append(dict(frame=instant, code=code, separation=idx))
                for part, record in spans:
                    _measure_span(part, record, graph, instant, unit)
                if not lips:
                    continue
                obj = mesh.evaluated_get(graph)
                if len(obj.data.vertices) != len(mesh.data.vertices):
                    raise ValueError("Use lip landmark QA before topology-changing modifiers")
                rig = actor.root.evaluated_get(graph)
                head = rig.pose.bones["head"]
                matrix = rig.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()
                up = (matrix.to_3x3() @ Vector((0, 0, 1))).normalized()
                for index, (upper, lower) in enumerate(landmarks):
                    delta = obj.data.vertices[upper].co - obj.data.vertices[lower].co
                    gap = (obj.matrix_world.to_3x3() @ delta).dot(up) * scene.unit_settings.scale_length
                    if not isfinite(gap):
                        raise ValueError("Nonfinite mouth position")
                    distances[index].append(gap)
                    if gap < -0.0005 or gap > open_m or not offset and closure and gap > closed_m:
                        result["issues"].append(dict(frame=instant, code="lip_gap", gap_m=gap, pair=index))
    finally:
        scene.frame_set(previous[0], subframe=previous[1])
    if checks:
        result["contacts"] = [check.report for check in checks]
        for idx, check in enumerate(checks):
            if not check.report["peaks"]:
                result["issues"].append(dict(frame=track["first"], code="unsampled_contact", contact=idx))
    if spans:
        result["rigid_spans"] = [r for _, r in spans]
        result["rigid_tolerance_m"] = rigid_tolerance_m
        for index, (_, record) in enumerate(spans):
            if record["error_m"] > rigid_tolerance_m:
                result["issues"].append(
                    dict(frame=record["worst_frame"], code="rigid_deformation", span=index)
                )
    if landmarks and jaw:
        # A normal jaw curve can drive a shape key with no deformation at all.
        central = distances[0]
        result["gap_m"] = [min(central), max(central)]
        result["landmarks"] = [
            dict(pair=list(pair), gap_m=[min(gaps), max(gaps)]) for pair, gaps in zip(landmarks, distances)
        ]
        if max(jaw) - min(jaw) >= 0.25 and max(central) - min(central) < 0.0001:
            result["issues"].append(dict(frame=track["first"] + jaw.index(max(jaw)), code="frozen_lips"))
    return result
