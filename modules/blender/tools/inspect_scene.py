"""Check a Blender scene without mutating it or starting a render."""

import argparse
import json
import sys
from pathlib import Path

import bpy

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parents[3])]
from filmkit.plan import fingerprint

from modules.blender.materials.audit import audit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
parser.add_argument("--frames", type=int, nargs="+")
parser.add_argument("--hero", action="append", default=[])
parser.add_argument("--pair", nargs=2, action="append", default=[])
parser.add_argument(
    "--opening", nargs=5, metavar=("MESH", "X", "Y", "WIDTH", "HEIGHT"), action="append", default=[]
)
parser.add_argument("--step", type=int, default=4, help="Pixel step for wardrobe opening probes")
parser.add_argument("--strict", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
scene = bpy.context.scene
if args.output.exists() or args.output.is_symlink():
    parser.error("Choose an unused report path")
frames = args.frames or range(scene.frame_start, scene.frame_end + 1)
report = audit(scene, frames, heroes=args.hero, pairs=args.pair)
if args.opening:
    from modules.blender.characters.wardrobe import inspect_opening

    report["openings"] = [
        inspect_opening(scene, scene.objects[name], frames, tuple(map(int, region)), step=args.step)
        for name, *region in args.opening
    ]
report.update(
    version=bpy.app.version_string,
    sampled=bool(args.frames),
    scene_sha256=fingerprint(Path(bpy.data.filepath)),
    fps=scene.render.fps / scene.render.fps_base,
)
with args.output.open("x") as stream:
    json.dump(report, stream, indent=2, ensure_ascii=False)
print(
    "Coverage", len(report["objects"]), "objects", report["frames"], "frames", len(report["issues"]), "flags"
)
if args.strict:
    from filmkit.pipeline.requirements import check_openings

    if any(row["category"] == "technical" for row in report["issues"]):
        raise ValueError("Check technical issues in the material report")
    if args.opening:
        check_openings(report)
