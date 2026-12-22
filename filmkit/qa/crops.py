"""Check centre crops on final pixels, including text, credits and effects."""

import argparse
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

from .evidence import render_cached, tile
from .media import video_format


def windows(width, height, ratios):
    if not 1 <= len(ratios) <= 3:
        raise ValueError("Choose one to three aspect ratios")
    boxes = {"native": [0, 0, width, height]}
    for ratio in ratios:
        if not re.fullmatch("[1-9][0-9]{0,4}:[1-9][0-9]{0,4}", ratio):
            raise ValueError("Expected a positive W:H crop")
        value = Fraction(*map(int, ratio.split(":")))
        x, y = value.numerator, value.denominator
        units = min(width // x, height // y)
        w, h = x * units, y * units
        region = [(width - w) // 2, (height - h) // 2, w, h]
        if not units or region in boxes.values():
            raise ValueError(f"Crop must fit and differ from the other views: {ratio}")
        boxes[ratio] = region
    return boxes


def _build(source, output, frames, ratios):
    count, _, width, height = video_format(source)
    if not 1 <= len(frames) <= 4 or frames[0] < 0 or frames[-1] >= count:
        raise ValueError("Choose one to four distinct frames inside the source")
    boxes = windows(width, height, ratios)
    expr = "+".join(f"eq(n,{i})" for i in frames)
    branches = "".join(f"[v{i}]" for i in range(len(boxes)))
    filters = [f"[0:v:0]select='{expr}',format=gbrp,setpts=N/TB,split={len(boxes)}{branches}"]
    for i, (ratio, (x, y, w, h)) in enumerate(boxes.items()):
        view = f"[v{i}]crop={w}:{h}:{x}:{y}:exact=1," + tile(ratio.replace(":", " x "))
        if not i:
            for index, frame in enumerate(frames):
                view += (
                    f",drawtext=text='f{frame}':x=94:y=362:fontsize=15:fontcolor=white:enable='eq(n,{index})'"
                )
        filters.append(view + f"[col{i}]")
    columns = "".join(f"[col{i}]" for i in range(len(boxes)))
    filters.append(f"{columns}hstack=inputs={len(boxes)},tile=1x{len(frames)}:nb_frames={len(frames)}[out]")
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-filter_complex_threads",
            "2",
            "-i",
            source,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-frames:v",
            "1",
            output,
        ],
        check=True,
    )
    return dict(frames=count, selected=frames, rectangles=boxes)


def crops(source, output, marks=(), ratios=("3:4", "1:1")):
    frames = sorted(set(marks or (0,)))
    return render_cached(
        [source],
        ["crops-v1", frames, ratios],
        output,
        lambda path: _build(source, path, frames, ratios),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--mark", action="append", type=int, default=[])
    cli.add_argument("--ratio", action="append", metavar="W:H")
    args = cli.parse_args()
    try:
        print(json.dumps(crops(args.source, args.output, args.mark, args.ratio or ["3:4", "1:1"])))
    except (KeyError, ValueError, TypeError, OSError, IndexError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
