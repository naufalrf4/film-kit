"""Audit two graphic shots at a chosen ratio and the 4:5 Meridian overlay."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))

from filmkit.graphics import audit, render

SIZES = {"9:16": (540, 960), "4:5": (480, 600), "1:1": (540, 540), "16:9": (960, 540)}


def rehearse(ratio, clips):
    edit = json.loads((ROOT / "film.json").read_text())
    edit["width"], edit["height"] = SIZES[ratio]
    # The second shot and the instrument study share a three-second interval.
    layer = dict(edit["shots"][-1], id="meridian", design=dict(file="meridian.json", mode="overlay"))
    study = dict(edit, width=720, height=900, shots=[layer])
    reports = []
    for spec in (edit, study):
        for shot in spec["shots"]:
            report = audit(ROOT, spec, shot)
            if clips:
                report["clip"] = str(render(ROOT, spec, shot))
            reports.append(report)
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ratio", choices=SIZES, default="9:16")
    parser.add_argument("--render", action="store_true", help="Build silent MOV layers in the local cache")
    args = parser.parse_args()
    print(json.dumps(rehearse(args.ratio, args.render), indent=2))
