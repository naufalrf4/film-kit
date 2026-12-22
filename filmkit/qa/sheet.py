"""Select a small frame sample locally. Frame numbers are zero-based decode indices."""

import argparse
import json
import subprocess
from math import isqrt
from pathlib import Path

from .evidence import render_cached
from .media import crop_filter, video_format
from .plan import read
from .temporal import scan


def select(deltas, marks=()):
    last = len(deltas)
    chosen = {0, last, *marks}
    if min(chosen) < 0 or max(chosen) > last or len(chosen) > 8:
        raise ValueError("Choose up to six cue frames inside the clip")
    while len(chosen) < 8:
        ordered = sorted(chosen)
        candidates = []
        for left, right in zip(ordered, ordered[1:]):
            if right - left < 2:
                continue
            start = left + max(1, (right - left) // 4)
            end = right - max(1, (right - left) // 4)
            peak = max(range(start, end + 1), key=lambda i: (deltas[i - 1], -abs(2 * i - left - right)))
            if deltas[peak - 1] >= 0.12:
                candidates.append((right - left, deltas[peak - 1], peak))
        if not candidates:
            break
        chosen.add(max(candidates)[2])
    return sorted(chosen)


def edit_marks(shots):
    """Cuts, payoff frames and representative midpoints in the decoded edit."""
    spans = []
    cursor = 0
    for shot in shots:
        length = shot["out"] - shot["in"]
        reveal = shot.get("story", {}).get("reveal")
        if reveal is not None and (type(reveal) is not int or not 0 <= reveal < length):
            raise ValueError(f"Invalid reveal in {shot['id']}")
        spans.append((cursor, cursor + length, reveal, shot["id"]))
        cursor += length
    return spans


def sample(deltas, report, marks, spans):
    pins = {0, len(deltas), *marks}
    cuts = {first for first, *_ in spans}
    if spans and spans[-1][1] != len(deltas) + 1:
        raise ValueError("Edit length differs from decoded frames")
    for issue in ("exposure_jumps", "possible_freezes"):
        report[issue] = [frame for frame in report[issue] if frame not in cuts]
        if report[issue]:
            frame = report[issue][0]
            pair = {frame - 1, frame}
            if len(pins | pair) <= 8:
                pins.update(pair)
    for explicit in (True, False):
        options = [
            first + (reveal if explicit else (end - first) // 2)
            for first, end, reveal, _ in spans
            if (reveal is not None) == explicit
        ]
        while options and len(pins) < 8:
            frame = max(options, key=lambda f: min(abs(f - p) for p in pins))
            options.remove(frame)
            pins.add(frame)
    return select(deltas, pins)


def sheet(video, output, marks=(), *, shots=()):
    spans = edit_marks(shots)
    return render_cached(
        [video],
        ["sheet-v4", sorted(set(marks)), spans],
        output,
        lambda path: _build(video, path, marks, spans),
    )


def sequence(video, output, first, stop, rect=None):
    """Show every frame of one short beat, with labels outside the image."""
    if type(first) is not int or type(stop) is not int or first < 0 or not 1 <= stop - first <= 36:
        raise ValueError("Choose 1–36 consecutive frames, excluding stop")
    return render_cached(
        [video],
        ["sequence-v1", first, stop, rect],
        output,
        lambda path: _sequence(video, path, first, stop, rect),
    )


def _sequence(video, output, first, stop, rect):
    count, _, w, h = video_format(video)
    if stop > count:
        raise ValueError("Sequence exceeds decoded frame count")
    crop = crop_filter(rect, w, h)
    if rect is not None:
        w, h = rect[2:]
    total = stop - first
    columns = isqrt(total - 1) + 1
    rows = (total + columns - 1) // columns
    scale = min(1, 300 / max(w, h))
    width, height = max(1, round(w * scale)), max(1, round(h * scale))
    cw, ch = max(width, 96), height + 24
    x = (cw - width) // 2
    filters = f"trim=start_frame={first}:end_frame={stop},setpts=PTS-STARTPTS,format=rgb24{crop}"
    if scale < 1:
        filters += f",scale={width}:{height}:flags=area"
    filters += (
        f",pad={cw}:{ch}:{x}:0,setsar=1,"
        f"drawtext=text='f%{{n}}':start_number={first}:x=5:y={height + 4}:fontsize=14:fontcolor=white,"
        f"tile={columns}x{rows}:nb_frames={total}:padding=2"
    )
    _write(video, output, filters)
    return dict(
        frames=count,
        selected=list(range(first, stop)),
        crop=list(rect) if rect is not None else None,
        grid=[columns, rows],
        cell=[cw, ch],
        image_in_cell=[x, 0, width, height],
    )


def _write(video, output, filters):
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-xerror",
            "-i",
            video,
            "-map",
            "0:v:0",
            "-vf",
            filters,
            "-frames:v",
            "1",
            output,
        ],
        check=True,
    )
    if not output.is_file() or not output.stat().st_size:
        raise ValueError("No contact sheet generated")


def _build(video, output, marks, spans):
    deltas = []
    report = scan(video, changes=deltas)
    frames = sample(deltas, report, marks, spans)
    columns = min(4, len(frames))
    rows = (len(frames) + columns - 1) // columns
    expr = "+".join(f"eq(n,{i})" for i in frames)
    filters = (
        f"select='{expr}',scale=256:384:force_original_aspect_ratio=decrease,"
        "pad=256:412:(ow-iw)/2:(384-ih)/2,setsar=1"
    )
    for index, number in enumerate(frames):
        filters += f",drawtext=text='f{number}':x=8:y=388:fontsize=16:fontcolor=white:enable='eq(n,{index})'"
    filters += f",tile={columns}x{rows}:nb_frames={len(frames)}:padding=2"
    _write(video, output, filters)
    unseen = [key for first, end, _, key in spans if not any(first <= f < end for f in frames)]
    return dict(
        frames=report["frames"],
        selected=frames,
        unsampled=dict(count=len(unseen), first=unseen[:6]),
        flags={k: dict(count=len(v), first=v[:6]) for k, v in report.items() if k != "frames"},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mark", type=int, action="append", default=[])
    edit = parser.add_mutually_exclusive_group()
    edit.add_argument(
        "--sequence",
        type=int,
        nargs=2,
        metavar=("FIRST", "STOP"),
        help="Show 1–36 consecutive frames. STOP is exclusive.",
    )
    parser.add_argument(
        "--crop",
        type=int,
        nargs=4,
        metavar=("X", "Y", "W", "H"),
        help="Source pixels for --sequence, origin at top left",
    )
    edit.add_argument("--cut", help="Read edits/NAME.json (or legacy cuts/NAME.json)", metavar="NAME")
    edit.add_argument("--edit", action="store_true", help="Use shot boundaries and reveals in film.json")
    args = parser.parse_args()
    try:
        if args.sequence:
            if args.mark:
                parser.error("Choose either consecutive frames or selected marks")
            result = sequence(args.video, args.output, *args.sequence, args.crop)
        else:
            if args.crop:
                parser.error("Use --crop with --sequence")
            shots = read(Path.cwd(), args.cut)["shots"] if args.edit or args.cut is not None else []
            result = sheet(args.video, args.output, args.mark, shots=shots)
        print(json.dumps(result))
    except (KeyError, ValueError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
