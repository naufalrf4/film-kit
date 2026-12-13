"""Only evict inactive, reproducible artifacts with known layouts in this project."""

import re
import time

from .timeline import BUSES


def prune(folder, days, apply=False):
    if days < 1:
        raise ValueError("Minimum retention is one day")
    cutoff = time.time() - days * 86400
    totals = dict(artifacts=0, audio_bytes=0, video_bytes=0, review_bytes=0, applied=apply)
    if folder.is_symlink():
        raise ValueError("Unexpected cache symlink")
    groups = {k: ("audio.wav", "sha256", "audio_bytes") for k in (*BUSES, "master")}
    groups.update(
        composite=("video.mp4", "sha256", "video_bytes"),
        graphics=("video.mov", "sha256", "video_bytes"),
        evidence=("preview.png", "receipt.json", "review_bytes"),
    )
    for label, (file, stamp, category) in groups.items():
        parent = folder / label
        if not parent.is_dir() or parent.is_symlink():
            continue
        for item in parent.iterdir():
            if item.is_symlink() or not item.is_dir() or not re.fullmatch("[0-9a-f]{64}", item.name):
                continue
            if {p.name for p in item.iterdir()} != {file, stamp}:
                continue
            paths = [item / file, item / stamp]
            if any(p.is_symlink() or not p.is_file() or p.stat().st_mtime >= cutoff for p in paths):
                continue
            totals[category] += paths[0].stat().st_size
            totals["artifacts"] += 1
            if apply:
                for path in paths:
                    path.unlink()
                item.rmdir()
    return totals
