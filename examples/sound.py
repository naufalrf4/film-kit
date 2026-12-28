"""Build local benchmark beds. No paid calls, speech, music, or uploads."""

import argparse
import json
import math
import random
import sys
import wave
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from filmkit.effects import generate
from filmkit.listen import measure
from filmkit.mix import render
from filmkit.timeline import RATE, resolve


def receiver(output):
    """Band-limited receiver hiss as the dial crosses a signal and settles."""
    rng = random.Random(82)
    samples = array("h")
    low = high = 0
    for i in range(RATE * 3):
        t = i / RATE
        x = rng.uniform(-1, 1)
        if rng.random() < 0.0007:
            x *= 3
        band = 0.21 + 0.09 * math.sin(t * 9)
        low += band * (x - low)
        high += 0.055 * (x - high)
        envelope = min(1, max(0, (t - 0.26) * 16)) * min(1, max(0, (2.33 - t) * 19))
        envelope *= 1 - 0.91 * math.exp(-(((t - 1.55) / 0.23) ** 2))
        envelope *= 0.85 + 0.15 * math.sin(t * 40) * math.sin(t * 15)
        samples.append(round(11700 * (low - high) * envelope))
    if sys.byteorder == "big":
        samples.byteswap()
    with wave.open(str(output), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", ""))
        stream.writeframes(samples.tobytes())


def cue(file, frame, gain, *, length, trim=0, fade=(10, 40), bus="sfx", offset=0):
    return dict(
        file=file,
        frame=frame,
        bus=bus,
        gain_db=gain,
        length_ms=length,
        trim_ms=trim,
        fade_in_ms=fade[0],
        fade_out_ms=fade[1],
        offset_ms=offset,
    )


def scenes(fx, steps=None):
    scenes = {
        "product": [
            cue("switch-electronic.wav", 5, -4, trim=215, offset=-88, length=319),
            cue("dial-click.wav", 11, -6, length=324, offset=-30),
            cue("receiver.wav", 0, 0, length=3000, bus="ambience"),
            cue("dial-click.wav", 44, -9, length=257, offset=-32),
            cue("dial-click.wav", 55, -8, length=285, offset=-30),
            cue("wind-trees.wav", 52, -1, length=830, trim=2750, fade=(175, 103), bus="ambience"),
        ],
        "hi": [
            cue(str(fx / "asphalt.mp3"), 0, 8, trim=830, length=2000, fade=(55, 99), bus="ambience"),
            cue(str(fx / "pavement.mp3"), 0, 4, trim=1200, length=2000, fade=(180, 148)),
            cue(str(fx / "tapak.mp3"), 0, 14, trim=320, length=2000, fade=(40, 92)),
        ],
        "solo": [
            cue("forest-morning.wav", 0, 5, length=2000, trim=2440, fade=(110, 225), bus="ambience"),
            cue("wind-trees.wav", 0, -5, length=2000, trim=1040, fade=(90, 192), bus="ambience"),
            cue(str(fx / "crickets.mp3"), 0, 21, trim=1030, length=2000, fade=(74, 160)),
            cue(str(fx / "tapak.mp3"), 0, 2, trim=849, length=2000, fade=(38, 170)),
        ],
    }

    if steps:
        for shot, ids in (("hi", ("east", "west")), ("solo", ("visitor",))):
            # Replace only the generic movement bed. Every new impact is timed to a foot.
            scenes[shot].pop()
            for actor in ids:
                hits = json.loads((steps / f"{actor}.json").read_text())["cues"]
                if not hits or any(cue["shot"] != shot for cue in hits):
                    raise ValueError(f"Check {actor} step timing")
                for hit in hits:
                    hit["file"] = str((steps / hit["file"]).resolve(strict=True))
                    scenes[shot].append(hit)
    return scenes


def build(root, name, cues):
    spec = dict(
        fps=24, mix=f"{name}.json", shots=[dict(id=name, **{"in": 0, "out": 72 if name == "product" else 48})]
    )
    config = dict(cues=cues, gain_db=0)
    target_lufs = -20.5 if name == "solo" else -18
    results = {}
    for attempt in range(3):
        (root / spec["mix"]).write_text(json.dumps(config, indent=2))
        timeline = resolve(root, spec)
        paths = render(root / "cache", timeline)
        measured = measure(paths["master"])
        results = {k: measured[k] for k in ("lufs", "true_peak_db", "seconds")}
        change = min(target_lufs - measured["lufs"], -1.6 - measured["true_peak_db"])
        if abs(change) < 0.25 or attempt == 2:
            break
        config["gain_db"] = round(min(11.9, max(-99, config["gain_db"] + change)), 2)
    target = root / f"{name}.wav"
    target.hardlink_to(paths["master"])
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fx", type=Path, help="Owner's authorized local ambience and Foley")
    parser.add_argument("folder", type=Path, help="New scratch folder")
    parser.add_argument("--earshot-files", type=Path, help="Reuse the four local fixture WAVs")
    parser.add_argument("--steps", type=Path, help="Folder with east, west and visitor cue fragments")
    args = parser.parse_args()
    root = args.folder.resolve()
    root.mkdir(parents=True, exist_ok=False)
    for sound in ("dial/click", "switch/electronic", "wind/trees", "forest/morning"):
        file = root / (sound.replace("/", "-") + ".wav")
        if args.earshot_files:
            import shutil

            shutil.copyfile(args.earshot_files / file.name, file)
        else:
            generate("earshot", sound, file, 81)
    receiver(root / "receiver.wav")
    fx = args.fx.resolve(strict=True)
    report = {name: build(root, name, cues) for name, cues in scenes(fx, args.steps).items()}
    print(json.dumps(report, indent=2))
