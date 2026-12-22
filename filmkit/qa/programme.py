"""Screen for shifted programme content independently of the container timestamps and lip rig."""

import math
import subprocess
import sys
import tempfile
from array import array
from operator import mul

from .media import av_offsets, probe, verify_video
from .plan import fingerprint
from .qc import timebase

# Local diagnostic settings for a voice-led cut, deliberately below mastering bandwidth.
RATE = 4000
WINDOW_SECONDS = 2


def _decode(path, stream, duration):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:a:0",
        "-t",
        str(duration + 1),
        "-ac",
        "2",
        "-ar",
        str(RATE),
        "-f",
        "s16le",
        "-",
    ]
    subprocess.run(cmd, check=True, stdout=stream)
    stream.seek(0)


def _samples(stream, count):
    data = array("h")
    data.frombytes(stream.read(4 * count))
    if len(data) != 2 * count:
        raise ValueError("Audio ended before the last edit window")
    if sys.byteorder != "little":
        data.byteswap()
    return data[::2], data[1::2]


def _signal(data):
    mean = sum(data) / len(data)
    values = [x - mean for x in data]
    energy = sum(map(mul, values, values))
    if energy < len(data) * 100:  # About -70 dBFS. Silence cannot establish an offset.
        return None, 0.0
    return values, math.sqrt(energy)


def correlation(reference, encoded, fps):
    """Normalised linear cross-correlation with zero extension. Positive delay means a late encode."""
    a, left = _signal(reference)
    b, right = _signal(encoded)
    if not left or not right:
        return dict(status="no_signal" if not left and not right else "one_silent", delay_ms=None)
    limit = min(round(2 * RATE / fps), len(a) // 3, RATE // 4)
    if limit < 1:
        return dict(status="too_short", delay_ms=None)

    def score(lag):
        x, y = (a, b) if lag >= 0 else (b, a)
        return sum(map(mul, x, y[abs(lag) :])) / (left * right)

    values = {i: score(i) for i in range(-limit, limit + 1)}
    best = max(values, key=values.get)
    peak = values[best]
    runner_up = max((v for i, v in values.items() if abs(i - best) >= 4), default=-1)
    if peak < 0.8:
        status = "low_match"
    elif peak - runner_up < 0.025 or abs(best) == limit:
        status = "ambiguous"
    elif abs(best) > 4:
        status = "shift"
    else:
        status = "near_zero"
    return dict(
        status=status,
        delay_ms=round(best * 1000 / RATE, 3) if status in ("shift", "near_zero") else None,
        zero=round(values[0], 6),
        peak=round(peak, 6),
        search_ms=round(limit * 1000 / RATE, 3),
    )


def _questions(rows, offset):
    """The measurement cannot say which syllable, actor or intentional pause is correct."""
    for row in rows:
        code = row["status"]
        if code in ("near_zero", "no_signal"):
            continue
        at = row["frame"]
        yield dict(
            frame=at,
            stop=row["stop"],
            severity="MEDIUM",
            code=code,
            evidence=f"{row['shot']} f{at} ch{row['channel']}",
            cause=f"Measured delay {row['delay_ms']} ms"
            if code == "shift"
            else "One input lacks energy"
            if code == "one_silent"
            else "No reliable match in the search window",
            impact="Speech or a timed transient may no longer match the picture",
            recommendation="Listen to both versions and inspect the onset against adjacent frames",
        )
    if abs(offset) > 0.001:
        yield dict(
            frame=0,
            stop=1,
            severity="MEDIUM",
            code="stream_start",
            evidence="video and audio PTS",
            cause=f"Audio starts {offset * 1000:.3f} ms from video",
            impact="Decoded waveforms can agree while playback starts at different times",
            recommendation="Check stream offsets and the first visible impact in the target player",
        )


def compare_programme(video, reference, spec):
    """Check a full-length listening copy against an actual candidate. No approvals are created."""
    if video.samefile(reference) or reference.suffix.lower() != ".wav":
        raise ValueError("Use a separate, full-length WAV listening copy")
    fps = spec["fps"]
    frames = sum(s["out"] - s["in"] for s in spec["shots"])
    duration = frames / fps

    def sources():
        return dict(video=fingerprint(video), reference=fingerprint(reference))

    hashes = sources()
    verify_video(video, dict(spec, audio=str(reference)), True)
    stream = probe(video, "-show_streams")["streams"]
    pic = next(s for s in stream if s["codec_type"] == "video")
    sound = [s for s in stream if s["codec_type"] == "audio"]
    ref = probe(reference, "-show_streams")["streams"]
    if (
        len(sound) != 1
        or len(ref) != 1
        or ref[0]["codec_type"] != "audio"
        or not ref[0]["codec_name"].startswith("pcm_")
        or any(s.get("channels") not in (1, 2) for s in [sound[0], ref[0]])
    ):
        raise ValueError("Expected a single mono or stereo programme and PCM WAV")
    if abs(float(ref[0]["duration"]) - duration) > 1 / int(ref[0]["sample_rate"]) + 1e-6:
        raise ValueError("Reference audio must span the exact edit from frame zero")
    offset, end = av_offsets(pic, sound[0], duration, float(sound[0]["duration"]))
    rows = []
    first = 0
    with tempfile.TemporaryFile() as wav, tempfile.TemporaryFile() as clip:
        _decode(reference, wav, duration)
        _decode(video, clip, duration)
        for shot in spec["shots"]:
            stop = first + shot["out"] - shot["in"]
            while first < stop:
                last = min(first + fps * WINDOW_SECONDS, stop)
                count = round(last * RATE / fps) - round(first * RATE / fps)
                if count < 1:
                    raise ValueError("An edit window is too short for audio comparison")
                a, b = _samples(wav, count), _samples(clip, count)
                for channel, (x, y) in enumerate(zip(a, b), 1):
                    row = correlation(x, y, fps)
                    rows.append(dict(shot=shot["id"], frame=first, stop=last, channel=channel, **row))
                first = last
    if hashes != sources():
        raise ValueError("Audio or candidate changed while being checked")
    return dict(
        version=1,
        **hashes,
        timebase=timebase(spec),
        analysis_hz=RATE,
        fps=fps,
        container_offset_ms=dict(start=round(offset * 1000, 3), end=round(end * 1000, 3)),
        windows=rows,
        findings=list(_questions(rows, offset)),
        artistic="HUMAN_REVIEW_REQUIRED",
    )
