"""Content-addressed image review. Never infer approval from a cache hit."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .artifacts import location
from .plan import digest, fingerprint
from .production import cache


def tile(label, width=288, height=384):
    return (
        f"scale={width}:{height - 26}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:({height - 26}-ih)/2,setsar=1,"
        f"drawtext=text='{label}':x=8:y={height - 22}:fontsize=15:fontcolor=white"
    )


def render_cached(inputs, recipe, output, create):
    if output.suffix.lower() != ".png" or output.exists() or output.is_symlink():
        raise ValueError("Choose an unused PNG path")
    engine = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    inputs_key = [engine, recipe, [fingerprint(path) for path in inputs]]
    folder = location(cache(Path.cwd()), "evidence", inputs_key)
    folder.mkdir(parents=True, exist_ok=True)
    png, meta = folder / "preview.png", folder / "receipt.json"
    if meta.is_symlink() or png.is_symlink():
        raise ValueError("Unexpected evidence cache symlink")
    saved = {}
    if meta.is_file() and png.is_file():
        try:
            saved = json.loads(meta.read_text())
        except (ValueError, UnicodeError):
            saved = {}
    hit = (
        isinstance(saved, dict)
        and isinstance(saved.get("report"), dict)
        and saved.get("sha") == fingerprint(png)
        and saved.get("binding") == digest([folder.name, saved["sha"], saved["report"]])
    )
    if not hit:
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            image = Path(tmp) / "preview.png"
            report = create(image)
            if not image.is_file() or not image.stat().st_size:
                raise ValueError("No preview was generated")
            saved = dict(sha=fingerprint(image), report=report)
            saved["binding"] = digest([folder.name, saved["sha"], report])
            record = Path(tmp) / "receipt.json"
            record.write_text(json.dumps(saved, allow_nan=False))
            image.replace(png)
            record.replace(meta)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        copy = Path(tmp) / "copy.png"
        shutil.copyfile(png, copy)
        if fingerprint(copy) != saved["sha"]:
            raise ValueError("Evidence changed while being read")
        os.link(copy, output)
    meta.touch()
    return dict(**saved["report"], cached=hit)
