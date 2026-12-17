"""Check animated subject bounds against the camera and centred crops without rendering."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def gates(render, crops, margin):
    if render.use_border or not 0 <= margin < 0.5:
        raise ValueError("Use the full frame with a margin between 0 and 0.5")
    aspect = (render.resolution_x * render.pixel_aspect_x) / (render.resolution_y * render.pixel_aspect_y)
    spans = {"native": aspect}
    for key in crops:
        width, height = map(int, key.split(":"))
        if min(width, height) < 1:
            raise ValueError("Crops require positive W:H")
        spans[key] = width / height
    return {
        name: (min(1, ratio / aspect) * (0.5 - margin), min(1, aspect / ratio) * (0.5 - margin))
        for name, ratio in spans.items()
    }


def _bounds(objects, scene, cam, graph):
    coords = []
    for obj in objects:
        evaluated = obj.evaluated_get(graph)
        if evaluated.hide_render:
            continue
        corners = evaluated.bound_box
        if all(tuple(corner) == (-1, -1, -1) for corner in corners):
            continue
        coords.extend(world_to_camera_view(scene, cam, evaluated.matrix_world @ Vector(p)) for p in corners)
    if not coords:
        return "missing"
    if any(not math.isfinite(n) for p in coords for n in p):
        raise ValueError("Non-finite camera projection")
    if any(not cam.data.clip_start <= p.z <= cam.data.clip_end for p in coords):
        return "depth"
    xs, ys, _ = zip(*coords)
    return min(xs), 1 - max(ys), max(xs), 1 - min(ys)


def audit(scene, names, first, stop, crops=(), margin=0):
    if not names or first >= stop or not scene.camera or len(set(names)) != len(names):
        raise ValueError("Select a camera, a nonempty frame range and distinct subject names")
    safe = gates(scene.render, crops, margin)
    groups = {}
    for name in names:
        root = scene.objects.get(name)
        if root is None:
            raise ValueError(f"Unknown subject {name}")
        groups[name] = [
            obj
            for obj in [root, *root.children_recursive]
            if obj.type in {"MESH", "FONT", "CURVE", "SURFACE", "META"}
        ]
        if not groups[name]:
            raise ValueError(f"No geometry on {name}")
    report = {name: dict(bounds=None, issues={}) for name in names}
    saved = scene.frame_current, scene.frame_subframe
    try:
        for frame in range(first, stop):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            cam = scene.camera.evaluated_get(graph)
            if cam.data.type not in {"PERSP", "ORTHO"}:
                raise ValueError("Use perspective or orthographic projection")
            for name, group in groups.items():
                record = report[name]
                box = _bounds(group, scene, cam, graph)
                if isinstance(box, str):
                    issues = [box]
                else:
                    x0, y0, x1, y1 = box
                    a, b, c, d = record["bounds"] or box
                    record["bounds"] = [min(x0, a), min(y0, b), max(x1, c), max(y1, d)]
                    issues = [
                        key
                        for key, (w, h) in safe.items()
                        if x0 < 0.5 - w or y0 < 0.5 - h or x1 > 0.5 + w or y1 > 0.5 + h
                    ]
                for key in issues:
                    item = record["issues"].setdefault(key, dict(count=0, first=frame))
                    item.update(count=item["count"] + 1, last=frame)
    finally:
        scene.frame_set(saved[0], subframe=saved[1])
    for item in report.values():
        if item["bounds"]:
            item["bounds"] = [round(n, 5) for n in item["bounds"]]
    return dict(first=first, stop=stop, margin=margin, gates=list(safe), subjects=report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--subject", action="append", required=True)
    cli.add_argument("--crop", action="append", default=[])
    cli.add_argument("--margin", type=float, default=0.03)
    cli.add_argument("--frames", type=int, nargs=2, metavar=("FIRST", "STOP"))
    cli.add_argument("--strict", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.output.exists() or args.output.suffix != ".json":
        cli.error("Choose an unused JSON output")
    scene = bpy.context.scene
    start, stop = args.frames or (scene.frame_start, scene.frame_end + 1)
    data = audit(scene, args.subject, start, stop, args.crop, args.margin)
    with args.output.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
    print("Framing", json.dumps(data))
    if args.strict and any(item["issues"] for item in data["subjects"].values()):
        raise ValueError("Review subject framing")
