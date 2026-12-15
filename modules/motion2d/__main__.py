"""Audit an edit's graphic designs or cache verified alpha clips for compositing."""

import argparse
import json
from pathlib import Path

from filmkit.plan import read

from . import audit, render


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cut", help="Load edits/NAME.json (or legacy cuts/NAME.json)", metavar="NAME")
    cli.add_argument("--shot", help="Select one design by shot ID")
    cli.add_argument(
        "--render", action="store_true", help="Render the selected graphic layers to the local cache"
    )
    args = cli.parse_args()
    root = Path.cwd()
    spec = read(root, args.cut)
    outputs = []
    for shot in spec["shots"]:
        if "design" not in shot or (args.shot and shot["id"] != args.shot):
            continue
        row = audit(root, spec, shot)
        if args.render:
            row["clip"] = str(render(root, spec, shot))
        outputs.append(row)
    if not outputs:
        cli.error("No matching design in this edit")
    print(json.dumps(outputs, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
