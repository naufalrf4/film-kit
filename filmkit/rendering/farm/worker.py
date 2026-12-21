"""Run one persistent Blender batch. Only verified frames are reusable."""

import argparse
import json
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

from .bundle import inspect, verify, version


def work(folder, first, stop, expected=None):
    start = time.monotonic()
    key, required, shot = inspect(folder)
    if expected and key != expected:
        raise ValueError("Unexpected job identity")
    if not shot["in"] <= first < stop <= shot["out"]:
        raise ValueError("Range outside shot")
    results = folder / "results" / key
    if not results.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Unexpected results location")
    missing = []
    for frame in range(first, stop):
        try:
            verify(results, frame, frame + 1)
        except (OSError, ValueError):
            missing.append(frame)
    report = dict(rendered=0, reused=stop - first, seconds=0, bytes=0)
    if missing:
        if version() != required:
            raise ValueError(f"Need Blender {required}")
        cmd = [
            "blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            folder / "shot.blend",
            "--python-exit-code",
            "1",
            "-P",
            folder / "batch.py",
            "--",
            shot["id"],
            str(first),
            str(stop),
            results,
            "--flat",
        ]
        tail = deque(maxlen=15)
        receipt = None
        with subprocess.Popen(
            cmd, text=True, errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        ) as process:
            for line in process.stdout:
                if line.startswith("FILMKIT_BATCH "):
                    receipt = line.removeprefix("FILMKIT_BATCH ")
                elif line.startswith(("Frame ", "Selected ")):
                    print(line.rstrip(), file=sys.stderr, flush=True)
                else:
                    tail.append(line)
            if process.wait() or not receipt:
                raise RuntimeError("Blender batch failed\n" + "".join(tail))
        report = json.loads(receipt)
        verify(results, first, stop)
    return dict(job=key, first=first, stop=stop, elapsed=round(time.monotonic() - start, 3), **report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("first", type=int)
    parser.add_argument("stop", type=int)
    parser.add_argument("key")
    args = parser.parse_args()
    print(json.dumps(work(Path.cwd(), args.first, args.stop, args.key)))
