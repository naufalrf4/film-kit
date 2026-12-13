"""Resolve shot-relative audio events to stereo 48 kHz sample boundaries."""

import json
import math
import re
from pathlib import Path

from .media import probe
from .plan import fingerprint

RATE = 48000
BUSES = ("vo", "sfx", "ambience", "music")


def step_ms(path):
    """Count whole milliseconds in a trimmed mono PCM take, including calibrated float32 WAV."""
    meta = probe(
        path.expanduser().resolve(strict=True),
        "-select_streams",
        "a:0",
        "-show_entries",
        "format=format_name:stream=codec_name,channels,sample_rate,time_base,duration_ts",
    )
    stream = next(iter(meta.get("streams", [])), {})
    frames = stream.get("duration_ts")
    if (
        meta.get("format", {}).get("format_name") != "wav"
        or stream.get("codec_name") not in {"pcm_u8", "pcm_s16le", "pcm_s24le", "pcm_s32le", "pcm_f32le"}
        or stream.get("channels") != 1
        or stream.get("sample_rate") != str(RATE)
        or stream.get("time_base") != f"1/{RATE}"
        or type(frames) is not int
        or frames <= 0
    ):
        raise ValueError(f"Use trimmed mono PCM 48 kHz steps: {path.name}")
    return frames * 1000 // RATE


def number(value, low, high):
    if type(value) not in (float, int) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Expected number within [{low}, {high}], got {value}")
    return value


def resolve(root, spec):
    if spec.get("audio"):
        raise ValueError("Choose mix or audio, not both")
    config = json.loads((root / spec["mix"]).read_text())
    if not config["cues"] or set(config) - {"cues", "duck", "gain_db"}:
        raise ValueError("Expected cues and optional duck, gain_db")
    offsets = {}
    frames = 0
    for shot in spec["shots"]:
        offsets[shot["id"]] = frames
        frames += shot["out"] - shot["in"]
    fps = spec["fps"]
    total = round(frames * RATE / fps)
    assets, cues = {}, []
    ids = set()
    for cue in config["cues"]:
        if "id" in cue:
            name = cue["id"]
            if (
                not isinstance(name, str)
                or not re.fullmatch("[a-z][a-z0-9]*(-[a-z0-9]+)*", name)
                or name in ids
            ):
                raise ValueError("Expected unique cue IDs in kebab-case")
            ids.add(name)
        if set(cue) - {
            "id",
            "bus",
            "file",
            "frame",
            "shot",
            "gain_db",
            "trim_ms",
            "length_ms",
            "offset_ms",
            "fade_in_ms",
            "fade_out_ms",
            "pan",
        }:
            raise ValueError(f"Unknown cue field in {cue}")
        if cue["bus"] not in BUSES or type(cue["frame"]) is not int:
            raise ValueError("Expected known bus and integer frame")
        frame = cue["frame"] + (offsets[cue["shot"]] if "shot" in cue else 0)
        start = round(frame * RATE / fps) + round(number(cue.get("offset_ms", 0), -60000, 60000) * 48)
        path = (root / Path(cue["file"]).expanduser()).resolve(strict=True)
        if path not in assets:
            streams = probe(path, "-select_streams", "a:0", "-show_streams")["streams"]
            if not streams:
                raise ValueError(f"No audio in {path}")
            assets[path] = fingerprint(path), round(float(streams[0]["duration"]) * RATE)
        sha, samples = assets[path]

        def ms(key):
            return round(number(cue.get(key, 0), 0, 86400000) * 48)

        trim = ms("trim_ms")
        length = ms("length_ms") if "length_ms" in cue else samples - trim
        attack, release = ms("fade_in_ms"), ms("fade_out_ms")
        if (
            start < 0
            or length <= 0
            or start + length > total
            or trim + length > samples
            or attack + release > length
        ):
            raise ValueError(f"Cue exceeds edit, source or fade limits: {path.name} at {frame}")
        cues.append(
            dict(
                bus=cue["bus"],
                path=str(path),
                sha=sha,
                start=start,
                trim=trim,
                length=length,
                attack=attack,
                release=release,
                gain=number(cue.get("gain_db", 0), -100, 24),
            )
        )
        pan = number(cue.get("pan", 0), -1, 1)
        if pan:
            cues[-1]["pan"] = pan
    duck = config.get("duck", True)
    if type(duck) is not bool:
        raise ValueError("duck must be boolean")
    return dict(samples=total, cues=cues, duck=duck, gain=number(config.get("gain_db", 0), -100, 12))


def named_cues(root, spec, timeline=None):
    """Join IDs for editorial use, keeping the rendered audio cache independent of labels."""
    raw = json.loads((root / spec["mix"]).read_text())["cues"]
    if timeline is None:
        timeline = resolve(root, spec)
    return [
        dict(row, id=cue.get("id"), shot=cue.get("shot"))
        for cue, row in zip(raw, timeline["cues"], strict=True)
    ]
