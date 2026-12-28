"""Composite the 48-frame location study. Verify frame receipts before encoding."""

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from filmkit.farm.bundle import verify
from filmkit.temporal import scan

parser = argparse.ArgumentParser()
parser.add_argument("frames", type=Path)
parser.add_argument("audio", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
verify(args.frames, 0, 48)
grade = (
    "format=gbrp,split[base][high];[high]lutrgb=r='max(val-180,0)':"
    "g='max(val-180,0)':b='max(val-180,0)',gblur=sigma=8[halo];"
    "[base][halo]blend=all_mode=addition:all_opacity=0.23,"
    "scale=out_color_matrix=bt709,format=yuv420p,"
    "eq=contrast=1.055:saturation=1.07,"
    "drawtext=text='© OpenStreetMap contributors   ·   openstreetmap.org/copyright':"
    "x=15:y=h-25:fontsize=11:fontcolor=white:shadowcolor=black:shadowx=1:shadowy=1"
)
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-framerate",
        "24",
        "-start_number",
        "0",
        "-i",
        args.frames / "%06d.png",
        "-i",
        args.audio,
        "-filter_complex",
        grade + "[video]",
        "-map",
        "[video]",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-crf",
        "14",
        "-preset",
        "medium",
        "-colorspace",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-movflags",
        "+faststart",
        args.output,
    ],
    check=True,
)
report = scan(args.output)
print(report)
if report["frames"] != 48 or report["possible_freezes"] or report["exposure_jumps"]:
    raise SystemExit("Manual inspection required")
