"""Blender background review. See README for the command and limits."""

import argparse
import json
import sys
from pathlib import Path

import bpy

STAGES = ("clay", "wire", "material", "wear", "surfaces", "scatter", "sky", "lighting")


def focus_settings(dof, graph):
    if not dof.use_dof:
        return None
    if dof.focus_object is None:
        focus = round(dof.focus_distance, 6)
    else:
        target = dof.focus_object.evaluated_get(graph)
        matrix = target.matrix_world
        if dof.focus_subtarget:
            bone = target.pose.bones.get(dof.focus_subtarget) if target.pose else None
            if bone is None:
                raise ValueError(f"Missing focus bone: {dof.focus_subtarget}")
            matrix = matrix @ bone.matrix
        focus = [round(x, 6) for x in matrix.translation]
    return [
        focus,
        round(dof.aperture_fstop, 6),
        dof.aperture_blades,
        round(dof.aperture_rotation, 6),
        round(dof.aperture_ratio, 6),
    ]


def camera_track(scene, shot):
    track = []
    for frame in range(shot["in"], shot["out"]):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        camera = scene.camera.evaluated_get(graph)
        data = camera.data
        if data.type not in {"PERSP", "ORTHO"}:
            raise ValueError("Only perspective and orthographic cameras are supported")
        track.append(
            [
                frame,
                data.type,
                data.sensor_fit,
                *[round(x, 6) for row in camera.matrix_world for x in row],
                *[
                    round(x, 6)
                    for x in (
                        data.lens,
                        data.sensor_width,
                        data.sensor_height,
                        data.shift_x,
                        data.shift_y,
                        data.ortho_scale,
                        data.clip_start,
                        data.clip_end,
                    )
                ],
                focus_settings(data.dof, graph),
            ]
        )
    return track


def override(wire):
    material = bpy.data.materials.new("Review override")
    if material.node_tree is None:
        material.use_nodes = True
    tree = material.node_tree
    surface = tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (0.45, 0.45, 0.45, 1)
    surface.inputs["Roughness"].default_value = 0.8
    if wire:
        edges = tree.nodes.new("ShaderNodeWireframe")
        edges.use_pixel_size = True
        edges.inputs["Size"].default_value = 1.2
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (0.65, 0.65, 0.65, 1)
        mix.inputs[2].default_value = (0.008, 0.008, 0.008, 1)
        tree.links.new(edges.outputs[0], mix.inputs[0])
        tree.links.new(mix.outputs[0], surface.inputs["Base Color"])
    return material


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("shot")
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--match", type=Path)
    parser.add_argument("--save-copy", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    # A checkpoint also runs as a single-file utility on an inline legacy manifest.
    if (Path.cwd() / "filmkit").is_dir():
        sys.path.insert(0, str(Path.cwd()))
        from filmkit.plan import read

        spec = read(Path.cwd())
    else:
        spec = json.loads(Path("film.json").read_text(encoding="utf-8"))
    shot = next(s for s in spec["shots"] if s["id"] == args.shot)
    scene = bpy.context.scene
    if not bpy.app.background or not scene.camera or shot["in"] >= shot["out"]:
        raise ValueError("Use background mode with a camera and a nonempty shot")
    out = args.folder.resolve()
    if out.exists():
        raise FileExistsError(out)
    if not args.match and args.stage != "clay":
        parser.error("Provide --match with the clay review folder")
    render = scene.render
    old_fps = render.fps, render.fps_base
    old_frame = scene.frame_current, scene.frame_subframe
    render.fps, render.fps_base = spec["fps"], 1
    lock = dict(
        shot=args.shot, fps=spec["fps"], size=[spec["width"], spec["height"]], track=camera_track(scene, shot)
    )
    if args.match:
        previous = json.loads((args.match / "review.json").read_text())
        if previous["stage"] != "clay" or lock != previous["lock"]:
            raise ValueError("Camera or timeline differs from clay baseline")
    render.fps, render.fps_base = old_fps
    scene.frame_set(old_frame[0], subframe=old_frame[1])
    if args.save_copy:
        if not bpy.data.filepath:
            raise ValueError("Save the input .blend first")
        out.mkdir(parents=True, exist_ok=False)
        if "FINISHED" not in bpy.ops.wm.save_as_mainfile(
            filepath=str(out / "source.blend"), copy=True, relative_remap=True
        ):
            raise RuntimeError("Could not save source copy")
    if not args.save_copy:
        out.mkdir(parents=True, exist_ok=False)
    render.fps, render.fps_base = spec["fps"], 1
    render.resolution_x, render.resolution_y = spec["width"], spec["height"]
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.resolution_percentage = 25
    render.use_border = render.use_compositing = render.use_sequencer = False
    render.use_multiview = False
    render.engine = "CYCLES"
    scene.cycles.samples = min(8, spec["render"]["samples"])
    scene.cycles.seed = spec["render"]["seed"]
    render.image_settings.file_format = "PNG"
    render.film_transparent = False
    layer = bpy.context.view_layer
    layer.material_override = override(args.stage == "wire") if args.stage in STAGES[:2] else None
    start, last = shot["in"], shot["out"] - 1
    frames = sorted({start, (start + last) // 2, last})
    for frame in frames:
        scene.frame_set(frame)
        render.filepath = str(out / f"{frame:06}.png")
        if "FINISHED" not in bpy.ops.render.render(write_still=True, layer=layer.name):
            raise RuntimeError(f"Failed frame {frame}")
    report = dict(
        stage=args.stage,
        source=bpy.data.filepath,
        lock=lock,
        frames=frames,
        samples=scene.cycles.samples,
        version=bpy.app.version_string,
    )
    (out / "review.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
