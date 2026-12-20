"""Render the raw passes of one saved scene, in a disposable Blender process."""

import argparse
import json
import os
import sys
from pathlib import Path

import bpy

kit = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(kit.parent if kit.name == ".filmkit" else kit))
from filmkit.plan import fingerprint


def color_settings(scene):
    view = scene.view_settings
    config = os.environ.get("OCIO")
    if not config:
        config = bpy.utils.system_resource("DATAFILES", path="colormanagement/config.ocio")
    return dict(
        ocio_version=".".join(map(str, bpy.app.ocio.version)),
        config_sha256=fingerprint(Path(config)) if config and Path(config).is_file() else None,
        builtin_config=config if config and config.startswith("ocio://") else None,
        linear_space=scene.render.image_settings.linear_colorspace_settings.name,
        display=scene.display_settings.display_device,
        view=view.view_transform,
        look=view.look,
        exposure=view.exposure,
        gamma=view.gamma,
        use_curves=view.use_curve_mapping,
        white_balance=dict(temperature=view.white_balance_temperature, tint=view.white_balance_tint)
        if view.use_white_balance
        else None,
    )


def render(frame, output, require_vector):
    scene = bpy.context.scene
    if not bpy.app.background or not bpy.data.filepath or not scene.frame_start <= frame <= scene.frame_end:
        raise ValueError("Use a saved scene in background mode and a frame within its range")
    scene.frame_set(frame)
    settings = scene.render
    layers = [layer for layer in scene.view_layers if layer.use]
    if not scene.camera or len(layers) != 1 or settings.use_multiview or settings.use_border:
        raise ValueError("Use a camera, one enabled View Layer and a full, single-view frame")
    layer = layers[0]
    motion_blur = settings.use_motion_blur and layer.use_motion_blur
    if motion_blur and require_vector:
        raise ValueError("Vector conflicts with native motion blur. Prepare a separate scene for vectors.")
    if scene.cycles.use_denoising and scene.cycles.denoiser == "OPTIX":
        raise ValueError("This CPU-only probe needs a CPU-compatible denoiser")

    settings.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.denoising_use_gpu = False
    settings.threads_mode = "FIXED"
    settings.threads = 2
    settings.use_sequencer = settings.use_compositing = settings.use_render_cache = False
    settings.use_stamp = settings.use_stamp_filename = False
    settings.use_stamp_hostname = settings.use_stamp_note = False
    layer.use_pass_combined = layer.use_pass_z = layer.use_pass_normal = True
    layer.use_pass_cryptomatte_object = layer.use_pass_cryptomatte_material = True
    layer.use_pass_vector = not motion_blur

    image = settings.image_settings
    # Blender 5.x filters the available file formats by media type.
    image.media_type = "MULTI_LAYER_IMAGE"
    image.file_format = "OPEN_EXR_MULTILAYER"
    image.color_mode = "RGBA"
    image.color_depth = "32"
    image.exr_codec = "ZIP"
    image.use_exr_interleave = image.use_preview = False
    image.color_management = "FOLLOW_SCENE"
    settings.filepath = str(output / "frame.exr")
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError("Cycles did not finish the pass frame")
    return dict(
        blender=bpy.app.version_string,
        engine=settings.engine,
        device=scene.cycles.device,
        samples=scene.cycles.samples,
        frame=scene.frame_current,
        fps=settings.fps / settings.fps_base,
        resolution=[
            n * settings.resolution_percentage // 100 for n in (settings.resolution_x, settings.resolution_y)
        ],
        layer=layer.name,
        transparent=settings.film_transparent,
        motion_blur=motion_blur,
        vector=layer.use_pass_vector,
        vector_omitted="native_motion_blur" if motion_blur else None,
        cryptomatte_depth=layer.pass_cryptomatte_depth,
        format=image.file_format,
        bits=int(image.color_depth),
        compression=image.exr_codec,
        color=color_settings(scene),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frame", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--require-vector", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir()
    metadata = render(args.frame, args.output, args.require_vector)
    with (args.output / "settings.json").open("x", encoding="utf-8") as stream:
        json.dump(metadata, stream, allow_nan=False)
