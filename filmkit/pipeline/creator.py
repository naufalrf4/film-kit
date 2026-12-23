"""Group one production graph into three human decisions for a single filmmaker."""

import json
from pathlib import Path

from filmkit.plan import design_base, digest, fingerprint
from filmkit.records import local
from filmkit.voices import project_lines

CHECKPOINTS = ("story", "preview", "delivery")


def story_document(root, spec):
    """Only story intent belongs here. A later adjustment to a fader must not reopen the script."""
    notes = {
        name: local(root, name).read_text(encoding="utf-8")
        for name in ("story/brief.md", "story/script.md")
        if (root / name).exists()
    }
    return dict(
        version=1,
        direction={k: v for k, v in spec.get("direction", {}).items() if k not in ("look", "sound")},
        shots=[{k: s[k] for k in ("id", "beat", "story") if k in s} for s in spec["shots"]],
        dialogue={
            key: {k: row[k] for k in ("role", "text", "intent", "emotion")}
            for key, row in project_lines(root, spec).items()
        },
        notes=notes,
    )


def checkpoints(root, spec, stages):
    def task(name, content, parents=()):
        return dict(
            stage=name,
            owner="creator",
            shot=None,
            mode="creator",
            inputs=digest(["creator", name, content]),
            dependencies=list(parents),
        )

    review = task(
        "preview",
        [
            {key: row["inputs"] for key, row in stages.items() if key != "delivery"},
            spec.get("silent", False),
            fingerprint(local(root, "story/storyboard.md"))
            if (root / "story/storyboard.md").exists()
            else None,
        ],
        ["story"],
    )
    review["shots"] = {
        s["id"]: stages[f"fx/{s['id']}"]["inputs"]
        for s in spec["shots"]
        if "plate" not in s and not design_base(s)
    }
    missing = [f"{scope} · {issue}" for scope, row in stages.items() for issue in row.get("requirements", ())]
    if not (spec.get("mix") or spec.get("audio") or spec.get("silent") is True):
        missing.append("Add timed audio, or mark the intentionally silent film with silent=true")
    for s in spec["shots"]:
        if s["id"] in review["shots"] and not s.get("proxy"):
            missing.append(f"Add a visual proxy for {s['id']} before preview review")
    if missing:
        review["requirements"] = missing
    return {
        "story": task("story", story_document(root, spec)),
        "preview": review,
        "delivery": task("delivery", stages["delivery"]["inputs"], ["preview"]),
    }


def scene_evidence(evidence, sid):
    """Keep the reviewed scene, material and face reports in one folder named for this shot."""
    result = {
        name: sha
        for name, sha in evidence.items()
        if Path(name).parent.name == sid and name.endswith((".blend", ".materials.json", ".face.json"))
    }
    if not result or len({Path(p).parent for p in result}) != 1:
        raise ValueError(f"Submit a single {sid}/ folder with its .blend, materials and any face reports")
    return result


def scene_approval(preview, sid):
    """A shot-local consent survives a soundtrack-only revision, once the new preview is accepted."""
    if not preview.get("accepted") or sid not in preview["shots"]:
        raise ValueError("Review the current visual preview before rendering")
    files = scene_evidence(preview["evidence"], sid)
    return dict(
        accepted=digest(["creator-fx-v1", sid, preview["shots"][sid], sorted(files.values())]), evidence=files
    )


def single(evidence, suffix):
    files = [name for name in evidence if name.endswith(suffix)]
    if len(files) != 1:
        raise ValueError(f"Supply exactly one {suffix} file")
    return files[0]


def validate_checkpoint(root, spec, task, evidence, stages):
    """Check the same FX, sound and graphic requirements as a Studio submission."""
    from .requirements import _mix_record, _sound_report, validate_evidence

    if task["stage"] == "story":
        data = json.loads(local(root, single(evidence, ".story.json")).read_text(encoding="utf-8"))
        if data != story_document(root, spec):
            raise ValueError("Story evidence changed. Review the current script")
        return
    from filmkit.preview import validate_preview

    _sound_report(root, spec, evidence)
    track = _mix_record(evidence) if spec.get("mix") else spec.get("audio")
    review = validate_preview(
        root,
        spec,
        local(root, single(evidence, ".mp4")),
        local(root, single(evidence, ".preview.json")),
        task["key"],
        evidence.get(track),
    )
    for shot in spec["shots"]:
        sid = shot["id"]
        if sid in task["shots"]:
            validate_evidence(root, spec, dict(stage="fx", shot=sid), scene_evidence(evidence, sid), stages)
        if "design" in shot:
            stage = "render" if design_base(shot) else "compositing"
            validate_evidence(root, spec, dict(stage=stage, shot=sid), {}, stages)
    return review


def programme_check(root, spec, evidence, preview):
    """Compare the candidate audio only to the listening copy bound by the accepted preview."""
    from filmkit.programme import compare_programme

    from .requirements import _mix_record

    movie = single(evidence, ".mp4")
    reference = _mix_record(preview["evidence"])
    checks = compare_programme(local(root, movie), local(root, reference), spec)
    if checks["video"] != evidence[movie] or checks["reference"] != preview["evidence"][reference]:
        raise ValueError("Candidate or reviewed WAV changed during submission")
    return checks


def checked_frames(root, spec, preview, paths):
    """The MP4 receipt binds the exact checked frame sequences even when the jobs move."""
    from filmkit.farm.bundle import rendered

    from .requirements import _verify_recipe

    if set(paths) != set(preview["shots"]):
        raise ValueError("Include one reviewed job per Blender shot")
    receipts = {}
    for shot in spec["shots"]:
        sid = shot["id"]
        if sid not in paths:
            continue
        folder = paths[sid]
        receipt = rendered(folder)
        if receipt["shot"] != sid:
            raise ValueError(f"Wrong render job for {sid}")
        _verify_recipe(root, spec, shot, folder, scene_approval(preview, sid))
        receipts[sid] = receipt
    return receipts


def job_folders(root, evidence):
    names = [name for name in evidence if Path(name).name == "job.json"]
    paths = {Path(name).parent.name: local(root, name).parent for name in names}
    if len(paths) != len(names):
        raise ValueError("Multiple jobs for the same shot")
    return paths
