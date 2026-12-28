"""Prepare the three-shot local test edit from packed scenes and calibrated sound beds."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SHOTS = (
    ("product", "Siar", 72, "The radio needle scans for a signal.", None),
    ("hi", "Bundaran-HI", 48, "Footsteps cut through the traffic.", ("Jakarta", "Bundaran HI")),
    (
        "solo",
        "Pendhapa-Ageng",
        48,
        "Rustling leaves replace the sound of the street.",
        ("Solo", "Pendhapa Ageng"),
    ),
)


def graphic(fonts, path, size, lines):
    filters = [f"color=c=black@0:s={size},format=rgba"]
    for face, pt, y, phrase in lines:
        filters.append(
            f"drawtext=fontfile={face}.ttf:fontsize={pt}:text='{phrase}':"
            f"fontcolor=0xfff6e4:x=5:y={y}:shadowx=1:shadowy=2:shadowcolor=black@0.85:"
            "borderw=1:bordercolor=black@0.4"
        )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-n", "-f", "lavfi", "-i", ",".join(filters), "-frames:v", "1", path],
        cwd=fonts,
        check=True,
    )


def audio(root, beds, shot):
    """Extract just the used spans. Incoming ambience starts before both picture cuts."""
    config = json.loads((beds / f"{shot}.json").read_text())
    for i, raw in enumerate(config["cues"]):
        item = raw.copy()
        if shot != "product" and i == 0:
            item.update(offset_ms=-330, fade_in_ms=380)
            item["trim_ms"] -= 330
            item["length_ms"] += 330
        key = f"{shot}-{i}"
        sink = root / "takes" / f"{key}.wav"
        trim = item.pop("trim_ms", 0) * 48
        length = item["length_ms"] * 48
        # Apply the independent bed calibration in floating point, keeping the per-cue fader intact.
        gain = float(config["gain_db"])
        if not -100 <= gain <= 12:
            raise ValueError("Invalid bed gain")
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-n",
                "-i",
                beds / item["file"],
                "-af",
                f"aresample=48000,atrim=start_sample={trim}:end_sample={trim + length},volume={gain}dB:precision=float",
                "-c:a",
                "pcm_f32le",
                sink,
            ],
            check=True,
        )
        item.update(file=str(sink.relative_to(root)), shot=shot)
        item.setdefault("id", key)
        yield item


def prepare(root, scenes, beds, fonts):
    kit = Path(__file__).resolve().parents[1]
    for name, title, *_ in SHOTS:
        (scenes / f"{title}.blend").resolve(strict=True)
        (beds / f"{name}.json").resolve(strict=True)
    subprocess.run([sys.executable, "-m", "filmkit", "new", "--study", root], cwd=kit, check=True)
    (root / "takes").mkdir()
    (root / "art").mkdir()
    sys.path.insert(0, str(kit))
    from filmkit.plan import read

    spec = read(root)
    spec.update(fps=24, width=1080, height=1920, shots=[], mix="mix.json")
    spec["render"].update(samples=32, threshold=0.019, persistent=True, device="OPTIX")
    graphic(
        fonts,
        root / "art/osm.png",
        "1000x48",
        [("NotoSans-Medium", 24, 5, "© OpenStreetMap contributors   ·   openstreetmap.org/copyright")],
    )
    cues = []
    graphic(
        fonts,
        root / "art/product.png",
        "954x200",
        [("NotoSerifDisplay-Bold", 104, 4, "Two cities"), ("NotoSans-Medium", 34, 138, "One frequency")],
    )
    for name, title, count, beat, place in SHOTS:
        source = os.path.relpath(scenes / f"{title}.blend", root)
        entry = {"id": name, "beat": beat, "in": 0, "out": count, "inputs": [source]}
        if place:
            art = f"art/{name}.png"
            graphic(
                fonts,
                root / art,
                "954x200",
                [("NotoSerifDisplay-Bold", 104, 4, place[0]), ("NotoSans-Medium", 34, 138, place[1])],
            )
            entry["grade"] = (
                dict(bloom=0.34, threshold=0.58, radius=12, contrast=1.055, saturation=1.085)
                if name == "hi"
                else dict(bloom=0.27, radius=19, contrast=1.02, saturation=1.06)
            )
            entry.update(
                story=dict(transition="j-cut"),
                layers=[
                    dict(id="place", file=art, at=[64, 214], to=[64, 182], fade=[6, 6]),
                    dict(id="credit", file="art/osm.png", at=[64, 1820]),
                ],
            )
        else:
            entry["render"] = dict(samples=40)
            entry["layers"] = [
                {
                    "id": "title",
                    "file": "art/product.png",
                    "in": 31,
                    "out": 72,
                    "at": [64, 214],
                    "to": [64, 182],
                    "fade": [7, 6],
                }
            ]
        spec["shots"].append(entry)
        cues.extend(audio(root, beds, name))
    for filename, data in [("film.json", spec), ("mix.json", dict(cues=cues, gain_db=-0.65))]:
        (root / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    (root / "assets/SOURCES.md").write_text(
        "# Sources\n\n© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. "
        "Record the geometry, rig and sound sources in your local benchmark notes.\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Unused project path, kebab-case")
    parser.add_argument("scenes", type=Path)
    parser.add_argument("beds", type=Path)
    parser.add_argument("--fonts", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.root.resolve(), args.scenes.resolve(), args.beds.resolve(), args.fonts)
