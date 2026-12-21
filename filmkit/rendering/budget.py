"""Estimate one serial worker from local receipts and the verified frames still on disk."""

import argparse
import json
import math
import re
import shutil
from pathlib import Path

from .farm.bundle import FILES, inspect, verify

RESOURCES = ("tokens", "elevenlabs_credits", "revisions", "vram_mib", "ram_mib", "wall_seconds", "disk_mib")
MIB = 1024 * 1024


def _number(value, *, integer=False):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError("Expected a nonnegative finite number")
    if integer and type(value) is not int:
        raise ValueError("Expected a whole number")
    return value


def _sample(receipts, key, shot):
    rates = []
    count = size = 0
    seconds = overhead = 0.0
    seen = set()
    for path in receipts:
        path = path.resolve(strict=True)
        if not path.is_file() or path in seen:
            raise ValueError("Provide distinct worker JSON files")
        seen.add(path)
        row = json.loads(path.read_text())
        if not isinstance(row, dict) or row.get("job") != key:
            raise ValueError("Receipt belongs to a different or stale job")
        for name in ("first", "stop", "rendered", "reused", "bytes"):
            _number(row.get(name), integer=True)
        elapsed, active = _number(row.get("elapsed")), _number(row.get("seconds"))
        first, stop, rendered = row["first"], row["stop"], row["rendered"]
        if (
            not shot["in"] <= first < stop <= shot["out"]
            or rendered + row["reused"] != stop - first
            or active > elapsed
            or bool(rendered) != bool(active)
            or bool(rendered) != bool(row["bytes"])
            or row["bytes"] < rendered
        ):
            raise ValueError("Inconsistent worker range, times or counters")
        if rendered:
            rates.append(active / rendered)
            count += rendered
            seconds += active
            size += row["bytes"]
            overhead += elapsed - active
    if not seen:
        raise ValueError("Supply a measured worker receipt")
    return dict(
        rendered=count,
        batches=len(rates),
        seconds_per_frame=seconds / count if count else None,
        bytes_per_frame=size / count if count else None,
        overhead_per_batch=overhead / len(rates) if rates else None,
        batch_rate_range=[min(rates), max(rates)] if rates else None,
    )


def _live(log, result, shot):
    """Use one running local batch. Do not treat a restarted or foreign log as contiguous."""
    confirmed = False
    rows = []
    with log.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.endswith("\n"):
                break
            if line.startswith("Frame folder "):
                location = Path(line.removeprefix("Frame folder ").rstrip())
                if confirmed or location.resolve() != result:
                    raise ValueError("Choose a fresh log from this local job")
                confirmed = True
            elif line.startswith("Frame "):
                match = re.fullmatch(r"Frame (\d+) in (\d+(?:\.\d+)?)s", line.strip())
                if not confirmed or not match:
                    raise ValueError("Invalid worker log")
                frame, seconds = int(match[1]), _number(float(match[2]))
                if not seconds or not shot["in"] <= frame < shot["out"] or rows and frame <= rows[-1][0]:
                    raise ValueError("Expected ordered, timed frames in this shot")
                rows.append((frame, seconds))
    if not rows:
        raise ValueError("No completed frames in this worker log")
    return rows[-8:]


