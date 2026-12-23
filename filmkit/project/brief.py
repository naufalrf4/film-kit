"""Compact handoff derived from existing review receipts and the current edit."""

import json
from collections import Counter
from pathlib import Path

from .direction import FIELDS
from .pipeline.policy import resolve_mode
from .plan import output_size, snapshot, visual_inputs
from .production import review
from .story import brief as story_brief
from .timeline import resolve
from .voices import overview

GUIDES = {
    "story": "docs/guides/story.md · check the premise, payoff, shot list and usage rights",
    "audio": "docs/guides/audio.md · audition voices, select takes and listen to the mix",
    "animatic": "README.md · play the animatic with sound and check the cut into the reveal",
    "lookdev": "docs/guides/look.md · check framing, scale, textures and lighting",
    "motion": "docs/guides/motion.md · watch for sliding, lip sync and continuity across the cut",
    "benchmark": "docs/guides/budget.md · measure batch time, memory use and cost",
    "render": "docs/guides/farm.md · verify frames, motion and transfer integrity",
    "delivery": "docs/guides/review.md · play back the encode and check credits and sound",
}


def missing(root, spec):
    """Expose missing source paths without printing the contents of local configs."""
    files = list(spec.get("graphics", []))
    for shot in spec["shots"]:
        inputs = visual_inputs(spec, shot)
        files.extend(inputs)
        if "design" in shot:
            from .graphics import dependencies

            files.extend(dependencies(root, spec, shot))
        files.extend(line["file"] for line in shot.get("speech", []))
        if "plate" in shot and (root / Path(inputs[0]).expanduser()).is_file():
            files.extend(str(Path(shot["plate"]) / f"{i:06}.png") for i in range(shot["in"], shot["out"]))
        if shot.get("proxy"):
            files.append(shot["proxy"])
        files.extend(item["file"] for item in shot.get("layers", []))
    if spec.get("voices"):
        files.append(spec["voices"])
    if spec.get("audio"):
        files.append(spec["audio"])
    if spec.get("mix"):
        files.append(spec["mix"])
        config = root / spec["mix"]
        if config.is_file():
            files.extend(cue["file"] for cue in json.loads(config.read_text())["cues"])
    return [s for s in dict.fromkeys(files) if not (root / Path(s).expanduser()).is_file()]


def brief(root, spec, *, cut=None):
    shots = spec["shots"]
    frames = sum(s["out"] - s["in"] for s in shots)
    notes = root / "story/notes.md"
    if not notes.is_file():
        notes = root / "NOTES.md"
    program = "mix" if spec.get("mix") else "master" if spec.get("audio") else None
    context = dict(
        project=root.name,
        direction=spec.get("direction", {}),
        output=dict(size=output_size(spec), fps=spec["fps"]),
        speaking_shots=sum(bool(s.get("speech")) for s in shots),
        cameras=sum("camera" in s for s in shots),
        motion_design=sum("design" in s for s in shots),
        proxies=sum(bool(s.get("proxy") or "plate" in s) for s in shots),
        audio="silent" if spec.get("silent") else program,
        shots=len(shots),
        frames=frames,
        seconds=round(frames / spec["fps"], 3),
        notes=notes.read_text()[-1200:] if notes.is_file() else "",
    )
    if spec.get("voices") and (root / spec["voices"]).is_file():
        context["cast"] = overview(root / spec["voices"])
    absent = missing(root, spec)
    if absent:
        return dict(
            **context,
            next="inputs",
            mode=resolve_mode(root, spec),
            human_review=[],
            missing=len(absent),
            first=absent[:8],
            guide="docs/getting-started/start.md · restore missing inputs or fix their paths before review",
        )
    timeline = resolve(root, spec) if spec.get("mix") else None
    report = review(root, spec, snapshot(root, spec, timeline), cut=cut)
    step = report["next"]
    if "impact" in report:
        option = f" --cut {cut}" if cut else ""
        if report.get("mode") == "creator" and not report.get("configured"):
            guide = 'python -m filmkit.gates setup --creator "NAME" · docs/workflow/modes.md'
        elif report["impact"]:
            guide = "python -m filmkit.gates impact" + option
        elif step and step in report.get("human_review", []):
            guide = f"python -m filmkit.gates status {step}{option} · await human review of the evidence"
        elif step == "story":
            guide = "python -m filmkit.gates submit story" + option
        elif step == "preview":
            guide = (
                "docs/workflow/modes.md · prepare picture and sound, then submit the preview with evidence"
            )
        elif step == "delivery" and report.get("mode") == "creator":
            guide = "docs/workflow/modes.md · submit a delivery candidate for review"
        elif step:
            guide = "python -m filmkit.gates status " + step + option
        elif report.get("requirements"):
            scope = next(iter(report["requirements"]))
            guide = f"python -m filmkit.gates status {scope}{option} · check blocked dependencies"
        elif any(state not in ("APPROVED", "WAIVED") for state in report["stages"].values()):
            guide = f"python -m filmkit.gates status{option} · check blocked dependencies"
        else:
            guide = "docs/workflow/archive.md · test the archive restore"
    else:
        guide = GUIDES.get(step, "Rehearsal checklist complete")
    return dict(
        **context,
        **report,
        story=story_brief(root, spec, timeline),
        guide=guide,
    )


