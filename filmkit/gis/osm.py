"""Prepare a local OpenStreetMap snapshot for the GIS pipeline."""

import argparse
import json
from pathlib import Path

from filmkit.plan import fingerprint

from modules.providers.openstreetmap import RAILWAYS, prepare

__all__ = ("RAILWAYS", "prepare")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sites", type=Path)
    parser.add_argument("name")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tracks", action="store_true", help="Retain projected railway centre lines")
    args = parser.parse_args()
    site = json.loads(args.sites.read_text())[args.name]
    data = prepare(json.loads(args.source.read_text()), site, tracks=args.tracks)
    data["sha256"] = fingerprint(args.source)
    with args.output.open("x") as out:
        json.dump(data, out, allow_nan=False)
    keys = ("buildings", "paths", "water", "skipped") + (("tracks",) if args.tracks else ())
    print(args.name, data["anchors"], {k: len(data[k]) for k in keys})
