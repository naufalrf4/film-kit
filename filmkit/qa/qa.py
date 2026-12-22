"""Check checkpoint evidence against the current edit and camera baseline."""

import argparse
import json
import subprocess
from pathlib import Path

from .evidence import render_cached, tile
from .media import probe
from .plan import read


def _checkpoint(spec, folder, ref):
    data = json.loads((folder / "review.json").read_text())
    lock = data["lock"]
    if ref["stage"] != "clay" or lock != ref["lock"]:
        raise ValueError("Camera baseline mismatch")
    shot = next((s for s in spec["shots"] if s["id"] == lock["shot"]), None)
    size = [spec["width"], spec["height"]]
    if not shot or lock["size"] != size or lock["fps"] != spec["fps"]:
        raise ValueError("Stale shot or format")
    a, b = shot["in"], shot["out"] - 1
    frames = sorted({a, (a + b) // 2, b})
    if data["frames"] != frames or [r[0] for r in lock["track"]] != list(range(a, b + 1)):
        raise ValueError("Incomplete or stale frame list")
    return data


def _measure(folder, data, moving):
    lock = data["lock"]
    size = lock["size"]
    warnings, stats = [], []
    prev = None
    for frame in data["frames"]:
        path = folder / f"{frame:06}.png"
        if not path.is_file():
            raise FileNotFoundError(path)
        info = probe(path, "-show_streams")["streams"][0]
        if info["codec_name"] != "png" or [info["width"], info["height"]] != [n // 4 for n in size]:
            raise ValueError(f"Unexpected image format at {frame}")
        pixels = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-vf",
                "scale=96:96",
                "-pix_fmt",
                "gray",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        if len(pixels) != 96 * 96:
            raise ValueError(f"Missing pixels at {frame}")
        mean = sum(pixels) / len(pixels)
        stats.append({"frame": frame, "mean_gray": round(mean, 2)})
        if mean < 5 or mean > 250 or max(pixels) - min(pixels) < 5:
            warnings.append(f"{frame}: extreme or flat exposure")
        if moving and prev == pixels:
            warnings.append(f"{frame}: repeated thumbnail on expected motion")
        prev = pixels
    return {"shot": lock["shot"], "samples": stats, "warnings": warnings}


def audit(root, folder, baseline, moving=False):
    ref = json.loads((baseline / "review.json").read_text())
    return _measure(folder, _checkpoint(read(root), folder, ref), moving)


LABELS = {
    "clay": "Bentuk",
    "wire": "Topologi",
    "material": "Material",
    "wear": "Detail permukaan",
    "surfaces": "Lingkungan",
    "scatter": "Vegetasi",
    "sky": "Langit",
    "lighting": "Cahaya",
}


def _grid(stages, frame, output):
    width, height = 270, 506
    cols = min(len(stages), 4)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-filter_complex_threads", "2"]
    cells, layout, inputs = [], [], []
    for i, (stage, folder) in enumerate(stages.items()):
        cmd.extend(["-i", folder / f"{frame:06}.png"])
        label = f"{i + 1:02}   {LABELS[stage]}    f{frame}"
        cells.append(f"[{i}:v:0]" + tile(label, width, height) + f"[t{i}]")
        inputs.append(f"[t{i}]")
        layout.append(f"{i % cols * width}_{i // cols * height}")
    cells.append("".join(inputs) + f"xstack=inputs={len(stages)}:layout={'|'.join(layout)}:fill=black[out]")
    subprocess.run(
        cmd + ["-filter_complex", ";".join(cells), "-map", "[out]", "-frames:v", "1", output], check=True
    )


def stage_sheet(root, folders, baseline, output, *, frame=None, moving=False):
    """Compare one frame per pass, with integrity and motion checks across all samples."""
    if not 1 <= len(folders) <= 7:
        raise ValueError("Choose one to seven passes in addition to clay")
    spec = read(root)
    ref = json.loads((baseline / "review.json").read_text())
    passes, inputs = {}, []
    for folder in (baseline, *folders):
        data = _checkpoint(spec, folder, ref)
        stage = data["stage"]
        if stage not in LABELS or stage in passes:
            raise ValueError("Expected distinct look passes and one clay baseline")
        passes[stage] = (folder, data)
        inputs.append(folder / "review.json")
        inputs.extend(folder / f"{f:06}.png" for f in data["frames"])
    frames = ref["frames"]
    if frame is None:
        frame = frames[(len(frames) - 1) // 2]
    if frame not in frames:
        raise ValueError(f"Choose a sampled frame from {frames}")

    def create(path):
        warnings = []
        for stage, (folder, data) in passes.items():
            report = _measure(folder, data, moving)
            warnings.extend(f"{stage} {issue}" for issue in report["warnings"])
        _grid({name: folder for name, (folder, _) in passes.items()}, frame, path)
        return dict(shot=ref["lock"]["shot"], frame=frame, stages=list(passes), warnings=warnings)

    return render_cached(inputs, ["look-v1", frame, moving], output, create)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folders", nargs="+", type=Path)
    cli.add_argument("--match", type=Path, required=True)
    cli.add_argument("--moving", action="store_true")
    cli.add_argument("--sheet", type=Path, help="Compare passes with clay in one PNG")
    cli.add_argument("--frame", type=int, help="Sampled frame to show, defaults to the middle")
    args = cli.parse_args()
    try:
        if args.sheet:
            report = stage_sheet(
                Path.cwd(), args.folders, args.match, args.sheet, frame=args.frame, moving=args.moving
            )
        elif len(args.folders) == 1 and args.frame is None:
            report = audit(Path.cwd(), args.folders[0], args.match, args.moving)
        else:
            cli.error("Provide --sheet with multiple passes or --frame")
    except (ValueError, KeyError, TypeError, OSError, IndexError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report["warnings"] else 0)
