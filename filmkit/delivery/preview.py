"""Assemble local proxies without changing source files."""

import json
import subprocess
import tempfile
from pathlib import Path

from .layers import with_design
from .media import probe, verify_video
from .plan import design_base, digest, fingerprint, output_size
from .plates import verify as verify_plate
from .records import put

FFMPEG = ["ffmpeg", "-nostdin", "-v", "error", "-n"]


def _source(shot):
    if design_base(shot):
        return "design"
    if shot.get("proxy"):
        return "proxy"
    return "plate" if "plate" in shot else "card"


def _dimensions(spec):
    w, h = output_size(spec)
    return 540, max(2, 2 * round(540 * h / w / 2))


def _identity(spec, review_key, audio_sha):
    if not isinstance(review_key, str) or not review_key.strip():
        raise ValueError("Expected the current preview review key")
    if (spec.get("audio") or spec.get("mix")) and not audio_sha:
        raise ValueError("Missing reviewed preview audio")
    width, height = _dimensions(spec)
    shots = [{"id": s["id"], "in": s["in"], "out": s["out"], "source": _source(s)} for s in spec["shots"]]
    return dict(
        version=1,
        review_key=review_key,
        audio_sha256=audio_sha,
        fps=spec["fps"],
        width=width,
        height=height,
        frames=sum(s["out"] - s["in"] for s in shots),
        shots=shots,
    )


def _pair(root, movie, receipt):
    if (
        movie.suffix != ".mp4"
        or receipt != movie.with_suffix(".preview.json")
        or not movie.is_relative_to(root.resolve())
        or movie.resolve() != movie
        or receipt.resolve() != receipt
    ):
        raise ValueError("Use a project-local MP4 and its matching .preview.json")


def _label(movie, identity):
    # Bind the edit to the encoded packets. A remux can copy tags from a different clip.
    source = ["-xerror", "-i", movie, "-map", "0", "-c", "copy"]
    raw = subprocess.check_output([*FFMPEG, *source, "-f", "streamhash", "-hash", "sha256", "-"], text=True)
    # FFmpeg streamhash v1 uses SHA256=hex, v2 prints plain hex after the size.
    hashes = [
        row.rsplit(",", 1)[-1].split("=")[-1].strip()
        for row in raw.splitlines()
        if row and not row.startswith("#")
    ]
    if len(hashes) != 1 + int(identity["audio_sha256"] is not None) or any(len(h) != 64 for h in hashes):
        raise ValueError("Unexpected preview streams")
    return "filmkit-preview:" + digest([identity, hashes])


def validate_preview(root, spec, movie, receipt, review_key, audio_sha):
    """Verify an actual preview and return its QC findings, without granting human approval."""
    from .qc import analyze

    _pair(root, movie, receipt)
    identity = _identity(spec, review_key, audio_sha)
    if any(shot["source"] == "card" for shot in identity["shots"]):
        raise ValueError("Replace every text card with a proxy before preview review")
    if not movie.is_file() or not receipt.is_file():
        raise ValueError("Missing preview MP4 or receipt")
    expected = dict(identity, sha256=fingerprint(movie))
    if digest(json.loads(receipt.read_text(encoding="utf-8"))) != digest(expected):
        raise ValueError("Preview receipt does not match this edit, audio or MP4")
    # analyze includes verify_video, actual stream count, cadence and full decode checks.
    report = analyze(movie, dict(spec, audio=audio_sha, mix=None), preview=True)
    if not report["technical_ok"] or report["sha256"] != expected["sha256"]:
        raise ValueError("Preview failed technical QC or changed during review")
    info = probe(movie, "-show_format", "-show_streams")
    tags = info["format"].get("tags", {})
    streams = info["streams"]
    duration = float(info["format"].get("duration", -1))
    codecs = ["h264"] + (["aac"] if audio_sha is not None else [])
    if (
        [s["codec_name"] for s in streams] != codecs
        or streams[0]["pix_fmt"] != "yuv420p"
        or abs(float(streams[0].get("start_time", -1))) > 0.001
        or abs(duration * identity["fps"] - identity["frames"]) > 1
        or any(streams[0][k] != identity[k] for k in ("width", "height"))
        or tags.get("comment") != "filmkit-animatic"
        or tags.get("description") != _label(movie, identity)
    ):
        raise ValueError("Expected the original labelled Film Kit preview")
    return report


def _publish(root, result, output, receipt, identity):
    record = dict(identity, sha256=fingerprint(result))
    output.hardlink_to(result)
    try:
        put(root, receipt.relative_to(root).as_posix(), record)
    except BaseException:
        # Keep a competing writer's output intact if publication lost a race.
        if not output.is_symlink() and output.exists() and output.samefile(result):
            output.unlink()
        raise


