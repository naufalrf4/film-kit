"""Scan one continuous, moving shot for freezes and abrupt luma changes."""

import argparse
import json
import subprocess
from pathlib import Path


def scan(path, *, changes=None):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        "scale=90:160,format=gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    count, frozen, jumps = 0, [], []
    previous = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as decoder:
        while pixels := decoder.stdout.read(90 * 160):
            if len(pixels) != 90 * 160:
                raise ValueError("Incomplete decoded frame")
            if previous is not None:
                delta = sum(abs(a - b) for a, b in zip(previous, pixels)) / len(pixels)
                if changes is not None:
                    changes.append(delta)
                if delta < 0.12:
                    frozen.append(count)
                if abs(sum(previous) - sum(pixels)) / len(pixels) > 18:
                    jumps.append(count)
            previous = pixels
            count += 1
        if decoder.wait() or count < 2:
            raise ValueError("Expected at least two decoded frames")
    return dict(frames=count, possible_freezes=frozen, exposure_jumps=jumps)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("video", type=Path)
    report = scan(cli.parse_args().video)
    print(json.dumps(report))
    raise SystemExit(bool(report["possible_freezes"] or report["exposure_jumps"]))
