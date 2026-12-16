"""Import an existing numbered PNG sequence at its intended playback frame rate."""

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .media import check_geometry, probe
from .plan import fingerprint
from .specification import check_source


def check_display(folder, start, stop):
    data = probe(
        folder / "%06d.png",
        "-f",
        "image2",
        "-start_number",
        str(start),
        "-read_intervals",
        f"%+#{stop - start}",
        "-show_frames",
        "-show_entries",
        "frame=color_transfer,color_primaries:frame_tags=:frame_side_data=",
    )
    frames = data.get("frames", [])
    if len(frames) != stop - start:
        raise ValueError("Cannot inspect the entire source interval")
    for i, frame in enumerate(frames, start):
        check_source(frame, f"frame {i}")


def _inspect(folder, count):
    meta = probe(
        folder / "%06d.png",
        "-f",
        "image2",
        "-start_number",
        "0",
        "-err_detect",
        "explode",
        "-show_streams",
        "-show_frames",
        "-show_entries",
        "frame=width,height,pix_fmt,sample_aspect_ratio",
    )
    frames = meta.get("frames", [])
    stream = meta["streams"][0]
    if stream["codec_name"] != "png" or len(frames) != count:
        raise ValueError("Incomplete or unreadable PNG sequence")
    check_geometry(stream)
    width, height = stream["width"], stream["height"]
    if width % 2 or height % 2:
        raise ValueError("Use even image dimensions")
    for i, frame in enumerate(frames):
        check_geometry(frame)
        if any(frame[k] != stream[k] for k in ("width", "height", "pix_fmt")):
            raise ValueError(f"Image format changed at frame {i}")
    return width, height


def ingest(first, output, count, fps):
    pattern = re.fullmatch(r"(.*?)([0-9]+)\.png", first.name)
    if not pattern or type(count) is not int or count < 1 or type(fps) is not int or fps < 1:
        raise ValueError("Provide a numbered PNG, positive frame count and playback fps")
    if output.exists() or output.is_symlink():
        raise ValueError("Choose an unused plate folder")
    prefix, number = pattern.groups()
    start = int(number)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staging = Path(tmp) / "plate"
        staging.mkdir()
        hashes = []
        for i in range(count):
            source = first.with_name(f"{prefix}{start + i:0{len(number)}}.png")
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Missing or linked source frame: {source}")
            target = staging / f"{i:06}.png"
            shutil.copyfile(source, target)
            hashes.append(fingerprint(target))
        width, height = _inspect(staging, count)
        info = dict(version=1, fps=fps, width=width, height=height, frames=count, first=start)
        (staging / "plate.json").write_text(json.dumps(dict(info, sha256=hashes), indent=2) + "\n")
        staging.rename(output)
    return info


def verify(folder, spec, shot):
    index = folder / "plate.json"
    if folder.is_symlink() or index.is_symlink():
        raise ValueError("Expected a local plate and manifest")
    data = json.loads(index.read_text())
    if data["version"] != 1 or any(data[k] != spec[k] for k in ("width", "height", "fps")):
        raise ValueError(f"Plate format differs from edit: {shot['id']}")
    start, stop = shot["in"], shot["out"]
    hashes = data["sha256"]
    if data["frames"] != len(hashes) or not 0 <= start < stop <= len(hashes):
        raise ValueError(f"Shot interval outside plate: {shot['id']}")
    for i in range(start, stop):
        path = folder / f"{i:06}.png"
        if path.is_symlink() or not path.is_file() or fingerprint(path) != hashes[i]:
            raise ValueError(f"Invalid plate frame {i} in {shot['id']}")
    return hashes[start:stop]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("first", type=Path, help="First PNG, e.g. frame-0144.png")
    cli.add_argument("output", type=Path)
    cli.add_argument("--count", type=int, required=True)
    cli.add_argument("--fps", type=int, required=True)
    args = cli.parse_args()
    try:
        print(json.dumps(ingest(args.first, args.output, args.count, args.fps)))
    except (ValueError, KeyError, TypeError, OSError, IndexError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
