"""Read-only technical comparison of local takes and encoded masters."""

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

from modules.providers.earshot import listener

from .media import av_offsets, probe


def _graph(stereo):
    direct = (
        "[0:a:0]asetpts=N/SR/TB,silencedetect=noise=-50dB:d=0.05,"
        "astats@direct=measure_perchannel=none:"
        "measure_overall=RMS_level+Number_of_samples+Peak_level,"
    )
    if stereo:
        direct += (
            "asplit=2[base][mono];[mono]pan=mono|c0=0.5*c0+0.5*c1,"
            "astats@folded=measure_perchannel=none:measure_overall=RMS_level,anullsink;[base]"
        )
    # Keep the native sample count upstream of loudnorm's 192 kHz true-peak analysis.
    return direct + "aresample=192000,loudnorm=print_format=json[out]"


def _number(value):
    result = float(value)
    return result if math.isfinite(result) else None


def _metric(log, label, field):
    parts = re.findall(rf"^\[astats@{label} [^\]]*\] {field}: (\S+)", log, re.MULTILINE)
    if not parts:
        raise ValueError(f"Missing FFmpeg metric {label}/{field}")
    return _number(parts[-1])


def _silence(log, duration):
    gaps = []
    for end, length in re.findall(r"silence_end: ([\d.e+-]+) \| silence_duration: ([\d.e+-]+)", log):
        gaps.append([max(0, round(float(end) - float(length), 4)), round(float(end), 4)])
    lead = gaps[0][1] if gaps and gaps[0][0] == 0 else 0
    tail = duration - gaps[-1][0] if gaps and abs(gaps[-1][1] - duration) < 0.001 else 0
    longest = sorted(gaps, key=lambda span: span[0] - span[1])[:5]
    return dict(
        count=len(gaps),
        leading=lead,
        trailing=round(tail, 4),
        total=round(sum(b - a for a, b in gaps), 4),
        longest=longest,
    )


