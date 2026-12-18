"""Bake named speakers on a fresh face while preserving existing eye and body acting."""

from filmkit.articulation import CONTACTS, SPEECH
from filmkit.lips import controls, poses
from filmkit.plan import digest

from .channels import animated, intervals

# Default controls on the kit's test actors. Custom sculpts register on their own Key datablock.
EXPRESSION_KEYS = frozenset(
    {
        "brow_l",
        "brow_r",
        "pinch",
        "squint",
        "corner",
        "cheek_l",
        "cheek_r",
        "press_l",
        "press_r",
        "smile_l",
        "smile_r",
    }
)


def add_expression(mesh, name):
    """Create an inactive relative expression on an isolated rig. Keep original identity morphs untouched."""
    data = getattr(mesh.data, "shape_keys", None)
    if (
        mesh.type != "MESH"
        or mesh.data.users != 1
        or data is None
        or not data.use_relative
        or not isinstance(name, str)
        or not name.strip()
        or name != name.strip()
        or len(name.encode("utf-8")) > 63
        or name in data.key_blocks
        or name in SPEECH
        or name.startswith(("look_", "blink_", "AU"))
    ):
        raise ValueError("Choose a fresh expression name on a unique mesh with a relative Basis")
    controls = dict(data.get("filmkit_expression_controls", {}))
    shape = mesh.shape_key_add(name=name, from_mix=False)
    shape.value = 0
    controls[shape.name] = True
    data["filmkit_expression_controls"] = controls
    return shape


def _bindings(actor, names):
    bindings = {}
    for keys in actor.keys:
        for channel, name in names.items():
            if name not in keys:
                continue
            key = keys[name]
            if key == keys[0] or not key.id_data.use_relative:
                raise ValueError(f"Expected a relative control separate from the reference shape: {name}")
            if animated(key.id_data, {key.path_from_id("value")}):
                raise ValueError(f"Use a fresh face. Existing animation on {name}")
            if key.mute or key.slider_min > 0 or key.slider_max < 1:
                raise ValueError(f"Expected active shape key {name} covering [0,1]")
            bindings.setdefault(channel, []).append(key)
    return bindings


def blend_poses(actor, beats):
    """Each sparse pose names only its active expression controls. Omitted keys relax to zero."""
    names = {key for _, pose in beats for key in pose}
    if not names or len(beats) < 2:
        raise ValueError("Set at least two directed expression poses")
    expressions(actor, {key: [(frame, pose.get(key, 0)) for frame, pose in beats] for key in sorted(names)})


