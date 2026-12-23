"""Prepare a Creator checkpoint from existing work. Never choose a human decision."""

import json
from pathlib import Path

from filmkit.plan import digest
from filmkit.qc import analyze
from filmkit.records import local, put

from . import ledger
from .creator import story_document


def _evidence(root, path, data):
    """Interrupted preparation may leave an identical report, never overwrite a differing one."""
    if (root / path).exists():
        if digest(json.loads(local(root, path).read_text(encoding="utf-8"))) != digest(data):
            raise ValueError(f"Different evidence already exists: {path}")
    else:
        put(root, path, data)
    return path


def _files(root, spec, task, movie, scenes, mix, jobs):
    stage = task["stage"]
    if stage == "story":
        if movie or mix:
            raise ValueError("Submit the current script without a movie")
        name = f"reviews/story/{task['key']}.story.json"
        return [_evidence(root, name, story_document(root, spec))]
    if not movie or not movie.endswith(".mp4"):
        raise ValueError("Pass the project-relative MP4 to review")
    media = local(root, movie)
    files = [movie]
    if stage == "preview":
        files.append(Path(movie).with_suffix(".preview.json").as_posix())
        if spec.get("mix"):
            if not mix:
                raise ValueError("Include --mix reviews/NAME.mix.wav for this cue sheet")
            files.append(mix)
        elif mix:
            raise ValueError("Only supply --mix for projects with a cue sheet")
        elif spec.get("audio"):
            files.append(spec["audio"])
        for sid in task["shots"]:
            folder = Path(scenes) / sid
            if (
                folder.is_absolute()
                or ".." in folder.parts
                or not (root / folder).is_dir()
                or (root / folder).resolve() != root / folder
            ):
                raise ValueError(f"Expected a local scene folder for {sid}")
            files.extend(
                (folder / f.name).as_posix()
                for f in sorted((root / folder).iterdir())
                if f.name.endswith((".blend", ".materials.json", ".face.json"))
            )
    else:
        from filmkit.plan import design_base

        if mix:
            raise ValueError("Use the sound already reviewed with the preview")
        files.append(Path(movie).with_suffix(".master.json").as_posix())
        for s in spec["shots"]:
            if not design_base(s) and "plate" not in s:
                files.append((Path(jobs) / s["id"] / "job.json").as_posix())
        report = analyze(media, spec)
        files.append(_evidence(root, Path(movie).with_suffix(".qc.json").as_posix(), report))
    return files


def submit(
    root, spec, scope, movie=None, *, scenes="shots", mix=None, jobs="renders/frames", cut=None, impact=None
):
    info = ledger.inspect(root, spec, cut=cut)
    if info["mode"] != "creator" or not info["team"]:
        raise ValueError("Configure a Creator project with gates setup --creator NAME")
    task = info["details"][scope]
    if task["blocked_by"] or task["accepted"]:
        raise ValueError(
            f"Check gates status {scope} before submitting: {task['blocked_by'] or task['status']}"
        )
    if task["status"] == "INVALIDATED" and impact != info["impact"]:
        raise ValueError("Review gates impact and include its current --impact digest")
    files = _files(root, spec, task, movie, scenes, mix, jobs)
    row = dict(scope=scope, key=task["key"], by=info["team"]["creator"], evidence=files)
    ledger.record(
        root,
        spec,
        dict(
            row,
            axis="submission",
            status="READY_FOR_REVIEW",
            reason="Submitted for creator review",
            impact=impact,
        ),
        cut=cut,
    )
    return dict(
        row,
        axis="creative",
        status="",
        reason="",
        review=dict(frame=None, severity="", cause="", impact="", recommendation=""),
    )
