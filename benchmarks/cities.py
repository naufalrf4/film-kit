"""Convert cached OSM extracts and save one GIS proof per location."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from filmkit.plan import read

cli = argparse.ArgumentParser()
cli.add_argument("snapshots", type=Path)
cli.add_argument("output", type=Path)
args = cli.parse_args()
sites = root / "benchmarks/locations.json"
target = args.output.resolve()
target.mkdir(parents=True, exist_ok=False)
project = target / "proof"
subprocess.run([sys.executable, "-m", "filmkit", "new", "--study", project], cwd=root, check=True)
spec = read(project)
spec.update(width=540, height=960)
spec["render"]["samples"] = 8
(project / "film.json").write_text(json.dumps(spec, indent=2))
for name in json.loads(sites.read_text()):
    source = (args.snapshots / f"{name}.json").resolve(strict=True)
    data = target / f"{name}.map"
    scene = target / f"{name}.blend"
    subprocess.run([sys.executable, "-m", "filmkit.osm", sites, name, source, data], cwd=root, check=True)
    subprocess.run(
        [
            "blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "-P",
            ".filmkit/modules/blender/tools/district.py",
            "--",
            data,
            scene,
        ],
        cwd=project,
        check=True,
    )
    subprocess.run(
        [
            "blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            scene,
            "--python-exit-code",
            "1",
            "-P",
            ".filmkit/modules/blender/tools/still.py",
            "--",
            "platform",
            "37",
            target / f"{name}.png",
        ],
        cwd=project,
        check=True,
    )