def _validate_expressions(actor, curves):
    """Choose a few deliberate accents. Match brows across the face and attached geometry."""
    from math import isfinite

    if set(curves) & SPEECH or any(name.startswith(("blink_", "look_")) for name in curves):
        raise ValueError("Keep articulation and gaze separate from emotional expressions")
    bindings = _bindings(actor, {name: name for name in curves})
    for name, points in curves.items():
        if name not in bindings or not points:
            raise ValueError(f"Missing expression channel or keys for {name}")
        prior = None
        for frame, value in points:
            if (
                type(frame) is not int
                or prior is not None
                and frame <= prior
                or type(value) not in (float, int)
                or not isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError("Use ordered expression frames and weights in [0,1]")
            prior = frame
    return bindings


def _apply_expressions(curves, bindings):
    for name, points in curves.items():
        for frame, value in points:
            for key in bindings[name]:
                key.value = value
                key.keyframe_insert("value", frame=frame)


def expressions(actor, curves):
    """Apply rig-native curves on a single face without requiring a project."""
    _apply_expressions(curves, _validate_expressions(actor, curves))


def direct(scene, shot, actors):
    """Validate the complete cast before adding any emotional keys."""
    from filmkit.acting import expression_tracks

    if "filmkit_expressions" in scene:
        raise ValueError("Direct a fresh shot to preserve the current acting")
    tracks = expression_tracks(shot)
    if set(tracks) - actors.keys() or len({actors[role].root for role in tracks}) != len(tracks):
        raise ValueError("Assign a distinct actor to each directed face")
    checked = {}
    occupied = set()
    for role, curves in tracks.items():
        checked[role] = _validate_expressions(actors[role], curves)
        blocks = {k.id_data for keys in checked[role].values() for k in keys}
        if occupied & blocks:
            raise ValueError("Directed actors cannot share face data")
        occupied.update(blocks)
    for role, curves in tracks.items():
        _apply_expressions(curves, checked[role])
    scene["filmkit_expressions"] = digest(tracks)


def speech_mapping(actor, channels, aliases=None):
    """Use the same control ownership checks when baking and inspecting a reopened face."""
    aliases = {} if aliases is None else aliases
    if not isinstance(aliases, dict) or aliases.keys() - set(channels):
        raise ValueError("Bind only active speech channels")
    reserved = set(EXPRESSION_KEYS)
    for keys in actor.keys:
        reserved.update(keys[0].id_data.get("filmkit_expression_controls", {}).keys())
    mapping = {key: aliases.get(key, key) for key in channels}
    if any(
        not isinstance(name, str)
        or not name.strip()
        or name.strip() != name
        or name in SPEECH
        and name != channel
        or name in reserved
        or name.startswith(("blink_", "look_"))
        for channel, name in mapping.items()
    ) or len(set(mapping.values())) != len(mapping):
        raise ValueError("Bind distinct speech controls separate from eyes and acting")
    for keys in actor.keys:
        if keys[0].name in mapping.values():
            raise ValueError("A speech channel cannot use the reference shape")
    return mapping


def bake(scene, track, actors, *, names=None):
    """Map articulation, including requested contacts, across skin, tongue and teeth."""
    if set(actors) != set(track["speakers"]) or len({actor.root for actor in actors.values()}) != len(actors):
        raise ValueError("Match one independent actor to each speaking role")
    if scene.render.fps != track["fps"] or scene.render.fps_base != 1:
        raise ValueError("Match scene and edit fps before baking speech")
    if "filmkit_speech" in scene:
        raise ValueError("Bake in a fresh shot to preserve existing speech")
    if names is not None and (not isinstance(names, dict) or names.keys() - actors.keys()):
        raise ValueError("Bind only speaking actors")
    bindings = {}
    occupied = set()
    for role, actor in actors.items():
        channels = controls(track, role)
        mapping = speech_mapping(actor, channels, (names or {}).get(role, {}))
        selected = _bindings(actor, mapping)
        if "mouth" not in selected:
            raise ValueError(f"No jaw shape key on {role}")
        if missing := (set(channels) & CONTACTS.keys()) - selected.keys():
            raise ValueError(f"Missing contact corrections on {role}: {sorted(missing)}")
        bound = {key.id_data for keys in selected.values() for key in keys}
        if bound & occupied:
            raise ValueError("Speakers cannot share shape key data")
        occupied.update(bound)
        bindings[role] = (channels, selected)
    for role, (channels, selected) in bindings.items():
        for frame, values in poses(track, role):
            for channel, amount in zip(channels, values, strict=True):
                for key in selected.get(channel, ()):
                    key.value = amount
                    key.keyframe_insert("value", frame=frame)
    scene["filmkit_speech"] = digest(track)
    return {role: sorted(set(channels) - keys.keys()) for role, (channels, keys) in bindings.items()}


def _jaw_samples(actor, track, role, steps, names):
    channels = controls(track, role)
    if not steps:
        for frame, values in poses(track, role):
            yield frame, dict(zip(channels, values, strict=True))
        return

    from bpy import context

    scene = context.scene
    if (
        scene.get("filmkit_speech") != digest(track)
        or scene.render.fps != track["fps"]
        or scene.render.fps_base != 1
    ):
        raise ValueError("Bake the matching speech track before sampling subframes")
    mapping = speech_mapping(actor, channels, names)
    resolved = {}
    for channel, name in mapping.items():
        key = next((block[name] for block in actor.keys if name in block), None)
        if key is None or key.mute:
            raise ValueError(f"Missing baked channel for jaw motion: {name}")
        resolved[channel] = key
    for frame in range(track["first"], track["stop"]):
        for step in (0, *steps) if frame + 1 < track["stop"] else (0,):
            scene.frame_set(frame, subframe=step)
            yield frame + step, {channel: key.value for channel, key in resolved.items()}


def mandible(actor, track, role, *, bone, axis, angle, substeps=1, names=None):
    """Rotate a dedicated jaw bone in its rest-local axes. The artist supplies the response in radians."""
    from math import isfinite, pi

    from mathutils import Quaternion, Vector

    joint = actor.root.pose.bones.get(bone)
    if (
        joint is None
        or joint.constraints
        or any(joint.lock_rotation)
        or joint.lock_rotation_w
        or not joint.matrix_basis.is_identity
        or animated(
            actor.root,
            {
                joint.path_from_id(p)
                for p in ("rotation_quaternion", "rotation_euler", "rotation_axis_angle", "location", "scale")
            },
        )
    ):
        raise ValueError("Use an unanimated, unconstrained jaw bone at rest")
    if len(axis) != 3 or not all(isfinite(x) for x in axis) or not callable(angle):
        raise ValueError("Supply a local hinge axis and a calibrated function of the speech controls")
    direction = Vector(axis)
    if not isfinite(direction.length) or direction.length < 1e-6:
        raise ValueError("Use a nonzero hinge axis")
    direction.normalize()
    from bpy import context

    steps = intervals(substeps)
    scene = context.scene
    previous = scene.frame_current, scene.frame_subframe
    keys = []
    try:
        for frame, weights in _jaw_samples(actor, track, role, steps, names):
            radians = angle(weights)
            if type(radians) not in (int, float) or not -pi < radians < pi:
                raise ValueError(f"Bad jaw angle on frame {frame}")
            keys.append((frame, Quaternion(direction, radians)))
    finally:
        if steps:
            scene.frame_set(previous[0], subframe=previous[1])
    joint.rotation_mode = "QUATERNION"
    for frame, rotation in keys:
        joint.rotation_quaternion = rotation
        joint.keyframe_insert("rotation_quaternion", frame=frame, group=bone)
