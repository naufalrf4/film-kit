"""Bind a prepared metred biped or play a compatible, already-retargeted Blender action."""

from math import cos, isfinite, sin, sqrt

from mathutils import Euler, Matrix, Quaternion, Vector

from .channels import animated

EYE_KEYS = ("blink_left", "blink_right", "look_left", "look_right", "look_up", "look_down")


def _rotation(segment, normal):
    y = segment.normalized()
    z = normal.normalized()
    if not z.length_squared:
        z = y.orthogonal().normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_quaternion()


def _limb(first, last, goal, pole):
    """Solve two bones in armature space. Preserve lengths and their flexion plane."""
    forward = goal.normalized()
    if not forward.length_squared:
        raise ValueError("IK target must differ from its joint")
    length = min(first.length + last.length - 1e-5, max(abs(first.length - last.length) + 1e-5, goal.length))
    across = pole - forward * forward.dot(pole)
    if not across.length_squared:
        across = forward.orthogonal()
    along = (length**2 + first.length_squared - last.length_squared) / (2 * length)
    upper = along * forward + sqrt(max(0.0, first.length_squared - along**2)) * across.normalized()
    lower = length * forward - upper
    before, after = first.cross(last), upper.cross(lower)
    return (
        _rotation(upper, after) @ _rotation(first, before).inverted(),
        _rotation(lower, after) @ _rotation(last, before).inverted(),
    )


def _empty_animation(root):
    if root.type != "ARMATURE" or root.parent is not None:
        raise ValueError("Expected a standalone armature")
    if root.animation_data and (root.animation_data.action or root.animation_data.nla_tracks):
        raise ValueError("Use a fresh actor copy to preserve existing motion")