def measure(path):
    path = path.expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("Choose a local audio or video file")
    streams = probe(
        path,
        "-protocol_whitelist",
        "file",
        "-show_entries",
        "stream=codec_type,channels,sample_rate,duration,start_time:stream_disposition=attached_pic",
    )["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    video = next(
        (
            s
            for s in streams
            if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if not audio or audio["channels"] not in (1, 2):
        raise ValueError(f"Expected a mono or stereo audio track in {path.name}")
    stereo = audio["channels"] == 2
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-xerror",
        "-v",
        "info",
        "-protocol_whitelist",
        "file",
        "-i",
        path,
        "-filter_complex",
        _graph(stereo),
        "-map",
        "[out]",
        "-f",
        "null",
        "-",
    ]
    log = subprocess.run(cmd, capture_output=True, text=True, errors="replace", check=True).stderr
    stats = re.findall(r'\{\s*"input_i"\s*:[^{}]+\}', log)
    if not stats:
        raise ValueError(f"No loudness report for {path.name}")
    loudness = json.loads(stats[-1])
    rate = int(audio["sample_rate"])
    duration = _metric(log, "direct", "Number of samples") / rate
    if duration <= 0:
        raise ValueError("No decoded audio samples")
    rms = _metric(log, "direct", "RMS level dB")
    mono = _metric(log, "folded", "RMS level dB") if stereo else rms
    loss = None if mono is None or rms is None else round(rms - mono, 2)
    data = dict(
        path=str(path),
        channels=audio["channels"],
        sample_rate=rate,
        seconds=round(duration, 5),
        lufs=_number(loudness["input_i"]),
        true_peak_db=_number(loudness["input_tp"]),
        sample_peak_db=_metric(log, "direct", "Peak level dB"),
        mono_loss_db=loss,
        silence=_silence(log, duration),
    )
    if video and "duration" in video:
        offset, end = av_offsets(
            video, audio, float(video["duration"]), float(audio.get("duration", duration))
        )
        data["av_offset_ms"] = dict(start=round(offset * 1000, 2), end=round(end * 1000, 2))
    return data


def _issues(row, seconds, target_lufs, peak_db):
    flags = []
    peak = row["true_peak_db"]
    if peak is None:
        flags.append("no_signal")
    elif peak >= 0:
        flags.append("clip_risk")
    elif peak > peak_db:
        flags.append("peak_limit")
    if peak is not None and row["mono_loss_db"] is None:
        flags.append("mono_cancellation")
    elif row["mono_loss_db"] is not None and row["mono_loss_db"] > 6:
        flags.append("mono_loss")
    if seconds is not None and abs(round(row["seconds"] - seconds, 5)) > 0.05:
        flags.append("duration")
    if any(abs(ms) > 50 for ms in row.get("av_offset_ms", {}).values()):
        flags.append("av_timing")
    if target_lufs is not None:
        if row["lufs"] is None:
            flags.append("loudness_unavailable")
        elif abs(row["lufs"] - target_lufs) > 1:
            flags.append("loudness")
    return flags


def _semantic(query, paths):
    # Earshot accepts globs. Restrict this call to the explicit, measured files.
    if not query.strip() or any(re.search(r"[?*\[]", p) for p in paths):
        raise ValueError("Use a nonempty query and literal file paths")
    tool, env = listener()
    try:
        result = subprocess.run(
            [tool, "rank", "--json", "--top", "5", "--", query, *paths],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        rows = json.loads(result.stdout)["results"]
        matches = [{k: r[k] for k in ("path", "z", "verdict")} for r in rows]
    except subprocess.CalledProcessError as exc:
        if "listen extra" in (exc.stderr or ""):
            return dict(available=False, reason="Earshot listen extra missing")
        return dict(available=False, reason="Check Earshot offline model cache and audio inputs")
    except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError):
        return dict(available=False, reason="Check Earshot CLI and JSON output")
    return dict(available=True, matches=matches)


def compare(kind, paths, *, seconds=None, target_lufs=None, peak_db=-1, match=None):
    if not paths or kind not in ("master", "vo", "sfx"):
        raise ValueError("Supply at least one master, VO or SFX file")
    if match is not None and kind != "sfx":
        raise ValueError("Use --match only for SFX")
    if (
        seconds is not None
        and not 0 < seconds < math.inf
        or target_lufs is not None
        and not -70 <= target_lufs <= 0
        or not -120 <= peak_db <= 0
    ):
        raise ValueError("Check duration, target loudness and peak limit")
    rows = [measure(path) for path in paths]
    for row in rows:
        row["flags"] = _issues(row, seconds, target_lufs, peak_db)

    def priority(row):
        severe = {"no_signal", "mono_cancellation", "clip_risk"}.intersection(row["flags"])
        time_error = abs(row["seconds"] - seconds) if seconds is not None else 0
        level_error = 0
        if target_lufs is not None:
            level_error = abs(row["lufs"] - target_lufs) if row["lufs"] is not None else math.inf
        return bool(severe), len(row["flags"]), time_error, level_error

    report = dict(kind=kind, ranking=sorted(rows, key=priority))
    if match is not None:
        report["semantic"] = _semantic(match, [row["path"] for row in rows])
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kind", choices=("vo", "sfx", "master"))
    cli.add_argument("paths", nargs="+", type=Path)
    cli.add_argument("--seconds", type=float, help="Expected decoded length, 50 ms tolerance")
    cli.add_argument("--target-lufs", type=float, help="Optional target with 1 LU tolerance")
    cli.add_argument("--peak-db", type=float, default=-1, help="True peak ceiling in dBTP")
    cli.add_argument("--match", help="Offline Earshot SFX query, cached model required")
    cli.add_argument("--strict", action="store_true", help="Exit 1 when any file has technical flags")
    args = cli.parse_args()
    try:
        report = compare(
            args.kind,
            args.paths,
            seconds=args.seconds,
            target_lufs=args.target_lufs,
            peak_db=args.peak_db,
            match=args.match,
        )
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, allow_nan=False, ensure_ascii=False))
    raise SystemExit(int(args.strict and any(r["flags"] for r in report["ranking"])))