def describe(result, spec):
    """Print the editable creative decisions, without private take text or voice IDs."""
    width, height = result["output"]["size"]
    name = result["project"] + (f" / {result['cut']}" if "cut" in result else "")
    shots = "shot" if result["shots"] == 1 else "shots"
    lines = [
        f"{name} · {result['seconds']:g} s · {width}×{height} · {spec['fps']} fps · {result['shots']} {shots}"
    ]
    mode = result["mode"]
    lines.append(
        f"Mode      {mode.title()}" + (" · rehearsal only, no production sign-off" if mode == "quick" else "")
    )
    if result["human_review"]:
        lines.append("Pending human review  " + ", ".join(result["human_review"]))
    for scope, reasons in result.get("requirements", {}).items():
        lines.append(f"Blocked   {scope} · " + " · ".join(reasons[:3]))
    for key, title in FIELDS.items():
        lines.append(f"{title:<9} {result['direction'].get(key, 'unset')}")
    if "cast" in result:
        roles = result["cast"]["roles"]
        lines.append("Cast      " + ", ".join(f"{role} ({style})" for role, style in roles.items()))
    lines.append("")
    start = 0
    for shot in spec["shots"]:
        stop = start + shot["out"] - shot["in"]
        lines.append(f"{start / spec['fps']:.2f}–{stop / spec['fps']:.2f} s  {shot['id']} · {shot['beat']}")
        if c := shot.get("camera"):
            lines.append(f"  {c['size']} / {c['angle']} / {c['move']} / {c['lens_mm']:g} mm · {c['purpose']}")
        elif "design" in shot:
            lines.append("  Motion    " + shot["design"]["mode"])
        elif "plate" not in shot:
            lines.append("  Camera not set · docs/guides/camera.md")
        for role, intention in shot.get("acting", {}).items():
            lines.append(f"  {role} · {intention}")
        for line in shot.get("speech", []):
            lines.append(f"  Lip sync · {line['role']} / {line['cue']}")
        start = stop
    lines.append("")
    lines.append(
        f"Picture   {result['proxies']}/{result['shots']} with a proxy or plate"
        f" · Audio {result['audio'] or 'unset'}"
    )
    if result.get("missing"):
        lines.append(f"Missing inputs ({result['missing']}) · " + ", ".join(result["first"]))
    else:
        if "impact" in result:
            counts = Counter(result["stages"].values())
            lines.append("Stages    " + " · ".join(f"{n} {state}" for state, n in counts.items()))
            if not result.get("configured") and mode == "studio":
                lines.append("Assign reviewers with the producer · docs/workflow/stages.md")
        else:
            steps = [
                ("✓ " if state == "reviewed" else "→ " if key == result["next"] else "") + key
                for key, state in result["stages"].items()
            ]
            lines.append("Rehearsal " + "  ".join(steps))
        if issues := result["story"]["count"]:
            lines.append(
                f"Continuity notes ({issues}) · python -m filmkit.story"
                + (f" --cut {result['cut']}" if "cut" in result else "")
            )
    lines.append("Next      " + result["guide"])
    return "\n".join(lines)
