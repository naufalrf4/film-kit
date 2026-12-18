"""Bake contact-aligned SFX suggestions from a checked walk into a new cue fragment."""

import argparse
import json
import math
import re
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def step_cues(scene, report, shot, fps, sources, prefix, gain_db):
    if report["issues"]:
        raise ValueError("Correct the walk before exporting its Foley")
    if not re.fullmatch("[a-z][a-z0-9]*(-[a-z0-9]+)*", prefix) or not -100 <= gain_db <= 24:
        raise ValueError("Expected a cue prefix in kebab-case and valid gain")
    if not sources or min(length for _, length in sources) < 8:
        raise ValueError("Supply at least one source with a short fade tail")
    cues = []
    before = scene.frame_current, scene.frame_subframe
    try:
        for index, hit in enumerate(report["landings"]):
            frame = hit["frame"]
            if not shot["in"] <= frame < shot["out"]:
                continue
            scene.frame_set(frame)
            camera = scene.camera
            if not camera or camera.data.type not in {"PERSP", "ORTHO"}:
                raise ValueError("Set a perspective or orthographic camera")
            point = world_to_camera_view(scene, camera, Vector(hit["position"]))
            if point.z <= camera.data.clip_start or not math.isfinite(point.x):
                raise ValueError("Set off-camera Foley manually for sources behind the lens")
            pan = round(max(-0.7, min(0.7, (point.x - 0.5) * 1.4)), 3)
            file, ms = sources[index % len(sources)]
            # Subtract at most a millisecond so independent sample rounding cannot cross the cut.
            length = min(ms, ((shot["out"] - frame) * 1000 - 1) // fps)
            if length < 3:
                raise ValueError("Review an impact too close to the end of the shot")
            cues.append(
                dict(
                    id=f"{prefix}-{hit['foot']}-{frame}",
                    bus="sfx",
                    file=file,
                    shot=shot["id"],
                    frame=frame - shot["in"],
                    length_ms=length,
                    fade_in_ms=1,
                    fade_out_ms=min(36, length // 2),
                    gain_db=gain_db,
                    pan=pan,
                )
            )
    finally:
        scene.frame_set(before[0], subframe=before[1])
    return cues


def main():
    sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parents[3])]
    from filmkit.plan import read
    from filmkit.timeline import step_ms

    from modules.blender.characters.human import audit_walk

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cut")
    cli.add_argument("actor")
    cli.add_argument("shot")
    cli.add_argument("output", type=Path)
    cli.add_argument("samples", nargs="+", type=Path)
    cli.add_argument("--prefix", default="step")
    cli.add_argument("--gain-db", type=float, default=-9)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    spec = read(Path.cwd(), args.cut)
    scene = bpy.context.scene
    actor = scene.objects.get(args.actor)
    shot = next((s for s in spec["shots"] if s["id"] == args.shot), None)
    if not shot or actor is None or "filmkit_walk" not in actor:
        raise ValueError("Expected an existing shot and a baked walk")
    config = json.loads(actor["filmkit_walk"])
    if config["fps"] != spec["fps"]:
        raise ValueError("Walk and edit frame rates differ")
    scene.render.resolution_x, scene.render.resolution_y = spec["width"], spec["height"]
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    samples = [(str(path), step_ms(path)) for path in args.samples]
    report = audit_walk(actor)
    cues = step_cues(scene, report, shot, spec["fps"], samples, args.prefix, args.gain_db)
    with args.output.open("x") as out:
        json.dump({"cues": cues}, out, indent=2)
        out.write("\n")
    print("Footsteps", len(cues), args.output)


if __name__ == "__main__":
    main()