def _progress(folder, key, shot, width, live):
    result = folder / "results" / key
    if result.is_symlink() or result.parent.is_symlink() or not result.resolve().is_relative_to(folder):
        raise ValueError("Expected results in the job directory")
    missing = invalid = 0
    batches = set()
    observed = {}
    wanted = dict(live)
    for frame in range(shot["in"], shot["out"]):
        png = result / f"{frame:06}.png"
        stamp = png.with_suffix(".sha256")
        if png.is_symlink() or stamp.is_symlink():
            raise ValueError(f"Refuse symlink for frame {frame}")
        if not png.exists() and not stamp.exists():
            missing += 1
        elif not png.is_file() or not stamp.is_file() or not png.stat().st_size:
            invalid += 1
        else:
            try:
                verify(result, frame, frame + 1)
                if frame in wanted:
                    observed[frame] = png.stat().st_size
                continue
            except (FileNotFoundError, ValueError):
                invalid += 1
        batches.add((frame - shot["in"]) // width)
    if len(observed) != len(wanted):
        raise ValueError("Live log includes unverified frames")
    total = shot["out"] - shot["in"]
    return (
        dict(
            total=total,
            verified=total - missing - invalid,
            missing=missing,
            invalid=invalid,
            remaining=missing + invalid,
        ),
        len(batches),
        sum(observed.values()),
    )


def _limits(limits, seconds, size):
    rows = {}
    forecast = {"wall_seconds": seconds, "disk_mib": size / MIB}
    for name, used, cap in limits:
        if name not in RESOURCES or name in rows:
            raise ValueError(f"Unknown or repeated budget resource {name}")
        used, cap = (float(_number(float(v) if isinstance(v, str) else v)) for v in (used, cap))
        if name in ("tokens", "revisions") and (not used.is_integer() or not cap.is_integer()):
            raise ValueError(f"Use whole counts for {name}")
        remaining = cap - used - forecast.get(name, 0)
        status = "over" if remaining < 0 else ("at_limit" if remaining == 0 else "within")
        rows[name] = dict(used=used, limit=cap, remaining=round(remaining, 3), status=status)
    return rows


def estimate(
    folder,
    receipts,
    *,
    batch_frames=None,
    setup_seconds=0,
    upload_mbps=None,
    download_mbps=None,
    limits=(),
    live_log=None,
):
    folder = folder.resolve(strict=True)
    key, _, shot = inspect(folder)
    if batch_frames is None:
        batch_frames = shot["out"] - shot["in"]
    if not _number(batch_frames, integer=True):
        raise ValueError("Expected a positive batch width")
    _number(setup_seconds)
    for rate in (upload_mbps, download_mbps):
        if rate is not None and not _number(rate):
            raise ValueError("Transfer rates must be positive")
    if receipts and live_log is not None:
        raise ValueError("Use either completed receipts or a running worker log")
    live = _live(live_log, folder / "results" / key, shot) if live_log is not None else []
    frames, batches, observed = _progress(folder, key, shot, batch_frames, live)
    if live:
        rates = [seconds for _, seconds in live]
        sample = dict(
            rendered=len(live),
            batches=1,
            source="recent_verified_frames",
            last=live[-1][0],
            seconds_per_frame=sum(rates) / len(rates),
            bytes_per_frame=observed / len(rates),
            overhead_per_batch=0,
            frame_rate_range=[min(rates), max(rates)],
        )
    else:
        sample = _sample(receipts, key, shot)
    remaining = frames["remaining"]
    if remaining and not sample["rendered"]:
        raise ValueError("Reused-only receipts cannot estimate unfinished work")
    # A stamp stores the 64 ASCII characters of a SHA-256 digest.
    size = math.ceil((sample["bytes_per_frame"] or 0) * remaining) + 64 * remaining
    bundle = sum((folder / name).stat().st_size for name in (*FILES, "job.json"))
    render = (sample["seconds_per_frame"] or 0) * remaining
    overhead = (sample["overhead_per_batch"] or 0) * batches
    setup = setup_seconds if remaining else 0
    upload = bundle * 8 / (upload_mbps * 1e6) if upload_mbps and remaining else 0
    download = size * 8 / (download_mbps * 1e6) if download_mbps else 0
    wall = setup + overhead + render + upload + download
    if not math.isfinite(wall):
        raise ValueError("Estimate outside numeric range")
    free = shutil.disk_usage(folder).free
    forecast = dict(
        batches=batches,
        batch_frames=batch_frames,
        setup_seconds=round(setup, 3),
        worker_overhead_seconds=round(overhead, 3),
        render_seconds=round(render, 3),
        upload_seconds=round(upload, 3),
        download_seconds=round(download, 3),
        wall_seconds=round(wall, 3),
        additional_bytes=size,
        free_bytes=free,
    )
    usage = _limits(limits, wall, size)
    flags = [name for name, row in usage.items() if row["status"] != "within"]
    if size > free:
        flags.append("local_disk")
    if sample["rendered"]:
        for field in ("seconds_per_frame", "bytes_per_frame", "overhead_per_batch"):
            sample[field] = round(sample[field], 3)
        rate_key = "frame_rate_range" if live else "batch_rate_range"
        sample[rate_key] = [round(rate, 3) for rate in sample[rate_key]]
    return dict(
        job=key, shot=shot["id"], frames=frames, sample=sample, forecast=forecast, limits=usage, flags=flags
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("receipts", type=Path, nargs="*")
    cli.add_argument("--live-log", type=Path, help="stderr of a single running local batch")
    cli.add_argument("--batch-frames", type=int, help="Fixed worker range width, starting at shot in")
    cli.add_argument("--setup-seconds", type=float, default=0, help="Extra one-time setup")
    cli.add_argument("--upload-mbps", type=float, help="One package upload in decimal Mbit/s")
    cli.add_argument("--download-mbps", type=float, help="New frames and checksums in decimal Mbit/s")
    cli.add_argument(
        "--limit",
        dest="limits",
        action="append",
        nargs=3,
        default=[],
        metavar=("RESOURCE", "USED", "CAP"),
        help=", ".join(RESOURCES),
    )
    cli.add_argument("--strict", action="store_true", help="Exit 1 at or above a budget limit")
    args = vars(cli.parse_args())
    strict = args.pop("strict")
    try:
        report = estimate(**args)
        print(json.dumps(report, allow_nan=False))
    except (KeyError, ValueError, TypeError, OSError, OverflowError) as exc:
        cli.error(str(exc))
    raise SystemExit(int(strict and bool(report["flags"])))
