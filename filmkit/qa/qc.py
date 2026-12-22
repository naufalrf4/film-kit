"""Shot-aware delivery evidence. A detector can raise a question, never approve a performance."""

import argparse
import json
import subprocess
from pathlib import Path

from .listen import compare
from .media import probe, verify_video
from .plan import digest, fingerprint, read
from .specification import delivery


def timebase(spec):
    return digest(
        [
            spec["fps"],
            spec["width"],
            spec["height"],
            [(s["id"], s["in"], s["out"], s.get("crop")) for s in spec["shots"]],
            *([spec["delivery"]] if "delivery" in spec else []),
        ]
    )


def _hashes(path):
    # Check native decoded pixels separately. Small review thumbnails cannot establish an exact hold.
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-fps_mode",
            "passthrough",
            "-f",
            "framehash",
            "-hash",
            "sha256",
            "-",
        ],
        text=True,
    )
    return [line.rsplit(",", 1)[1].strip() for line in raw.splitlines() if line and not line.startswith("#")]


WIDTH, HEIGHT = 96, 54
COLS, ROWS = 12, 9
LUMA = (0.2126, 0.7152, 0.0722)


def _cells(frame):
    """Coarse screen locations, useful when a small surface flashes against a steady set."""
    if len(frame) != WIDTH * HEIGHT * 3:
        return ()  # Aggregate-only samples lack spatial information.
    dx, dy = WIDTH // COLS, HEIGHT // ROWS
    size = WIDTH * 3
    cells = []
    for y in range(0, HEIGHT, dy):
        for x in range(0, WIDTH, dx):
            start = y * size + 3 * x
            pixels = b"".join(frame[i : i + 3 * dx] for i in range(start, start + size * dy, size))
            y_mean = sum(weight * sum(pixels[k::3]) for k, weight in enumerate(LUMA)) / (dx * dy)
            cells.append((y_mean, pixels))
    return cells