class Biped:
    """A skinned, clothed MakeHuman-style rig. Both shoes share one deforming mesh."""

    def __init__(self, root, shoes):
        _empty_animation(root)
        names = {"spine_01", "spine_02", "spine_03", "neck_01", "head"}
        names.update(
            part + "_" + side
            for part in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot")
            for side in ("l", "r")
        )
        missing = names - set(root.pose.bones.keys())
        if missing:
            raise ValueError(f"Missing bones: {sorted(missing)}")
        if any(root.pose.bones[name].constraints for name in names):
            raise ValueError("Bake on a deform rig without competing bone constraints")
        if (
            shoes.type != "MESH"
            or shoes.data.users != 1
            or not all(k in shoes.vertex_groups for k in ("foot_l", "foot_r"))
            or not any(m.type == "ARMATURE" and m.object == root for m in shoes.modifiers)
        ):
            raise ValueError("Use a unique, skinned left/right shoe mesh bound to this rig")
        if any(abs(v - 1.0) > 1e-4 for v in root.scale) or any(abs(v) > 1e-4 for v in root.rotation_euler):
            raise ValueError("Apply scale and rotation to the rig before binding")
        self.raised = set()
        self.root = root
        self.meshes = {"Cloth_shoes": shoes}
        self.keys = [
            o.data.shape_keys.key_blocks for o in root.children if o.type == "MESH" and o.data.shape_keys
        ]
        self.heads = {b.name: b.head_local.copy() for b in root.data.bones}
        self.axes = {b.name: b.matrix_local.to_quaternion() for b in root.data.bones}
        # Key the limbs from the first frame, even when a gesture starts later.
        names.update(
            f"{digit}_0{i}_{side}"
            for digit in ("thumb", "index", "middle", "ring", "pinky")
            for side in ("l", "r")
            for i in range(1, 4)
        )
        names.update(("clavicle_l", "clavicle_r"))
        self.motion_bones = [b for b in root.pose.bones if b.name in names]
        self.eye_keys = [keys[k] for keys in self.keys for k in EYE_KEYS if k in keys]
        self.check_motion()
        root.rotation_mode = "XYZ"
        for bone in self.motion_bones:
            bone.rotation_mode = "QUATERNION"

    def check_motion(self):
        _empty_animation(self.root)
        paths = {"location", "rotation_euler", "rotation_axis_angle", "rotation_quaternion", "scale"}
        if self.root.animation_data:
            targets = paths | {bone.path_from_id(key) for bone in self.motion_bones for key in paths}
            if animated(self.root, targets):
                raise ValueError("A body channel is already driven")
        for key in self.eye_keys:
            if (
                key == key.id_data.reference_key
                or not key.id_data.use_relative
                or key.mute
                or animated(key.id_data, {key.path_from_id("value")})
            ):
                raise ValueError(f"Use a fresh, active relative eye control: {key.name}")

    def _turn(self, name, orient, parent):
        basis = self.axes[name]
        pose = self.root.pose.bones[name]
        pose.rotation_quaternion = basis.inverted() @ parent.inverted() @ orient @ basis

    def _fingers(self, side, axis, curl, relax):
        neutral = Quaternion()
        digits = ("index", "middle", "ring", "pinky")
        if relax and all(f"{d}_01_{side}" in self.heads for d in digits):
            forward = (self.heads[f"middle_01_{side}"] - self.heads[f"hand_{side}"]).normalized()
            across = self.heads[f"pinky_01_{side}"] - self.heads[f"index_01_{side}"]
            across = (across - forward * across.dot(forward)).normalized()
            normal = forward.cross(across)
            if normal.length_squared > 0.99:
                if axis.cross(forward).dot(normal) < 0:
                    normal.negate()
                self._relaxed(side, forward, across, normal, curl)
                return
        for digit in digits:
            for i, amount in enumerate((0.9, 1.1, 0.65), 1):
                key = f"{digit}_0{i}_{side}"
                if key in self.axes:
                    self._turn(key, Quaternion(axis, amount * curl), neutral)

    def _relaxed(self, side, forward, across, normal, curl):
        # Align the segments in the palm plane. A partially curled rest pose must
        # not double the flexion, and the thumb opposes the fingers independently.
        for digit, weight, splay in (
            ("index", 0.69, 0.138),
            ("middle", 0.87, 0.021),
            ("ring", 1, -0.04),
            ("pinky", 1.19, -0.088),
            ("thumb", 1, 0),
        ):
            parent = Quaternion()
            for joint, amount in enumerate((0.34, 0.82, 1), 1):
                key = f"{digit}_0{joint}_{side}"
                if key not in self.axes:
                    break
                b = self.root.data.bones[key]
                if digit == "thumb":
                    bend = (0.79, 0.47, 0.21)[joint - 1] + 0.3 * curl
                    spread = (-0.86, -0.61, -0.25)[joint - 1] + 0.22 * curl
                else:
                    bend = amount * (0.19 + 1.94 * curl) * weight
                    spread = splay
                aim = forward * cos(bend) + normal * sin(bend) + across * spread
                rest = parent @ (b.tail_local - b.head_local)
                orient = rest.rotation_difference(aim) @ parent
                self._turn(key, orient, parent)
                parent = orient

    def pose(
        self,
        *,
        left,
        right,
        left_dir,
        right_dir,
        left_foot,
        right_foot,
        torso,
        head,
        grip,
        left_shoe=(0, 0, 0),
        right_shoe=(0, 0, 0),
        left_twist=0.0,
        right_twist=0.0,
        blink=0.0,
        look=(0.0, 0.0),
        hair_swing=0.0,
        shoulders=(0, 0),
        relax=(False, False),
    ):
        neutral = Quaternion()
        chest = Euler(torso).to_quaternion()
        past = neutral
        base = self.heads["spine_01"]
        for i, name in enumerate(("spine_01", "spine_02", "spine_03"), 1):
            angle = neutral.slerp(chest, i / 3)
            self._turn(name, angle, past)
            if i < 3:
                base = base + angle @ (self.heads[f"spine_0{i + 1}"] - self.heads[name])
            past = angle
        gaze = Euler(head).to_quaternion()
        neck = chest @ neutral.slerp(gaze, 0.4)
        self._turn("neck_01", neck, chest)
        self._turn("head", chest @ gaze, neck)
        for side, sign, hand, aim, twist, foot, shoe in (
            ("l", 1, left, left_dir, left_twist, left_foot, left_shoe),
            ("r", -1, right, right_dir, right_twist, right_foot, right_shoe),
        ):
            which = 0 if sign == 1 else 1
            curl = grip[which] if isinstance(grip, (list, tuple)) else grip
            shoulder = chest
            pivot_name = "clavicle_" + side
            if shoulders[which]:
                if (
                    pivot_name not in self.heads
                    or self.root.pose.bones["upperarm_" + side].parent != self.root.pose.bones[pivot_name]
                    or self.root.pose.bones[pivot_name].constraints
                ):
                    raise ValueError("Shoulder lift needs an unconstrained clavicle parent")
                shoulder = chest @ Quaternion((0, 1, 0), -sign * shoulders[which])
            if side in self.raised or shoulders[which]:
                self._turn(pivot_name, shoulder, chest)
                self.raised.add(side)
            for leg in (True, False):
                chain = ("thigh", "calf", "foot") if leg else ("upperarm", "lowerarm", "hand")
                a, b, c = [part + "_" + side for part in chain]
                start, mid, end = (self.heads[k] for k in (a, b, c))
                joint = start if leg else base + chest @ (start - self.heads["spine_03"])
                if not leg and shoulders[which]:
                    pivot = self.heads[pivot_name]
                    joint = base + chest @ (pivot - self.heads["spine_03"]) + shoulder @ (start - pivot)
                pole = (0.03 * sign, -1, 0) if leg else (0.54 * sign, 0.67, -0.86)
                target = Vector(foot if leg else hand) - joint
                upper, lower = _limb(mid - start, end - mid, target, Vector(pole))
                self._turn(a, upper, neutral if leg else shoulder)
                self._turn(b, lower, upper)
                if leg:
                    self._turn(c, Euler(shoe).to_quaternion(), lower)
                    continue
                finger = self.heads.get("middle_01_" + side, self.root.data.bones[c].tail_local)
                forward = (finger - end).normalized()
                direction = Vector(aim).normalized()
                palm = (lower @ forward).rotation_difference(direction) @ lower
                self._turn(c, Quaternion(direction, twist) @ palm, lower)
                axis = forward.cross(Vector((-sign, 0, 0))).normalized()
                if axis.length_squared:
                    self._fingers(side, axis, curl, relax[which])
        # Lower lids with a downward gaze, keeping a full closure on both sides.
        lid = blink + (1 - blink) * 0.32 * max(0.0, -look[1])
        values = dict(
            zip(
                EYE_KEYS,
                (lid, lid * (1 - 0.06 * (1 - lid)), look[0], -look[0], look[1], -look[1]),
                strict=True,
            )
        )
        for key in self.eye_keys:
            key.value = max(0.0, min(1.0, values[key.name]))


def play_action(root, action, first, *, source_fps, fps, repeat=1):
    """Use an existing single-slot skeletal action with its original timing in a new NLA track."""
    _empty_animation(root)
    if (
        type(first) is not int
        or type(repeat) is not int
        or repeat < 1
        or not all(isfinite(v) and v > 0 for v in (source_fps, fps))
        or len(action.slots) != 1
        or action.slots[0].target_id_type != "OBJECT"
    ):
        raise ValueError("Expected a single object action, positive rate and integer repeat")
    curves = [
        curve
        for layer in action.layers
        for strip in layer.strips
        for bag in strip.channelbags
        for curve in bag.fcurves
    ]
    if not curves or action.frame_range[1] <= action.frame_range[0]:
        raise ValueError("Action has no motion interval")
    for curve in curves:
        if not curve.data_path.startswith("pose.bones["):
            raise ValueError("Expected a retargeted pose-only action")
        root.path_resolve(curve.data_path)
    nla = root.animation_data_create().nla_tracks
    track = nla.new()
    try:
        clip = track.strips.new(action.name, first, action)
        clip.scale = fps / source_fps
        clip.repeat = repeat
        clip.extrapolation = "NOTHING"
        return clip
    except Exception:
        nla.remove(track)
        raise
