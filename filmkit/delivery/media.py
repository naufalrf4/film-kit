"""Inspect local media and verify the edit against decoded stream metadata."""

import json
import subprocess
from fractions import Fraction

from .plan import output_size
from .specification import AUDIO, VIDEO, delivery, verify_stream


def probe(path, *args):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", *args, "-of", "json", str(path)]))


def check_geometry(stream):
    if stream.get("sample_aspect_ratio") not in (None, "N/A", "0:1", "1:1") or any(
        item.get("rotation", 0) % 360 for item in stream.get("side_data_list", [])
    ):
        raise ValueError("Normalize rotation and pixel aspect before pixel comparisons")


def crop_filter(rect, width, height):
    if rect is None:
        return ""
    x, y, w, h = rect
    if (
        any(type(n) is not int for n in rect)
        or min(x, y) < 0
        or min(w, h) < 1
        or x + w > width
        or y + h > height
    ):
        raise ValueError("Invalid ROI, expected X Y W H within the image")
    return f",crop={w}:{h}:{x}:{y}:exact=1"


def frame_rate(stream):
    try:
        return Fraction(stream["avg_frame_rate"])
    except ZeroDivisionError as exc:
        raise ValueError("Video frame rate is undefined") from exc


def video_format(path):
    streams = probe(path, "-select_streams", "v:0", "-show_streams", "-count_frames")["streams"]
    if not streams:
        raise ValueError("Expected a picture or video")
    stream = streams[0]
    check_geometry(stream)
    count = int(stream["nb_read_frames"])
    fps = frame_rate(stream) if count > 1 else None
    return count, fps, stream["width"], stream["height"]


def av_offsets(video, audio, video_seconds, audio_seconds):
    start = float(audio.get("start_time", 0)) - float(video.get("start_time", 0))
    return start, start + audio_seconds - video_seconds


def check_cadence(video, decoded, fps):
    tick = float(Fraction(video["time_base"]))
    # Encoders and muxers can round frame times to container ticks or milliseconds.
    tolerance = max(tick, 0.001)
    first = previous = None
    index = 0
    for frame in decoded:
        if frame["stream_index"] != video["index"]:
            continue
        timestamp = frame.get("best_effort_timestamp")
        if timestamp is None or (previous is not None and timestamp <= previous):
            raise ValueError(f"Missing or non-increasing frame timestamp at {index}")
        if first is None:
            first = timestamp
        if abs((timestamp - first) * tick - index / fps) > tolerance:
            raise ValueError(f"Video cadence differs from edit at frame {index}")
        previous = timestamp
        index += 1
    if index != int(video["nb_read_frames"]):
        raise ValueError("Missing frame timestamps")


def timing(path):
    return probe(
        path,
        "-count_frames",
        "-show_streams",
        "-show_format",
        "-show_frames",
        "-show_entries",
        "frame=stream_index,best_effort_timestamp:frame_side_data=",
    )


def verify_video(path, spec, final):
    meta = timing(path)
    if final and meta["format"].get("tags", {}).get("comment") == "filmkit-animatic":
        raise ValueError("Animatic cannot serve as delivery")
    streams = meta["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    frames = sum(s["out"] - s["in"] for s in spec["shots"])
    if not video or int(video["nb_read_frames"]) != frames:
        raise ValueError("Video frame count differs from edit")
    check_geometry(video)
    width, height = output_size(spec)
    if final and (video["width"], video["height"]) != (width, height):
        raise ValueError("Delivery resolution mismatch")
    # A proxy height can round to the nearest even pixel.
    if not final and abs(video["height"] * width - video["width"] * height) > width:
        raise ValueError("Animatic aspect differs from edit")
    if abs(frame_rate(video) - spec["fps"]) > 0.01:
        raise ValueError("Video fps mismatch")
    check_cadence(video, meta["frames"], spec["fps"])
    if final and delivery(spec):
        verify_stream(video, VIDEO)
        if audio:
            verify_stream(audio, AUDIO)
        if len(streams) != 1 + int(bool(spec.get("mix") or spec.get("audio"))):
            raise ValueError("Unexpected stream count in delivery")
    if spec.get("mix") or spec.get("audio"):
        if not audio or abs(float(audio["duration"]) * spec["fps"] - frames) > 1:
            raise ValueError("Audio missing or duration mismatch")
        offsets = av_offsets(video, audio, frames / spec["fps"], float(audio["duration"]))
        if any(abs(offset) * spec["fps"] > 1 for offset in offsets):
            raise ValueError("Audio offset exceeds one frame at start or end")
