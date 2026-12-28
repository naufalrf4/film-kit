"""Label the three-location diagnostic reel and include map attribution."""

import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("video", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
filters = [
    "drawbox=x=0:y=0:w=iw:h=76:color=0x0a1823@0.87:t=fill",
    "drawbox=x=0:y=ih-38:w=iw:h=38:color=0x0a1823@0.87:t=fill",
]
for i, (city, place) in enumerate(
    [("JAKARTA", "Bundaran HI"), ("JAKARTA", "Plaza Blok M"), ("SURAKARTA", "Pura Mangkunegaran")]
):
    cue = f"enable='between(n,{24 * i},{24 * i + 23})'"
    filters.extend(
        [
            f"drawtext=text='0{i + 1}   /   {city}':fontcolor=0xa0dada:fontsize=11:x=20:y=15:{cue}",
            f"drawtext=text='{place}':fontcolor=white:fontsize=23:x=19:y=34:{cue}",
        ]
    )
filters += [
    "drawtext=text='© OpenStreetMap contributors':fontcolor=white:fontsize=11:x=20:y=h-32",
    "drawtext=text='openstreetmap.org/copyright':fontcolor=white:fontsize=10:x=20:y=h-17",
]
subprocess.run(
    [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-i",
        args.video,
        "-vf",
        ",".join(filters),
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        args.output,
    ],
    check=True,
)
