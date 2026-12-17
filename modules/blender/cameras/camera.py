import bpy
from mathutils import Vector


def dolly(start, end, target, first, stop, *, lens=35):
    """Straight eased travel with a fixed aim. Frame stop is exclusive."""
    if stop - first < 2 or lens < 1:
        raise ValueError("Invalid dolly interval or lens")
    a, b, aim = map(Vector, (start, end, target))
    travel = b.xy - a.xy
    t = (aim.xy - a.xy).dot(travel) / travel.length_squared if travel.length_squared else 0
    if (a.xy + travel * max(0, min(t, 1)) - aim.xy).length < 0.001:
        raise ValueError("Camera would cross target axis")
    scene = bpy.context.scene

    def add(name, data, location):
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        return obj

    focus = add("Aim", None, aim)
    cam = add("Dolly", bpy.data.cameras.new("Lens"), a)
    cam.data.lens = lens
    cam.data.dof.focus_object = focus
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = focus, "TRACK_NEGATIVE_Z", "UP_Y"
    cam.keyframe_insert("location", frame=first)
    cam.location = b
    cam.keyframe_insert("location", frame=stop - 1)
    scene.camera = cam
    return cam


def rail(
    start,
    control,
    end,
    aim,
    first,
    stop,
    *,
    lens=50,
    focus=None,
    f_stop=None,
    aim_end=None,
    lens_end=None,
    ease=1.0,
):
    """Quadratic camera rail, separately animatable aim, optical focus and focal length."""
    import math

    if stop - first < 2 or not 0 <= ease <= 1:
        raise ValueError("Need two frames and an ease fraction in [0,1]")
    lens_end = lens if lens_end is None else lens_end
    if not 1 <= min(lens, lens_end) <= max(lens, lens_end) <= 5000:
        raise ValueError("Invalid focal length")
    if f_stop is not None and not 0.1 <= f_stop <= 128:
        raise ValueError("Invalid f-stop")
    a, b, c, p, q = map(Vector, (start, control, end, aim, aim_end if aim_end is not None else aim))
    if not all(len(v) == 3 and all(math.isfinite(x) for x in v) for v in (a, b, c, p, q)):
        raise ValueError("Expected finite XYZ points")
    poses = []
    for frame in range(first, stop):
        t = (frame - first) / (stop - first - 1)
        u = t + ease * (t * t * (3 - 2 * t) - t)
        location = a.lerp(b, u).lerp(b.lerp(c, u), u)
        target = p.lerp(q, u)
        if (location.xy - target.xy).length < 0.0001:
            raise ValueError(f"Ambiguous camera up axis at frame {frame}")
        poses.append((frame, location, target, lens + (lens_end - lens) * u))
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Rail", bpy.data.cameras.new("Rail lens"))
    aim_obj = bpy.data.objects.new("Optical axis", None)
    for obj in (camera, aim_obj):
        scene.collection.objects.link(obj)
    camera.data.clip_start = 0.005
    camera.data.dof.focus_object = focus if focus is not None else aim_obj
    if f_stop is not None:
        camera.data.dof.use_dof = True
        camera.data.dof.aperture_fstop = f_stop
        camera.data.dof.aperture_blades = 9
    track = camera.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = aim_obj, "TRACK_NEGATIVE_Z", "UP_Y"
    for frame, xyz, target, focal in poses:
        camera.location = xyz
        camera.keyframe_insert("location", frame=frame)
        aim_obj.location = target
        if p != q:
            aim_obj.keyframe_insert("location", frame=frame)
        camera.data.lens = focal
        if lens != lens_end:
            camera.data.keyframe_insert("lens", frame=frame)
    scene.camera = camera
    return camera


def _seal_track(scene, shot, camera, config):
    from filmkit.plan import digest

    from modules.blender.rendering.quality import camera_track_hash

    if camera != scene.camera:
        raise ValueError("Keep the authored camera active throughout the shot")
    render = scene.render
    scope = [shot["id"], shot["in"], shot["out"], render.fps, render.resolution_x, render.resolution_y]
    parameters = digest(config)
    track = camera_track_hash(scene, scope, parameters)
    camera["filmkit_camera"] = parameters
    camera["filmkit_camera_track"] = track
    return camera