def _local_flash(before, middle, after, index):
    # Require a return to the old level, and keep only the strongest region per frame.
    candidates = (
        (b - (a + c) * 0.5, i)
        for i, ((a, left), (b, _), (c, right)) in enumerate(zip(before, middle, after))
        if abs(c - a) <= 5
        and min(abs(b - a), abs(b - c)) >= 24
        # Changing numerals can have the same mean but occupy different pixels.
        and sum(abs(x - y) for x, y in zip(left, right)) <= 5 * len(left)
    )
    delta, i = max(candidates, key=lambda candidate: abs(candidate[0]), default=(0, 0))
    if delta:
        return dict(frame=index, cell=[i % COLS, i // COLS], delta=round(delta, 2))


def _frames(path):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-vf",
        f"scale={WIDTH}:{HEIGHT}:flags=area,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        size = WIDTH * HEIGHT * 3
        while data := process.stdout.read(size):
            if len(data) != size:
                raise ValueError("Truncated analysis frame")
            yield data
        if process.wait():
            raise ValueError("Frame decode failed")


def _ranges(indices):
    first = prior = None
    for i in indices:
        if prior is None or i != prior + 1:
            if prior is not None:
                yield first, prior
            first = i
        prior = i
    if prior is not None:
        yield first, prior


def picture(spec, frames, hashes):
    """Always break temporal comparisons on known cuts. Thresholds are review hints in display RGB."""
    stream = iter(frames)
    offset = 0
    results = []
    for shot in spec["shots"]:
        total = shot["out"] - shot["in"]
        previous = prior_rgb = None
        exact, subtle, exposure, shift, flashes = [], [], [], [], []
        brightness, local = [], []
        older = prior = ()
        for n in range(offset, offset + total):
            current = next(stream, None)
            if current is None or n >= len(hashes):
                raise ValueError(f"Missing frame {n}")
            rgb = [sum(current[k::3]) * 3 / len(current) for k in range(3)]
            y = sum(a * b for a, b in zip(rgb, LUMA))
            brightness.append(y)
            cells = _cells(current)
            if previous is not None:
                if hashes[n] == hashes[n - 1]:
                    exact.append(n)
                elif sum(abs(x - y) for x, y in zip(previous, current)) / len(current) < 0.12:
                    subtle.append(n)
                delta = y - brightness[-2]
                if abs(delta) > 18:
                    exposure.append(n)
                if max(abs(x - z - delta) for x, z in zip(rgb, prior_rgb)) > 13:
                    shift.append(n)
                if (
                    len(brightness) >= 3
                    and abs(delta) > 6
                    and delta * (brightness[-2] - brightness[-3]) < 0
                    and abs(y - brightness[-3]) < 3
                ):
                    flashes.append(n - 1)
                elif older and (peak := _local_flash(older, prior, cells, n - 1)):
                    local.append(peak)
            older, prior = prior, cells
            previous, prior_rgb = current, rgb
        results.append(
            dict(
                shot=shot["id"],
                first=offset,
                stop=offset + total,
                luma=[round(min(brightness), 2), round(max(brightness), 2)],
                still=list(_ranges(exact)),
                subtle=list(_ranges(subtle)),
                exposure=list(_ranges(exposure)),
                color_shift=list(_ranges(shift)),
                flicker=list(_ranges(flashes)),
                local_flash=local,
            )
        )
        offset += total
    if next(stream, None) is not None or offset != len(hashes):
        raise ValueError("Analysis length differs from edit")
    return results


QUESTIONS = {
    "still": (
        "Decoded frames repeat",
        "A hold or missing motion may affect pacing",
        "Compare the keyed pose and source frames before changing a hold",
    ),
    "exposure": (
        "Mean display luma changes inside a shot",
        "Attention may jump",
        "Compare practical lights, view transform and camera move",
    ),
    "color_shift": (
        "Chromatic balance changes inside a shot",
        "Continuity may drift",
        "Compare the same neutral surface and the motivated light source",
    ),
    "flicker": (
        "Brightness reverses within two frames",
        "Specular, denoising or simulation may flicker",
        "Play the surrounding clip and compare the undenoised source",
    ),
}


def analyze(path, spec, *, preview=False):
    identity = fingerprint(path)
    report = dict(
        version=1,
        sha256=identity,
        timebase=timebase(spec),
        preview=preview,
        technical_ok=False,
        artistic="HUMAN_REVIEW_REQUIRED",
        shots=[],
        findings=[],
    )

    def finding(layer, code, frame, stop, severity, cause, impact, recommendation):
        report["findings"].append(
            dict(
                layer=layer,
                code=code,
                frame=frame,
                stop=stop,
                severity=severity,
                evidence=f"{path.name} f{frame}",
                cause=cause,
                impact=impact,
                recommendation=recommendation,
            )
        )

    try:
        verify_video(path, spec, not preview)
        streams = probe(path, "-show_streams")["streams"]
        video = [s for s in streams if s["codec_type"] == "video"]
        audio = [s for s in streams if s["codec_type"] == "audio"]
        if len(video) != 1 or len(audio) != int(bool(spec.get("mix") or spec.get("audio"))):
            raise ValueError("Unexpected stream count. Check the selected edition and audio source")
        report["video"] = {
            k: video[0].get(k)
            for k in (
                "width",
                "height",
                "codec_name",
                "avg_frame_rate",
                "pix_fmt",
                "color_space",
                "color_range",
                "color_transfer",
                "color_primaries",
            )
        }
        if audio:
            profile = {} if preview else delivery(spec)
            row = compare(
                "master", [path], target_lufs=profile.get("target_lufs"), peak_db=profile.get("peak_db", -1)
            )["ranking"][0]
            row.pop("path")
            report["audio"] = row
            for issue in row["flags"]:
                finding(
                    "technical",
                    issue,
                    0,
                    None,
                    "HIGH"
                    if issue
                    in {
                        "clip_risk",
                        "mono_cancellation",
                        "no_signal",
                        "av_timing",
                        "loudness",
                        "loudness_unavailable",
                    }
                    or (issue == "peak_limit" and "peak_db" in profile)
                    else "MEDIUM",
                    "Measured audio outlier in full programme",
                    "Intelligibility or delivery risk",
                    "Check the matching stem, timing and delivery specification",
                )
        report["shots"] = picture(spec, _frames(path), _hashes(path))
        for shot in report["shots"]:
            for peak in shot["local_flash"]:
                col, row = peak["cell"]
                finding(
                    "visual",
                    "local_flash",
                    peak["frame"],
                    peak["frame"] + 1,
                    "MEDIUM",
                    f"Display luma briefly changes by {peak['delta']:+.1f} in column {col + 1}/{COLS}, row {row + 1}/{ROWS} from top left",
                    "A small highlight, moving detail or broken shader may draw attention",
                    "Step through three frames at native size and compare material, light and animation",
                )
            for code, detail in QUESTIONS.items():
                for a, b in shot[code]:
                    finding("visual", code, a, b + 1, "MEDIUM", *detail)
        if identity != fingerprint(path):
            raise ValueError("Video changed during analysis")
    except (ValueError, OSError, subprocess.SubprocessError, KeyError) as exc:
        finding(
            "technical",
            "integrity",
            0,
            None,
            "CRITICAL",
            str(exc),
            "The edit could not be verified",
            "Restore the source, check layout and rerun the affected range",
        )
    report["technical_ok"] = not any(f["severity"] in {"CRITICAL", "HIGH"} for f in report["findings"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--cut")
    args = parser.parse_args()
    if args.report.exists() or args.report.is_symlink():
        parser.error("Use an unused report path")
    result = analyze(args.video, read(Path.cwd(), args.cut), preview=args.preview)
    args.report.parent.mkdir(exist_ok=True, parents=True)
    with args.report.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)
    print(f"{len(result['shots'])} shots · {len(result['findings'])} findings · human review required")
    if not result["technical_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
