"""Review receipts are tied to specific inputs and evidence, never to a GPU booking."""

import json
import os
import tempfile
from pathlib import Path

from .media import verify_video
from .plan import digest, fingerprint

STAGES = ("story", "audio", "animatic", "lookdev", "motion", "benchmark", "render", "delivery")


def cache(root):
    if (root / ".filmkit/project.json").is_file():
        location = root.resolve() / ".cache" / "filmkit"
        if location.resolve() != location:
            raise ValueError("Use a local project cache directory")
        return location
    return (
        Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
        / "filmkit"
        / digest(str(root.resolve()))
    )


def signatures(root, spec, state):
    shots = spec["shots"]
    story = [(s["id"], s["beat"], s.get("story")) for s in shots]
    direction = spec.get("direction", {})
    if direction:
        story.append(direction)
    staging = [(s["id"], s.get("camera"), s.get("acting")) for s in shots if "camera" in s or "acting" in s]
    if staging:
        story.append(staging)
    if spec.get("mix"):
        cues = json.loads((root / spec["mix"]).read_text())["cues"]
        if any("id" in cue for cue in cues):
            story.append([(c.get("id"), c.get("shot"), c["bus"]) for c in cues])
    edit = [(s["id"], s["in"], s["out"]) for s in shots]
    proxies = []
    for shot in shots:
        if shot.get("proxy"):
            proxies.append(fingerprint(root / Path(shot["proxy"]).expanduser()))
        elif "plate" in shot:
            proxies.append(state["shots"][shot["id"]][0])
        else:
            proxies.append(None)
    visuals = sorted((name, values[0]) for name, values in state["shots"].items())
    sound = [state["audio"], edit, spec["fps"]]
    if spec.get("voices"):
        sound.append(fingerprint(root / spec["voices"]))
    if audio_notes := {k: direction[k] for k in ("language", "tone", "sound") if k in direction}:
        sound.append(audio_notes)
    motion = [edit, state["shots"]]
    if intentions := [(s["id"], s["acting"]) for s in shots if s.get("acting")]:
        motion.append(intentions)
    return dict(
        story=story,
        audio=sound,
        animatic=[
            story,
            edit,
            proxies,
            state.get("layers"),
            state["audio"],
            spec["width"],
            spec["height"],
            spec["fps"],
        ],
        lookdev=[visuals, direction["look"]] if "look" in direction else visuals,
        motion=motion,
        benchmark=visuals,
        render=state["shots"],
        delivery=state,
    )


def review(root, spec, state, stage=None, evidence=None, *, cut=None):
    from .pipeline.stages import enabled

    if enabled(root, spec):
        if stage is not None:
            raise ValueError("Record production reviews with python -m filmkit.gates")
        from .pipeline.ledger import inspect, progress

        return progress(inspect(root, spec, cut=cut))
    inputs = signatures(root, spec, state)
    folder = cache(root) / "reviews"
    status = {}
    accepted = {}
    for name in STAGES:
        dependencies = {"animatic": ["story", "audio"], "delivery": list(STAGES[:-1])}
        upstream = [accepted.get(k) for k in dependencies.get(name, [])]
        key = digest([inputs[name], upstream])
        receipt = folder / name / (key + ".json")
        if stage == name:
            if "pending" in status.values():
                raise ValueError("Review earlier pending stages first")
            path = evidence.expanduser().resolve(strict=True)
            if not path.is_file() or not path.stat().st_size:
                raise ValueError("Expected nonempty review evidence")
            if name in ("animatic", "delivery"):
                verify_video(path, spec, name == "delivery")
            receipt.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile("w", dir=receipt.parent, delete=False) as tmp:
                json.dump(dict(path=str(path), sha=fingerprint(path)), tmp)
            Path(tmp.name).replace(receipt)
        valid = False
        if receipt.exists():
            saved = json.loads(receipt.read_text())
            path = Path(saved["path"])
            valid = path.is_file() and fingerprint(path) == saved["sha"]
        if valid:
            accepted[name] = saved["sha"]
        status[name] = "reviewed" if valid else "pending"
    return {
        "mode": "quick",
        "human_review": [],
        "stages": status,
        "next": next((k for k, v in status.items() if v == "pending"), None),
    }
