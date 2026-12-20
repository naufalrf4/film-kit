"""Versioned simulation receipts. Frame intervals are local, half-open, with explicit warm-up."""

import json
from pathlib import Path

from .plan import digest
from .records import hashes, local, put


def _receipt(root, spec, shot, config):
    if not isinstance(config, dict) or set(config) != {
        "solver",
        "version",
        "seed",
        "start",
        "stop",
        "inputs",
        "files",
    }:
        raise ValueError("Declare solver, version, seed, start, stop, inputs and cache files")
    if (
        any(not isinstance(config[k], str) or not config[k].strip() for k in ("solver", "version"))
        or any(type(config[k]) is not int for k in ("seed", "start", "stop"))
        or not config["start"] <= shot["in"] < shot["out"] <= config["stop"]
    ):
        raise ValueError("Simulation must include the shot and identify its solver and seed")
    for k in ("inputs", "files"):
        names = config[k]
        if not isinstance(names, list) or not names or len(names) != len(set(names)):
            raise ValueError(f"Declare unique simulation {k}")
    if set(config["inputs"]) & set(config["files"]):
        raise ValueError("Keep solved files separate from collider and solver inputs")
    return dict(
        version=1,
        shot=shot["id"],
        fps=spec["fps"],
        config=config,
        inputs=hashes(root, config["inputs"]),
        files=hashes(root, config["files"]),
    )


def seal(root, spec, shot, config, output):
    """Capture a previously baked solution. Never bake, purge or overwrite the artist's files."""
    if Path(output).suffix != ".json":
        raise ValueError("Expected a new JSON receipt")
    return put(root, output, _receipt(root, spec, shot, config))


def verify(root, spec, shot):
    path = local(root, shot["simulation"])
    prior = json.loads(path.read_text(encoding="utf-8"))
    if prior != _receipt(root, spec, shot, prior["config"]):
        raise ValueError(f"Stale simulation for {shot['id']}")
    return digest(prior)
