import hashlib
import json
import zlib

import bpy


def appearance(scene):
    view = scene.view_settings
    return dict(
        display=scene.display_settings.display_device,
        view=view.view_transform,
        look=view.look,
        exposure=view.exposure,
        gamma=view.gamma,
    )


def verify_appearance(scene, profile):
    actual = appearance(scene)
    if any(actual[k] != v if isinstance(v, str) else abs(actual[k] - v) > 1e-5 for k, v in profile.items()):
        raise ValueError("Color management differs from the reviewed profile")
    if scene.view_settings.use_curve_mapping:
        raise ValueError("Bake or document custom curves outside the standard display profile")


def configure(spec):
    scene = bpy.context.scene
    device_type = spec["render"].get("device")
    if device_type not in (None, "CPU", "CUDA", "OPTIX"):
        raise ValueError("Unsupported device. Use OPTIX, CUDA, CPU or omit device.")
    if not scene.camera or spec["render"]["engine"] != "CYCLES":
        raise ValueError("Expected active camera and Cycles")
    scene.render.engine = "CYCLES"
    scene.render.use_sequencer = False
    if "persistent" in spec["render"]:
        if type(spec["render"]["persistent"]) is not bool:
            raise ValueError("render.persistent must be boolean")
        scene.render.use_persistent_data = spec["render"]["persistent"]
    scene.render.fps = spec["fps"]
    scene.render.fps_base = 1
    scene.render.resolution_x = spec["width"]
    scene.render.resolution_y = spec["height"]
    scene.render.resolution_percentage = 100
    scene.cycles.samples = spec["render"]["samples"]
    scene.cycles.seed = spec["render"]["seed"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "16"
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.use_border = False
    if device_type == "CPU":
        scene.cycles.device = "CPU"
    if device_type in ("CUDA", "OPTIX"):
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device_type
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == device_type and (device_type != "OPTIX" or "RTX" in device.name)
        active = [d.name for d in prefs.devices if d.use]
        if not active:
            raise RuntimeError(f"No matching {device_type} GPU. No CPU fallback.")
        print("Selected", device_type, active)
        scene.cycles.device = "GPU"
    if device_type or "threshold" in spec["render"]:
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = spec["render"].get("threshold", 0.01)
    if device_type or "denoise" in spec["render"]:
        scene.cycles.use_denoising = spec["render"].get("denoise", True)
        if scene.cycles.use_denoising:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if color := spec["render"].get("color"):
        scene.display_settings.display_device = color["display"]
        view = scene.view_settings
        view.view_transform = color["view"]
        view.look = color["look"]
        view.exposure = color["exposure"]
        view.gamma = color["gamma"]
        verify_appearance(scene, color)
    elif device_type:
        # Retain the look of older jobs only when they have no explicit profile.
        scene.view_settings.view_transform = "AgX"
    return scene


def _copy_png(source, target):
    """Preserve image and color chunks exactly, without machine-specific render statistics."""
    signature = source.read(8)
    if signature != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Expected a Blender PNG")
    target.write(signature)
    while True:
        header = source.read(8)
        size, kind = int.from_bytes(header[:4], "big"), header[4:]
        if len(header) != 8 or size >= 2**31:
            raise ValueError("Invalid PNG chunk header")
        data = source.read(size)
        crc = source.read(4)
        if (
            len(data) != size
            or len(crc) != 4
            or zlib.crc32(data, zlib.crc32(kind)) != int.from_bytes(crc, "big")
        ):
            raise ValueError("Corrupt PNG chunk")
        if kind == b"tIME":
            continue
        if kind in (b"tEXt", b"zTXt", b"iTXt"):
            key = data.partition(b"\0")[0]
            if key in (b"File", b"Date", b"RenderTime", b"Hostname", b"Memory") or (
                key.startswith(b"cycles.") and key.endswith(b"_time")
            ):
                continue
        target.writelines((header, data, crc))
        if kind == b"IEND":
            if size or source.read(1):
                raise ValueError("Invalid end of PNG")
            return


def render_png(scene, frame, path):
    """Write only inside a per-frame staging folder. The caller publishes verified files."""
    scene.frame_set(frame)
    if scene.render.use_stamp and (scene.render.use_stamp_filename or scene.render.use_stamp_hostname):
        raise ValueError("Remove file and host names from visible image stamps before rendering")
    raw = path.with_suffix(".render.png")
    scene.render.filepath = str(raw)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(f"Failed at {frame}")
    with raw.open("rb") as source, path.open("xb") as target:
        _copy_png(source, target)


def _focus_sample(dof, graph):
    if not dof.use_dof:
        return ()
    target = dof.focus_object
    if target is None:
        focus = (dof.focus_distance,)
    else:
        target = target.evaluated_get(graph)
        matrix = target.matrix_world
        if dof.focus_subtarget:
            bone = target.pose.bones.get(dof.focus_subtarget) if target.pose else None
            if bone is None:
                raise ValueError(f"Missing camera focus bone: {dof.focus_subtarget}")
            matrix = matrix @ bone.matrix
        focus = matrix.translation
    return (*focus, dof.aperture_fstop, dof.aperture_blades, dof.aperture_rotation, dof.aperture_ratio)


def camera_track_hash(scene, scope, parameters):
    """Hash evaluated optics and transforms in constant space. Also runs in the lean worker."""
    render = scene.render
    camera = scene.camera
    if (
        not camera
        or scene != bpy.context.scene
        or not isinstance(scope, list)
        or len(scope) != 6
        or not isinstance(scope[0], str)
        or not scope[0]
        or any(type(n) is not int for n in scope[1:])
        or not 0 <= scope[1] < scope[2]
        or scope[3:] != [render.fps, render.resolution_x, render.resolution_y]
        or render.fps_base != 1
        or render.pixel_aspect_x != 1
        or render.pixel_aspect_y != 1
    ):
        raise ValueError("Expected the camera shot ID, frame range, integer fps and square-pixel format")
    track = hashlib.sha256()
    track.update(json.dumps([scope, parameters, render.frame_map_old, render.frame_map_new]).encode())
    saved = scene.frame_current, scene.frame_subframe
    try:
        for frame in range(scope[1], scope[2]):
            scene.frame_set(frame)
            if scene.camera != camera:
                raise ValueError(f"Camera switch inside the shot at frame {frame}")
            graph = bpy.context.evaluated_depsgraph_get()
            evaluated = camera.evaluated_get(graph)
            data = evaluated.data
            if data.type not in {"PERSP", "ORTHO"}:
                raise ValueError("Expected a perspective or orthographic camera")
            values = (
                *(v for row in evaluated.matrix_world for v in row),
                data.lens,
                data.sensor_width,
                data.sensor_height,
                data.shift_x,
                data.shift_y,
                data.ortho_scale,
                data.clip_start,
                data.clip_end,
                *_focus_sample(data.dof, graph),
            )
            # Normalize signed zero and ignore numerical noise below the checkpoint precision.
            sample = [frame, data.type, data.sensor_fit, [round(v, 6) or 0 for v in values]]
            track.update(json.dumps(sample, allow_nan=False).encode())
    finally:
        scene.frame_set(saved[0], subframe=saved[1])
    return track.hexdigest()


def verify_bake(scene, expected):
    """Guard both local renders and the self-contained worker, without sending voice data."""
    if "color" in expected:
        verify_appearance(scene, expected["color"])
    if scene.get("filmkit_speech") != expected.get("speech"):
        raise ValueError("Visible VO or timing changed. Bake the mouth keys before rendering")
    if scene.get("filmkit_expressions") != expected.get("expressions"):
        raise ValueError("Directed expression curves changed. Bake the face again")
    if scene.get("filmkit_simulation") != expected.get("simulation"):
        raise ValueError("Simulation receipt changed. Bind the validated solution before packaging")
    camera = scene.camera
    strict = expected.get("strict")
    parameters = expected.get("camera")
    if (strict or (camera and "filmkit_camera" in camera)) and (
        not camera or camera.get("filmkit_camera") != parameters
    ):
        raise ValueError("Camera settings changed. Rebuild coverage before rendering")
    if strict and scene.render.use_stamp:
        raise ValueError("Use a separate overlay for burn-ins on production frames")
    if strict and parameters is not None:
        sealed = camera.get("filmkit_camera_track")
        if not sealed or sealed != camera_track_hash(scene, expected.get("camera_scope"), parameters):
            raise ValueError("Camera track changed. Rebuild and review the shot before rendering")
