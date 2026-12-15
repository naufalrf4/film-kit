"""Optional local SVG compositor. No renderer, font or media lookup on import."""

import subprocess
from pathlib import Path

from filmkit.artifacts import media
from filmkit.media import check_cadence, timing
from filmkit.plan import digest, fingerprint
from filmkit.production import cache

from .scene import Design
from .vector import Canvas


def doctor():
    result = {}
    for tool in ("rsvg-convert", "fc-match", "ffmpeg", "ffprobe"):
        flag = "-version" if tool.startswith("ff") else "--version"
        try:
            version = subprocess.check_output([tool, flag], stderr=subprocess.STDOUT, text=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise ValueError(f"Graphics requires {tool} on PATH") from exc
        result[tool] = " ".join(version.split()) if tool == "rsvg-convert" else version.splitlines()[0]
    encoders = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    if "qtrle" not in encoders:
        raise ValueError("Graphics requires the FFmpeg qtrle encoder")
    return result


def _renderer():
    source = {p.name: fingerprint(p) for p in Path(__file__).parent.glob("*.py")}
    return dict(doctor(), source=digest(source))


def dependencies(root, spec, shot):
    return list(Design(root, spec, shot, discover=True).files)


def signature(root, spec, shot):
    return Design(root, spec, shot).identity(_renderer())


def audit(root, spec, shot):
    scene = Design(root, spec, shot)
    findings = {}
    for frame in range(scene.clock.frames):
        Canvas(scene, frame, findings).markup()
    return dict(
        shot=shot["id"],
        mode=scene.mode,
        size=list(scene.size),
        frames=scene.clock.frames,
        components=scene.nodes,
        times=scene.clock.used,
        findings=list(findings.values()),
    )


def _encode(scene, clip):
    fps = scene.clock.spec["fps"]
    args = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-f",
        "image2pipe",
        "-framerate",
        str(fps),
        "-c:v",
        "png",
        "-i",
        "pipe:0",
        "-c:v",
        "qtrle",
        "-pix_fmt",
        "argb",
        "-video_track_timescale",
        str(fps * 1000),
        clip,
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        previous = png = None
        for frame in range(scene.clock.frames):
            markup = Canvas(scene, frame).markup()
            if markup != previous:
                png = subprocess.check_output(["rsvg-convert"], input=markup.encode())
                previous = markup
            encoder.stdin.write(png)
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, args)
    result = timing(clip)
    (stream,) = result["streams"]
    if (
        stream["codec_name"] != "qtrle"
        or stream["pix_fmt"] != "argb"
        or (stream["width"], stream["height"]) != scene.size
        or int(stream["nb_read_frames"]) != scene.clock.frames
        or any(stream[k] != f"{fps}/1" for k in ("avg_frame_rate", "r_frame_rate"))
    ):
        raise ValueError("Expected a straight-alpha clip matching the shot exactly")
    check_cadence(stream, result["frames"], fps)


def render(root, spec, shot):
    scene = Design(root, spec, shot)
    identity = scene.identity(_renderer())

    def build(clip):
        _encode(scene, clip)
        if signature(root, spec, shot) != identity:
            raise ValueError("Graphics changed during rendering")

    return media(cache(root), "graphics", "video.mov", identity, build)
