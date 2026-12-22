"""Align consecutive video frames with the mix or a full-length stem."""

import argparse
import json
import subprocess
from pathlib import Path

from .evidence import render_cached, tile
from .media import av_offsets, check_cadence, check_geometry, crop_filter, frame_rate, probe, timing

CELL = 200


def _build(source, output, anchor, stem, rect):
    meta = timing(source)
    video = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    if not video or not 0 <= anchor < int(video["nb_read_frames"]):
        raise ValueError("Choose a frame inside the source")
    check_geometry(video)
    count = int(video["nb_read_frames"])
    fps = round(frame_rate(video))
    if fps < 1 or abs(frame_rate(video) - fps) > 0.01:
        raise ValueError("Use a constant integer edit frame rate")
    check_cadence(video, meta["frames"], fps)
    crop = crop_filter(rect, video["width"], video["height"])
    streams = probe(stem, "-show_streams")["streams"] if stem else meta["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not audio or "duration" not in audio:
        raise ValueError("Expected audio with known duration")
    # Stems begin at edit zero. The embedded track shares the clip's timestamp origin.
    start, end = av_offsets({} if stem else video, audio, count / fps, float(audio["duration"]))
    if abs(start) > 0.001 or abs(end) > 1 / fps:
        raise ValueError("Use full-length audio aligned to the picture")

    first = max(0, min(anchor - 3, count - 8))
    stop = min(count, first + 8)
    selected = list(range(first, stop))
    width = CELL * len(selected)
    strip = f"[0:v:0]trim=start_frame={first}:end_frame={stop},setpts=PTS-STARTPTS,format=gbrp{crop},"
    strip += tile("", CELL, 262)
    for i, number in enumerate(selected):
        color = "0xffbe61" if number == anchor else "white"
        strip += f",drawtext=text='f{number}':x=8:y=240:fontsize=16:fontcolor={color}:enable='eq(n,{i})'"
    strip += f",tile={len(selected)}x1:nb_frames={len(selected)},format=rgb24[strip]"
    # Give each frame an integer number of waveform columns, even at 25 fps.
    samples = CELL * max(1, round(48000 / (CELL * fps)))
    waveform = (
        f"[{int(bool(stem))}:a:0]aresample={fps * samples},"
        f"atrim=start_sample={first * samples}:end_sample={stop * samples},asetpts=PTS-STARTPTS,"
        f"apad=whole_len={(stop - first) * samples},"
        f"showwavespic=s={width}x76:draw=full:filter=peak:scale=sqrt:colors=0x84ead7|0x84ead7,"
        f"format=rgb24,drawgrid=width={CELL}:height=76:thickness=1:color=0x515965[wave]"
    )
    graph = f"{strip};{waveform};[strip][wave]vstack=inputs=2[out]"
    cmd = ["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-n", "-filter_complex_threads", "2", "-i", source]
    if stem:
        cmd += ["-i", stem]
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[out]", "-frames:v", "1", output], check=True)
    return dict(selected=selected, frame=anchor, fps=fps, audio="stem" if stem else "mix", crop=rect)


def sync(source, output, anchor, *, stem=None, rect=None):
    inputs = [source, stem] if stem else [source]
    return render_cached(
        inputs, ["sync-v1", anchor, rect], output, lambda path: _build(source, path, anchor, stem, rect)
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("video", type=Path)
    cli.add_argument("output", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--frame", type=int)
    mode.add_argument(
        "--reference", type=Path, help="Check a full-length PCM WAV against the candidate audio"
    )
    cli.add_argument("--cut", help="Edit used for --reference")
    cli.add_argument("--stem", type=Path)
    cli.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    args = cli.parse_args()
    try:
        if args.reference:
            from .plan import read
            from .programme import compare_programme
            from .records import put

            if args.crop or args.stem or args.output.suffix.lower() != ".json":
                cli.error("Use --reference with a project-relative JSON output and no crop or stem")
            root = Path.cwd()
            if (root / args.output).exists() or args.output.is_absolute() or ".." in args.output.parts:
                cli.error("Use a new project-relative JSON report path")
            report = compare_programme(args.video, args.reference, read(root, args.cut))
            print(put(root, args.output.as_posix(), report))
        else:
            if args.cut:
                cli.error("--cut is only used with --reference")
            print(json.dumps(sync(args.video, args.output, args.frame, stem=args.stem, rect=args.crop)))
    except (ValueError, KeyError, TypeError, OSError, IndexError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