def preview(root, spec, output, *, review_key=None):
    root = root.resolve()
    if review_key is not None:
        output = root / output
    if output.exists() or output.is_symlink() or output.suffix != ".mp4":
        raise ValueError("Choose an unused .mp4 path")
    if review_key is not None:
        receipt = output.with_suffix(".preview.json")
        _pair(root, output, receipt)
        if receipt.exists() or receipt.is_symlink():
            raise ValueError("Choose an unused preview receipt path")
    fps = spec["fps"]
    width, height = _dimensions(spec)
    output_w, output_h = output_size(spec)
    total = sum(s["out"] - s["in"] for s in spec["shots"])
    audio = []
    audio_sha = None
    if spec.get("audio"):
        track = root / Path(spec["audio"]).expanduser()
        if review_key is not None:
            audio_sha = fingerprint(track)
        meta = probe(track, "-select_streams", "a:0", "-show_streams")
        if not meta["streams"] or abs(float(meta["streams"][0]["duration"]) * fps - total) > 1:
            raise ValueError("Master audio must match the edit to within one frame")
        audio = ["-i", str(track), "-map", "0:v", "-map", "1:a:0", "-c:a", "aac"]
    identity = _identity(spec, review_key, audio_sha) if review_key is not None else None
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        parts = []
        for i, shot in enumerate(spec["shots"]):
            name = shot["id"]
            a, b = shot["in"], shot["out"]
            shot, design = with_design(root, spec, shot)
            source = _source(shot)
            if source == "design":
                inputs = ["-i", str(design.resolve())]
                vf = "setpts=PTS-STARTPTS,setsar=1"
                if not (shot.get("layers") or shot.get("grade")):
                    vf += f",scale={width}:{height}"
            elif source == "proxy":
                w, h = (
                    (spec["width"], spec["height"])
                    if any(k in shot for k in ("crop", "layers", "grade"))
                    else (width, height)
                )
                path = root / Path(shot["proxy"]).expanduser()
                still = path.suffix.lower() in {".png", ".jpg", ".jpeg"}
                inputs = (["-loop", "1", "-framerate", str(fps)] if still else []) + ["-i", str(path)]
                vf = (
                    f"fps={fps},trim=start_frame={0 if still else a},setpts=PTS-STARTPTS,"
                    f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                    f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1"
                )
            elif source == "plate":
                path = root / Path(shot["plate"]).expanduser()
                verify_plate(path, spec, shot)
                inputs = ["-framerate", str(fps), "-start_number", str(a), "-i", str(path / "%06d.png")]
                vf = "setpts=PTS-STARTPTS,setsar=1"
                if not (shot.get("layers") or shot.get("grade") or "crop" in shot):
                    vf += f",scale={width}:{height}"
            else:
                # Text cards are already in delivery coordinates, unlike full-frame proxies.
                shot = {k: v for k, v in shot.items() if k != "crop"}
                inputs = ["-f", "lavfi", "-i", f"color=c=0x182734:s={width}x{height}:r={fps}"]
                (work / "beat.txt").write_text(name + "\n" + shot["beat"])
                vf = (
                    "drawtext=textfile=beat.txt:expansion=none:fontcolor=white:"
                    "fontsize=22:line_spacing=9:x=24:y=h/2"
                )
            part = f"{i}.mp4"
            label = "drawtext=text=ANIMATIC:x=w-tw-14:y=12:fontsize=13:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=4"
            filters = ["-vf", vf + "," + label]
            if shot.get("layers") or shot.get("grade") or "crop" in shot:
                from .layers import compose

                base = vf if "crop" in shot else vf + f",scale={output_w}:{output_h}"
                filters = compose(
                    root.resolve(), spec, shot, base, f"scale={width}:{height},setsar=1," + label
                )
            subprocess.run(
                FFMPEG
                + inputs
                + filters
                + [
                    "-frames:v",
                    str(b - a),
                    "-an",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    part,
                ],
                check=True,
                cwd=work,
            )
            parts.append(f"file '{part}'")
        (work / "parts.txt").write_text("\n".join(parts))
        result = work / "preview.mp4"
        subprocess.run(
            FFMPEG
            + ["-f", "concat", "-i", str(work / "parts.txt")]
            + audio
            + ["-c:v", "copy", "-metadata", "comment=filmkit-animatic", str(result)],
            check=True,
        )
        if identity is not None:
            if audio_sha is not None and fingerprint(track) != audio_sha:
                raise ValueError("Audio changed while making the preview")
            labelled = work / "labelled.mp4"
            source = ["-i", result, "-map", "0", "-c", "copy"]
            description = "description=" + _label(result, identity)
            subprocess.run([*FFMPEG, *source, "-metadata", description, labelled], check=True)
            result = labelled
        verify_video(result, spec, final=False)
        if identity is None:
            output.hardlink_to(result)
        else:
            _publish(root, result, output, receipt, identity)