def seal_camera(shot, camera, *, aim=None):
    """Seal a finished custom camera once. An explicit span needs the opening world-space aim."""
    from math import atan2, degrees, hypot, isclose, isfinite

    from bpy_extras.object_utils import world_to_camera_view
    from filmkit.direction import camera_parameters

    scene = bpy.context.scene
    config = camera_parameters(shot["camera"])
    if (
        config["move"] != "custom"
        or camera is None
        or camera != scene.camera
        or "filmkit_camera" in camera
        or "filmkit_camera_track" in camera
    ):
        raise ValueError("Use a fresh active camera for a custom move")
    saved = scene.frame_current, scene.frame_subframe
    try:
        scene.frame_set(shot["in"])
        if camera != scene.camera:
            raise ValueError("Custom camera is inactive at the start of the shot")
        evaluated = camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data = evaluated.data
        if not isclose(data.lens, config["lens_mm"], rel_tol=1e-6):
            raise ValueError("Custom camera opening lens differs from lens_mm")
        if "span_m" in shot["camera"]:
            if aim is None or len(aim) != 3 or not all(map(isfinite, aim)):
                raise ValueError("Provide the opening XYZ aim for an explicit span_m")
            depth = world_to_camera_view(scene, evaluated, Vector(aim)).z
            gate = data.view_frame(scene=scene)
            height = max(p.y for p in gate) - min(p.y for p in gate)
            if data.type == "PERSP":
                height *= depth / abs(gate[0].z)
            if not data.clip_start <= depth <= data.clip_end or not isclose(
                height, config["span_m"], rel_tol=1e-5
            ):
                raise ValueError("Custom camera opening span or aim depth differs from the shot")
        # Blender looks down local -Z. At the pole only the combined yaw and roll are measurable.
        axes = evaluated.matrix_world.to_quaternion().to_matrix()
        x, y, z = axes.col[2]
        if config["angle"] == "overhead" and not isclose(z, 1, abs_tol=1e-6):
            raise ValueError("Expected a downward overhead camera")
        if hypot(x, y) < 1e-5:
            if "azimuth" in config or "roll" in config:
                angle = degrees(atan2(axes[1][0], axes[0][0]))
                target = config.get("azimuth", 0) + config.get("roll", 0)
                if abs((angle - target + 180) % 360 - 180) > 1e-3:
                    raise ValueError("Custom camera opening orientation differs from the shot")
        else:
            for key, angle in (("azimuth", atan2(x, -y)), ("roll", atan2(axes[2][0], axes[2][1]))):
                if key in config and abs((degrees(angle) - config[key] + 180) % 360 - 180) > 1e-3:
                    raise ValueError(f"Custom camera opening {key} differs from the shot")
    finally:
        scene.frame_set(saved[0], subframe=saved[1])
    return _seal_track(scene, shot, camera, config)


def coverage(shot, aim, *, focus=None, f_stop=None):
    """Frame a world point at a measured vertical span. A follow shot samples aim(frame)."""
    from math import isfinite, pi, radians

    from filmkit.direction import camera_parameters
    from mathutils import Quaternion

    config = camera_parameters(shot["camera"])
    first, stop = shot["in"], shot["out"]
    move = config["move"]
    if move == "custom":
        raise ValueError("Build custom camera motion with rail or an authored camera")
    if (move == "follow") != callable(aim):
        raise ValueError("Provide aim(frame) for follow and one XYZ point for other shots")
    if type(first) is not int or type(stop) is not int or stop - first < (1 if move == "static" else 2):
        raise ValueError("Invalid frame interval for camera move")
    if f_stop is not None and not 0.1 <= f_stop <= 128:
        raise ValueError("Invalid f-stop")
    frames = range(first, stop if move != "static" else first + 1)
    targets = [Vector(aim(frame) if callable(aim) else aim) for frame in frames]
    if not all(len(p) == 3 and all(isfinite(x) for x in p) for p in targets):
        raise ValueError("Expected finite XYZ camera targets")

    scene = bpy.context.scene
    data = bpy.data.cameras.new(shot["id"])
    data.lens = config["lens_mm"]
    # Blender's sensor fit changes which gate controls field of view in portrait.
    corner = data.view_frame(scene=scene)[0]
    span = config["span_m"]
    distance = span * abs(corner.z / (2 * corner.y))
    data.clip_start = min(0.005, distance * 0.1)
    data.clip_end = max(1000, distance * 4)
    if f_stop is not None:
        data.dof.use_dof = True
        data.dof.aperture_fstop = f_stop
        data.dof.aperture_blades = 9
    data.dof.focus_object = focus
    cam = bpy.data.objects.new(shot["id"], data)
    cam.rotation_mode = "QUATERNION"
    scene.collection.objects.link(cam)
    azimuth = radians(config.get("azimuth", 0))
    pitch = pi / 2 - radians(config["elevation"])
    tilt = Quaternion((1, 0, 0), pitch) @ Quaternion((0, 0, 1), radians(config.get("roll", 0)))
    arc = radians({"arc-left": -24, "arc-right": 24}.get(move, 0))
    travel = {"push": -0.18, "pull": 0.22}.get(move, 0)
    prior = None
    for frame, target in zip(frames, targets):
        t = (frame - first) / max(1, stop - first - 1)
        u = t * t * (3 - 2 * t)
        orient = Quaternion((0, 0, 1), azimuth + arc * u) @ tilt
        if prior is not None and prior.dot(orient) < 0:
            orient.negate()
        prior = orient
        radius = distance * (1 + travel * u)
        cam.location = target + orient @ Vector((0, 0, radius))
        cam.rotation_quaternion = orient
        if focus is None:
            data.dof.focus_distance = radius
        if move != "static":
            cam.keyframe_insert("location", frame=frame)
            if arc:
                cam.keyframe_insert("rotation_quaternion", frame=frame)
            if travel and focus is None and data.dof.use_dof:
                data.dof.keyframe_insert("focus_distance", frame=frame)
    scene.camera = cam
    return _seal_track(scene, shot, cam, config)
