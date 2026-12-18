"""Reopen one portable shot and audit one calibrated speaking face without saving the scene."""

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy

root = Path.cwd()
sys.path[:0] = [str(Path(__file__).resolve().parents[3]), str(root)]
from filmkit.acting import expression_tracks
from filmkit.lips import tracks
from filmkit.plan import digest, fingerprint, read
from filmkit.records import put

from modules.blender.characters.face_check import audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot")
    parser.add_argument("role")
    parser.add_argument("mesh", help="Name of the skinned face mesh")
    parser.add_argument("output", help="Unused project-relative .face.json file")
    parser.add_argument(
        "--pair", nargs=2, action="append", required=True, type=int, metavar=("UPPER", "LOWER")
    )
    parser.add_argument(
        "--rigid-span",
        nargs=3,
        action="append",
        default=[],
        metavar=("MESH", "A", "B"),
        help="Two vertex indices on one rigid part, e.g. a single tooth",
    )
    parser.add_argument(
        "--contact",
        nargs=6,
        action="append",
        default=[],
        metavar=("CHANNEL", "MESH_A", "GROUP_A", "MESH_B", "GROUP_B", "MAX_MM"),
        help="Two disjoint surface patches. Check overlap on all frames and maximum gap at contact",
    )
    parser.add_argument(
        "--separate",
        nargs=4,
        action="append",
        default=[],
        metavar=("MESH_A", "GROUP_A", "MESH_B", "GROUP_B"),
        help="Two surface patches that must not intersect, e.g. lower incisors and tongue",
    )
    parser.add_argument(
        "--substeps",
        type=int,
        default=1,
        help="Geometry samples per frame interval, 1–16 including the first instant",
    )
    parser.add_argument("--names", type=Path, help="JSON speech channel to shape key aliases on this rig")
    parser.add_argument("--cut")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    scene = bpy.context.scene
    if not bpy.app.background or not bpy.data.filepath or not args.output.endswith(".face.json"):
        parser.error("Use a saved Blender scene in background mode and a .face.json report")
    spec = read(root, args.cut)
    shot = next(s for s in spec["shots"] if s["id"] == args.shot)
    track = tracks(root, spec, shot)
    expressions = expression_tracks(shot) if "expressions" in shot else None
    expression_id = digest(expressions) if expressions else None
    if scene.get("filmkit_speech") != digest(track) or scene.get("filmkit_expressions") != expression_id:
        raise ValueError("Saved scene does not match the current speech and acting direction")
    mesh = scene.objects[args.mesh]
    rig = mesh.find_armature()
    if rig is None or mesh.parent != rig or args.role not in track["speakers"]:
        parser.error("Select a speaking role and the face mesh parented to its armature")
    actor = SimpleNamespace(
        root=rig,
        keys=[
            child.data.shape_keys.key_blocks
            for child in rig.children
            if child.type == "MESH" and child.data.shape_keys
        ],
    )
    names = json.loads(args.names.read_text(encoding="utf-8")) if args.names else None
    masks = [m for m in mesh.modifiers if m.type == "MASK" and m.show_viewport]
    try:
        # Masks reindex vertices. Opening and wardrobe checks run separately on the visible result.
        for modifier in masks:
            modifier.show_viewport = False
        report = audit(
            actor,
            track,
            args.role,
            names=names,
            lips=(mesh, *args.pair[0]),
            pairs=args.pair[1:],
            substeps=args.substeps,
            separations=[(scene.objects[a], ga, scene.objects[b], gb) for a, ga, b, gb in args.separate],
            contacts=[
                (channel, scene.objects[a], ga, scene.objects[b], gb, float(mm) / 1000)
                for channel, a, ga, b, gb, mm in args.contact
            ],
            rigid=[(scene.objects[part], int(a), int(b)) for part, a, b in args.rigid_span],
            expressions=(expressions or {}).get(args.role, {}),
        )
    finally:
        for modifier in masks:
            modifier.show_viewport = True
    report.update(
        scene_sha256=fingerprint(Path(bpy.data.filepath)),
        mesh=mesh.name,
        rig=rig.name,
        shot=args.shot,
        expressions=expression_id,
        version=bpy.app.version_string,
    )
    put(root, args.output, report)
    print("Face", args.role, report["frames"], "frames", report["gap_m"], "metres")
    if report["issues"] or report["missing"] or not report["active_frames"]:
        raise ValueError("Inspect the face report before submitting the saved scene")


if __name__ == "__main__":
    main()
