"""Assemble verified farm results. Cache each shot's independent composite."""

import os
import subprocess
import tempfile
from pathlib import Path

from .artifacts import group, media
from .farm.bundle import inspect, verify, visual_hash
from .layers import compose, signature, with_design
from .media import verify_video
from .plan import design_base, fingerprint, read, render_settings
from .plates import check_display
from .plates import verify as verify_plate
from .production import cache
from .specification import COLOR_FILTER, delivery

# x264 auto-selects different frame threading under different CPU affinities.
ENCODER = (
    "-c:v",
    "libx264",
    "-threads:v",
    "6",
    "-crf",
    "15",
    "-preset",
    "medium",
    "-pix_fmt",
    "yuv420p",
    "-colorspace",
    "bt709",
)


def _plate(root, spec, shot, folder):
    if design_base(shot):
        return None
    if "plate" in shot:
        return root / Path(shot["plate"]).expanduser()
    key, _, source = inspect(folder)
    package = read(folder)
    if package.get("visual_hash") != visual_hash(root, spec, shot):
        raise ValueError(f"Visual inputs changed: {folder.name}")
    if any(package[k] != spec[k] for k in ("fps", "width", "height")) or package["render"] != render_settings(
        spec, shot
    ):
        raise ValueError(f"Stale render settings: {folder.name}")
    if source["id"] != shot["id"] or not source["in"] <= shot["in"] < shot["out"] <= source["out"]:
        raise ValueError(f"Wrong shot or interval: {folder.name}")
    return folder / "results" / key


def _composite(root, spec, shot, frames):
    fps, start, stop = spec["fps"], shot["in"], shot["out"]
    shot, base = with_design(root, spec, shot)
    if base:
        frame_ids = ["design", fingerprint(base)]
        inputs = ["-i", str(base)]
    else:
        frame_ids = verify_plate(frames, spec, shot) if "plate" in shot else verify(frames, start, stop)
        inputs = ["-framerate", str(fps), "-start_number", str(start), "-i", str(frames / "%06d.png")]
    overlays = signature(shot, lambda p: fingerprint(root / Path(p).expanduser()))
    version = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    post = COLOR_FILTER if delivery(spec) else "scale=out_color_matrix=bt709,format=yuv420p"
    recipe = ["composite-v2", ENCODER, version, frame_ids, overlays, spec["width"], spec["height"], fps]
    if "delivery" in spec:
        recipe.extend([post, "check-srgb-inputs-v1"])

    def build(clip):
        if delivery(spec) and not base:
            check_display(frames, start, stop)
        filters = compose(root, spec, shot, "null", post) if overlays else ["-vf", post]
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                *inputs,
                *filters,
                "-frames:v",
                str(stop - start),
                *ENCODER,
                "-video_track_timescale",
                str(fps * 1000),
                clip,
            ],
            check=True,
        )
        verify_video(clip, dict(spec, shots=[shot], audio=None, mix=None), True)

    return media(cache(root), "composite", "video.mp4", recipe, build)


def finish(root, spec, jobs, audio, target, *, cut=None):
    from .pipeline.requirements import before_finish, delivery_inputs

    approval, audio = delivery_inputs(root, spec, jobs, audio, cut=cut)
    if spec.get("graphics"):
        raise ValueError("Bake external graphics in the editor or use shot layers")
    receipt = target.with_suffix(".master.json")
    if approval and (
        receipt.exists() or receipt.is_symlink() or not target.resolve().is_relative_to(root.resolve())
    ):
        raise ValueError("Use a new project-local path for the master and its evidence")
    if target.exists() or target.is_symlink() or target.suffix != ".mp4":
        raise ValueError("Expected unused MP4")
    target.parent.mkdir(parents=True, exist_ok=True)
    # The concat list contains only fixed names, including for project paths with quotes.
    staging = group(cache(root), "composite")
    staging.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(dir=staging) as tmp,
        tempfile.TemporaryDirectory(dir=target.parent) as dest,
    ):
        work = Path(tmp)
        parts = []
        for i, shot in enumerate(spec["shots"]):
            frames = _plate(root, spec, shot, jobs / shot["id"])
            name = f"{i}.mp4"
            os.link(_composite(root, spec, shot, frames), work / name)
            parts.append(f"file '{name}'")
        (work / "parts.txt").write_text("\n".join(parts))
        result = Path(dest) / "master.mp4"
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "concat", "-i", str(work / "parts.txt")]
        if audio:
            cmd.extend(
                [
                    "-i",
                    str(root / Path(audio).expanduser()),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "256k",
                    *(["-ar", "48000", "-ac", "2"] if delivery(spec) else []),
                ]
            )
        subprocess.run(cmd + ["-c:v", "copy", "-movflags", "+faststart", result], check=True)
        verify_video(result, spec, True)
        if approval and approval != before_finish(root, spec, jobs, audio, cut=cut):
            raise ValueError("Review decisions changed during finishing")
        if approval:
            from .pipeline.requirements import master_receipt
            from .records import put

            stamp = put(Path(dest), receipt.name, master_receipt(result, approval))
            os.link(stamp, receipt)
        os.link(result, target)
