"""Sample independent rigid meshes in a scratch scene, then replay with local Blender keys."""

import json
import math
import random

import bpy
from filmkit.plan import digest
from filmkit.records import hashes, local, put
from filmkit.simulation import seal, verify

SOLVER = "Blender rigid body (Bullet)"
STAMP = "filmkit_simulation"


def _check_time(scene, spec):
    if scene != bpy.context.scene or scene.render.fps != spec["fps"] or scene.render.fps_base != 1:
        raise ValueError("Use the active scene and matching integer fps")


def _mesh(obj):
    if (
        obj.type != "MESH"
        or obj.parent
        or obj.constraints
        or obj.modifiers
        or obj.data.shape_keys
        or obj.library
        or obj.data.animation_data
        or any(abs(v - 1) > 1e-6 for v in (*obj.scale, *obj.delta_scale))
    ):
        raise ValueError(f"Expected a local standalone rigid mesh with applied scale: {obj.name}")
    return digest([[tuple(v.co) for v in obj.data.vertices], [tuple(p.vertices) for p in obj.data.polygons]])


def _pose(obj, previous=None):
    matrix = obj.matrix_world
    q = matrix.to_quaternion()
    # q and -q represent the same pose. Stay on the short arc between adjacent keys.
    if previous and sum(x * y for x, y in zip(previous[3:], q)) < 0:
        q.negate()
    return [*matrix.translation, *q]


def _check_pose(pose, previous):
    if (
        not isinstance(pose, list)
        or len(pose) != 7
        or any(type(v) not in (float, int) or not math.isfinite(v) for v in pose)
        or abs(math.hypot(*pose[3:]) - 1) > 1e-5
        or (previous and sum(a * b for a, b in zip(previous[3:], pose[3:])) < -1e-6)
    ):
        raise ValueError("Invalid position or discontinuous unit quaternion")


def _matches(obj, expected, frame):
    actual = _pose(obj, expected)
    if not all(abs(a - b) <= 1e-5 for a, b in zip(actual, expected, strict=True)):
        raise ValueError(f"Rigid transform mismatch: {obj.name} at {frame}")


def capture(scene, root, spec, shot, *, inputs, cache, start, stop, seed):
    """Step the fresh solver from frame 1. Frame 1 maps to local start, including negative warm-up."""
    _check_time(scene, spec)
    world = scene.rigidbody_world
    if (
        not world
        or not world.enabled
        or not world.collection
        or world.point_cache.is_baked
        or world.point_cache.use_disk_cache
        or world.point_cache.frame_start != 1
        or any(type(n) is not int for n in (start, stop, seed))
        or not inputs
        or not isinstance(inputs, list)
        or len(set(inputs)) != len(inputs)
        or not start <= shot["in"] < shot["out"] <= stop
        or world.point_cache.frame_end < stop - start
        or STAMP in scene
        or shot["simulation"] in inputs
        or cache in inputs
        or cache == shot["simulation"]
    ):
        raise ValueError("Expected a fresh in-memory rigid world covering warm-up and the whole shot")
    config = dict(
        solver=SOLVER,
        version=bpy.app.version_string,
        seed=seed,
        start=start,
        stop=stop,
        inputs=inputs,
        files=[cache],
    )
    source = dict(shot=shot["id"], fps=spec["fps"], config=config, inputs=hashes(root, inputs))
    bodies = {}
    objects = sorted(world.collection.all_objects, key=lambda obj: obj.name)
    for obj in objects:
        body = obj.rigid_body
        if not body or body.kinematic or obj.animation_data or (body.type == "ACTIVE" and not body.enabled):
            raise ValueError(f"Use unanimated passive colliders or dynamic bodies: {obj.name}")
        bodies[obj.name] = dict(mesh=_mesh(obj), active=body.type == "ACTIVE", poses=[])
    if not any(b["active"] for b in bodies.values()):
        raise ValueError("Expected a dynamic body")
    for offset in range(stop - start):
        scene.frame_set(1 + offset)
        for obj in objects:
            body = bodies[obj.name]
            poses = body["poses"]
            if offset and not body["active"]:
                _matches(obj, poses[0], offset + start)
                continue
            previous = poses[-1] if poses else None
            pose = _pose(obj, previous)
            _check_pose(pose, previous)
            poses.append(pose)
    if source["inputs"] != hashes(root, inputs):
        raise ValueError("Simulation inputs changed during the solve")
    put(root, cache, dict(format="rigid-v1", source=source, bodies=bodies))
    return seal(root, spec, shot, config, shot["simulation"])


