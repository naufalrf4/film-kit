"""Align two revisions by decoded frame, optionally zooming the same region in both."""

import argparse
import json
import subprocess
from pathlib import Path

from .evidence import render_cached, tile
from .media import crop_filter, video_format


def _build(before, after, marks, rect, reference, output):
    info = video_format(before)
    if info != video_format(after):
        raise ValueError("Use revisions with equal resolution, fps and frame count")
    count, _, width, height = info
    frames = sorted(set(marks or (0, (count - 1) // 2, count - 1)))
    if not frames or len(frames) > 4 or frames[0] < 0 or frames[-1] >= count:
        raise ValueError("Choose one to four frame indices inside both inputs")
    crop = crop_filter(rect, width, height)
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-n",
        "-filter_complex_threads",
        "2",
        "-i",
        before,
        "-i",
        after,
    ]
    filters = []
    if reference:
        if video_format(reference)[0] != 1:
            raise ValueError("Expected a single reference image")
        cmd += ["-i", reference]
        filters.append(
            "[2:v:0]"
            + tile("REF")
            + ",split="
            + str(len(frames))
            + "".join(f"[ref{i}]" for i in range(len(frames)))
        )
    for index, prefix in enumerate(("a", "b")):
        expr = "+".join(f"eq(n,{f})" for f in frames)
        filters.append(
            f"[{index}:v:0]select='{expr}',format=gbrp{crop},setpts=N/TB,split={len(frames)}"
            + "".join(f"[{prefix}{i}]" for i in range(len(frames)))
        )
    for i, frame in enumerate(frames):
        for prefix, label in (("a", "OLD"), ("b", "NEW")):
            filters.append(
                f"[{prefix}{i}]trim=start_frame={i}:end_frame={i + 1},setpts=PTS-STARTPTS,"
                f"split[{prefix}src{i}][{prefix}diff{i}]"
            )
            filters.append(f"[{prefix}src{i}]" + tile(f"{label}   f{frame}") + f"[{prefix}t{i}]")
        filters.append(f"[adiff{i}][bdiff{i}]blend=all_mode=difference," + tile("DIFF") + f"[diff{i}]")
        ref = f"[ref{i}]" if reference else ""
        filters.append(f"{ref}[at{i}][bt{i}][diff{i}]hstack=inputs={4 if reference else 3}[row{i}]")
    result = "[row0]"
    if len(frames) > 1:
        filters.append("".join(f"[row{i}]" for i in range(len(frames))) + f"vstack=inputs={len(frames)}[out]")
        result = "[out]"
    subprocess.run(
        cmd + ["-filter_complex", ";".join(filters), "-map", result, "-frames:v", "1", output], check=True
    )
    return dict(frames=count, selected=frames, crop=rect, reference=bool(reference))


def compare(before, after, output, *, marks=(), rect=None, reference=None):
    inputs = [before, after] + ([reference] if reference else [])
    recipe = ["compare-v2", marks, rect, bool(reference)]
    return render_cached(
        inputs, recipe, output, lambda path: _build(before, after, marks, rect, reference, path)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--mark", type=int, action="append", default=[])
    parser.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    args = parser.parse_args()
    print(
        json.dumps(
            compare(
                args.before,
                args.after,
                args.output,
                marks=args.mark,
                rect=args.crop,
                reference=args.reference,
            )
        )
    )
