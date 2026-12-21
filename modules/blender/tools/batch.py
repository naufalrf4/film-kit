"""Render an explicit shot interval. Reuse only hash-verified local frames."""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import bpy

source = Path(__file__).resolve()
packaged = (source.parent / "job.json").is_file()
root = source.parent if packaged else Path.cwd()
sys.path.insert(0, str(root))
if packaged:
    from scene import quality
else:
    sys.path.insert(0, str(source.parents[3]))
    from modules.blender.rendering import quality
from filmkit.plan import bake_stamps, digest, fingerprint, read, render_settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("shot")
    parser.add_argument("first", type=int)
    parser.add_argument("stop", type=int)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--flat", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    spec = read(root)
    shot = next(s for s in spec["shots"] if s["id"] == args.shot)
    if not args.flat:
        from filmkit.pipeline.requirements import before_render

        if before_render(root, spec, shot, Path(bpy.data.filepath)):
            parser.error("Use the verified worker package for approved production shots")
    spec["render"] = render_settings(spec, shot)
    if not bpy.app.background or not bpy.data.filepath:
        parser.error("Use a saved scene in background mode")
    if not shot["in"] <= args.first < args.stop <= shot["out"]:
        parser.error("Requested range outside shot")
    sources = [Path(bpy.data.filepath), Path(__file__), Path(quality.__file__)]
    sources.extend(root / Path(p).expanduser() for p in spec.get("shared", []) + shot["inputs"])
    expected = spec["baked"] if "baked" in spec else bake_stamps(root, spec, shot)
    quality.verify_bake(bpy.context.scene, expected)
    settings = [spec[k] for k in ("render", "width", "height", "fps")]
    if expected:
        settings.append(expected)
    key = digest([bpy.app.version_string, settings, [fingerprint(p) for p in sources]])
    if args.flat:
        from filmkit.farm.bundle import inspect

        job, required, _ = inspect(root)
        folder = root / "results" / job
        if (
            "baked" not in spec
            or required != bpy.app.version_string.split()[0]
            or Path(bpy.data.filepath).resolve() != (root / "shot.blend").resolve()
            or folder.is_symlink()
            or folder.parent.is_symlink()
            or folder.resolve() != args.cache.resolve()
        ):
            parser.error("Flat frame reuse is restricted to this verified worker package")
    else:
        folder = args.cache.resolve() / args.shot / key
    folder.mkdir(parents=True, exist_ok=True)
    scene = quality.configure(spec)
    stats = dict(rendered=0, reused=0, seconds=0.0, bytes=0)
    print("Frame folder", folder)
    for frame in range(args.first, args.stop):
        output = folder / f"{frame:06}.png"
        stamp = output.with_suffix(".sha256")
        if output.is_symlink() or stamp.is_symlink():
            raise ValueError(f"Refuse symlink for frame {frame}")
        if stamp.is_file() and output.is_file() and fingerprint(output) == stamp.read_text():
            stats["reused"] += 1
            continue
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            path = Path(tmp) / output.name
            start = time.monotonic()
            quality.render_png(scene, frame, path)
            receipt = path.with_suffix(".sha256")
            receipt.write_text(fingerprint(path))
            path.replace(output)
            receipt.replace(stamp)
            duration = time.monotonic() - start
            stats["seconds"] += duration
            stats["bytes"] += output.stat().st_size
            stats["rendered"] += 1
            print(f"Frame {frame} in {duration:.3f}s", flush=True)
    stats["seconds"] = round(stats["seconds"], 3)
    print("FILMKIT_BATCH " + json.dumps(stats), flush=True)


if __name__ == "__main__":
    main()