def _check_keys(obj, start, poses):
    anim = obj.animation_data
    if not anim or not anim.action or anim.drivers or anim.nla_tracks or obj.rotation_mode != "QUATERNION":
        raise ValueError(f"Expected baked transform keys on {obj.name}")
    curves = [
        curve
        for layer in anim.action.layers
        for strip in layer.strips
        for bag in strip.channelbags
        for curve in bag.fcurves
    ]
    expected = {("location", k) for k in range(3)} | {("rotation_quaternion", k) for k in range(4)}
    if len(curves) != len(expected) or {(c.data_path, c.array_index) for c in curves} != expected:
        raise ValueError(f"Unexpected transform channels on {obj.name}")
    for curve in curves:
        if (
            curve.mute
            or curve.modifiers
            or len(curve.keyframe_points) != len(poses)
            or any(
                k.co.x != start + i or k.interpolation != "LINEAR"
                for i, k in enumerate(curve.keyframe_points)
            )
        ):
            raise ValueError(f"Expected dense linear transform keys on {obj.name}")
        # Opposite quaternion signs agree at whole frames but interpolate differently.
        index = curve.array_index + (3 if curve.data_path == "rotation_quaternion" else 0)
        if not all(abs(k.co.y - pose[index]) <= 1e-5 for k, pose in zip(curve.keyframe_points, poses)):
            raise ValueError(f"Rigid transform mismatch in baked keys on {obj.name}")


def _load(scene, root, spec, shot, *, binding):
    _check_time(scene, spec)
    identity = verify(root, spec, shot)
    receipt = json.loads(local(root, shot["simulation"]).read_text(encoding="utf-8"))
    config = receipt["config"]
    if (
        digest(receipt) != identity
        or config["solver"] != SOLVER
        or config["version"] != bpy.app.version_string
        or len(config["files"]) != 1
        or scene.rigidbody_world
        or any(o.rigid_body for o in scene.objects)
    ):
        raise ValueError("Use matching Blender and a playback scene without live rigid bodies")
    path = local(root, config["files"][0])
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or data.get("format") != "rigid-v1"
        or data.get("source") != {k: receipt[k] for k in ("fps", "shot", "config", "inputs")}
        or not isinstance(data.get("bodies"), dict)
        or not data["bodies"]
    ):
        raise ValueError("Rigid cache does not match its receipt")
    bpy.context.view_layer.update()
    targets = {}
    for name, body in data["bodies"].items():
        obj = scene.objects.get(name)
        if obj is None or not isinstance(body, dict) or _mesh(obj) != body.get("mesh"):
            raise ValueError(f"Missing or changed rigid mesh: {name}")
        active, poses = body.get("active"), body.get("poses")
        count = config["stop"] - config["start"] if active else 1
        if type(active) is not bool or not isinstance(poses, list) or len(poses) != count:
            raise ValueError(f"Incomplete rigid track: {name}")
        for index, pose in enumerate(poses):
            _check_pose(pose, poses[index - 1] if index else None)
        if binding or not active:
            if obj.animation_data:
                raise ValueError(f"Preserve existing animation on {name}")
            _matches(obj, poses[0], config["start"])
        else:
            _check_keys(obj, config["start"], poses)
        if active:
            targets[obj] = poses
    if not targets or identity != verify(root, spec, shot):
        raise ValueError("Missing dynamic bodies or changed simulation")
    return digest(identity), config, targets


def _compare(scene, config, targets):
    frames = list(range(config["start"], config["stop"]))
    random.Random(config["seed"]).shuffle(frames)
    frame, subframe = scene.frame_current, scene.frame_subframe
    try:
        for f in frames:
            scene.frame_set(f)
            for obj, poses in targets.items():
                _matches(obj, poses[f - config["start"]], f)
    finally:
        scene.frame_set(frame, subframe=subframe)
    return dict(frames=len(frames), bodies=len(targets), start=config["start"], stop=config["stop"])


def bind(scene, root, spec, shot):
    """Bind only verified samples to fresh objects. Stamp after checking every evaluated frame."""
    if STAMP in scene:
        raise ValueError("Bind into a fresh scene")
    stamp, config, targets = _load(scene, root, spec, shot, binding=True)
    original = {obj: (obj.rotation_mode, obj.matrix_world.copy()) for obj in targets}
    try:
        for obj, poses in targets.items():
            obj.rotation_mode = "QUATERNION"
            for frame, pose in enumerate(poses, config["start"]):
                obj.location, obj.rotation_quaternion = pose[:3], pose[3:]
                for field in ("location", "rotation_quaternion"):
                    if not obj.keyframe_insert(field, frame=frame):
                        raise ValueError(f"Cannot bind {obj.name} at {frame}")
            action = obj.animation_data.action
            for curve in action.layers[0].strips[0].channelbags[0].fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = "LINEAR"
            _check_keys(obj, config["start"], poses)
        report = _compare(scene, config, targets)
        if digest(verify(root, spec, shot)) != stamp:
            raise ValueError("Simulation changed during binding")
        scene[STAMP] = stamp
        return report
    except Exception:
        for obj, (mode, matrix) in original.items():
            obj.animation_data_clear()
            obj.rotation_mode, obj.matrix_world = mode, matrix
        raise


def audit(scene, root, spec, shot):
    """After reopening, compare evaluated keys to the sealed cache in seeded random order."""
    stamp, config, targets = _load(scene, root, spec, shot, binding=False)
    if scene.get(STAMP) != stamp:
        raise ValueError("Wrong simulation stamp")
    return _compare(scene, config, targets)
