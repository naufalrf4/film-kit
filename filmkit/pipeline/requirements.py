"""Hard production checks. Technical success does not grant permission to create a master."""

import json
import tempfile
from pathlib import Path

from filmkit.media import verify_video
from filmkit.plan import design_base, digest, fingerprint, read
from filmkit.records import local

from .stages import enabled


def _blender(shot):
    return "plate" not in shot and not design_base(shot)


def check_openings(report):
    """A named probe must reach the intended mesh across its submitted frame range."""
    subjects = {obj.get("source", obj.get("name")) for obj in report["objects"]}
    for probe in report.get("openings", []):
        hits, rays = probe.get("unmasked_skin_hits"), probe.get("rays")
        frames = probe.get("frames")
        if (
            not probe.get("subject")
            or probe["subject"] not in subjects
            or not isinstance(frames, list)
            or not frames
            or len(frames) != report["frames"]
            or any(type(value) is not int for value in frames)
            or frames != sorted(set(frames))
            or (frames[0], frames[-1]) != (report["first"], report["last"])
            or type(hits) is not int
            or type(rays) is not int
            or not 0 < hits <= rays
            or probe.get("frames_without_skin", []) != []
            or probe.get("findings") != []
        ):
            raise ValueError("Check the wardrobe region for gaps and missing skin samples on each frame")


def _material_report(root, spec, shot, evidence):
    blends = [sha for name, sha in evidence.items() if name.endswith(".blend")]
    reports = [
        json.loads(local(root, name).read_text(encoding="utf-8"))
        for name in evidence
        if name.endswith(".materials.json")
    ]
    if len(blends) != 1 or len(reports) != 1:
        raise ValueError("Submit one portable .blend and its .materials.json report")
    result = reports[0]
    if (
        result.get("scene_sha256") not in blends
        or [result.get("first"), result.get("last"), result.get("frames")]
        != [shot["in"], shot["out"] - 1, shot["out"] - shot["in"]]
        or result.get("size") != [spec["width"], spec["height"]]
        or result.get("fps") != spec["fps"]
        or result.get("pixel_aspect") != [1, 1]
        or result.get("coverage") != "conservative bounds"
        or not result.get("layer")
        or not result.get("materials")
        or not result.get("objects")
        or any(not obj.get("materials") for obj in result["objects"])
        or any(
            f"surface/{mat}" not in result["materials"] and mat not in result["materials"]
            for obj in result["objects"]
            for mat in obj["materials"]
        )
        or any(data["technical"] for data in result["materials"].values())
        or any(issue.get("category") != "visual" for issue in result["issues"])
    ):
        raise ValueError(
            "Require material coverage of the same scene and every shot frame without technical failures"
        )
    check_openings(result)


def _mix_record(evidence):
    tracks = [name for name in evidence if name.endswith(".mix.wav")]
    if len(tracks) != 1:
        raise ValueError("Submit exactly one NAME.mix.wav from 'filmkit mix --review NAME'")
    return tracks[0]


def _sound_report(root, spec, evidence):
    if spec.get("mix"):
        from filmkit.mix import render
        from filmkit.timeline import resolve

        track = _mix_record(evidence)
        # Verify once at submission against the sources, independently of the working cache.
        with tempfile.TemporaryDirectory() as tmp:
            master = render(Path(tmp), resolve(root, spec))["master"]
            if fingerprint(master) != evidence[track]:
                raise ValueError("The reviewed mix differs from the saved cues and sources")
    elif spec.get("audio") and spec["audio"] not in evidence:
        raise ValueError("Include the project audio in sound review")


def validate_evidence(root, spec, task, evidence, stages, *, selected_job=None):
    stage = task["stage"]
    if stage == "sound":
        _sound_report(root, spec, evidence)
    if stage in ("story", "preview") and task.get("mode") == "creator":
        from .creator import validate_checkpoint

        return validate_checkpoint(root, spec, task, evidence, stages)
    shot = next((s for s in spec["shots"] if s["id"] == task["shot"]), None)
    if stage == "fx" and _blender(shot):
        _material_report(root, spec, shot, evidence)
    if stage in ("animation", "fx") and shot.get("speech"):
        from filmkit.faces import validate_faces
        from filmkit.plan import controls

        reports = [
            json.loads(local(root, name).read_text(encoding="utf-8"))
            for name in evidence
            if name.endswith(".face.json")
        ]
        scene = (
            next(sha for name, sha in evidence.items() if name.endswith(".blend")) if stage == "fx" else None
        )
        validate_faces(shot, controls(root, spec, shot), reports, scene=scene)
    if stage == "render" and _blender(shot):
        from filmkit.farm.bundle import rendered

        jobs = [local(root, name).parent for name in evidence if Path(name).name == "job.json"]
        if len(jobs) != 1:
            raise ValueError("Attach the verified worker job.json to the render review")
        # A portable copy can have the same job.json but different result pixels.
        job = jobs[0] if selected_job is None else selected_job
        receipt = rendered(job)
        source = stages["fx/" + shot["id"]]
        _verify_recipe(root, spec, shot, job, source)
        frames = [local(root, name) for name in evidence if name.endswith(".frames.json")]
        if (
            receipt["shot"] != shot["id"]
            or receipt["approval"] != source["accepted"]
            or len(frames) != 1
            or json.loads(frames[0].read_text(encoding="utf-8")) != receipt
        ):
            raise ValueError("Render evidence must match the approved FX and every delivered frame")
        return receipt
    if stage in ("render", "compositing") and "design" in shot and (stage == "render") == design_base(shot):
        from filmkit.graphics import audit

        if audit(root, spec, shot)["findings"]:
            raise ValueError("Resolve graphics findings before submitting the composite")
    if stage == "delivery":
        movies = [local(root, name) for name in evidence if name.endswith(".mp4")]
        if len(movies) != 1:
            raise ValueError("Provide the actual MP4 and supporting evidence for delivery review")
        verify_video(movies[0], spec, True)
        provenance = [
            json.loads(local(root, name).read_text(encoding="utf-8"))
            for name in evidence
            if name.endswith(".master.json")
        ]
        approval = task["key"]
        receipts = {}
        if task.get("mode") == "creator":
            from .creator import checked_frames, job_folders

            receipts = checked_frames(root, spec, stages["preview"], job_folders(root, evidence))
            approval = digest([approval, receipts])
        if provenance != [master_receipt(movies[0], approval)]:
            raise ValueError("Attach the .master.json matching this approved edit and exported MP4")
        from filmkit.qc import timebase

        reports = [
            json.loads(local(root, name).read_text(encoding="utf-8"))
            for name in evidence
            if name.endswith(".qc.json")
        ]
        if (
            len(reports) != 1
            or reports[0].get("technical_ok") is not True
            or reports[0].get("preview") is not False
            or reports[0].get("sha256") != fingerprint(movies[0])
            or reports[0].get("timebase") != timebase(spec)
            or not isinstance(reports[0].get("findings"), list)
            or any(row["severity"] in {"CRITICAL", "HIGH"} for row in reports[0]["findings"])
            or [line["shot"] for line in reports[0].get("shots", [])]
            != [shot["id"] for shot in spec["shots"]]
        ):
            raise ValueError("Attach a matching full delivery QC report with no critical technical issues")
        return receipts


def master_receipt(movie, key):
    return dict(version=1, approval=key, sha256=fingerprint(movie))


def require(info, scope, artifact=None):
    task = info["details"][scope]
    if not task["accepted"]:
        raise ValueError(f"Production review required: {scope} ({task['status']})")
    if artifact is not None and fingerprint(artifact) not in task["evidence"].values():
        raise ValueError(f"Artifact differs from reviewed evidence: {scope}")
    return task["accepted"]


def _approved_edit(root, spec, cut):
    from .ledger import inspect

    if (root / "film.json").exists() and read(root, cut) != spec:
        raise ValueError("Production review requires the current saved edit")
    return inspect(root, spec, cut=cut)


def _verify_recipe(root, spec, shot, folder, source):
    from filmkit.farm.bundle import recipe

    scenes = [sha for path, sha in source["evidence"].items() if path.endswith(".blend")]
    if (
        not source["accepted"]
        or scenes != [fingerprint(folder / "shot.blend")]
        or read(folder) != recipe(root, spec, shot, source["accepted"])
    ):
        raise ValueError(
            "Worker scene or settings differ from the reviewed scene. Recheck the cut and repack"
        )


def _scene_source(info, sid):
    if info.get("mode") == "creator":
        from .creator import scene_approval

        require(info, "preview")
        return scene_approval(info["details"]["preview"], sid)
    require(info, "fx/" + sid)
    return info["details"]["fx/" + sid]


def before_render(root, spec, shot, blend, *, cut=None):
    if not enabled(root, spec):
        return None
    source = _scene_source(_approved_edit(root, spec, cut), shot["id"])
    if fingerprint(blend) not in {sha for p, sha in source["evidence"].items() if p.endswith(".blend")}:
        raise ValueError(f"Scene differs from reviewed evidence for {shot['id']}")
    return source["accepted"]


def before_run(root, folder, *, cut=None):
    """Refresh a staged approval before dispatch. Offline workers only receive the sealed snapshot."""
    from filmkit.farm.bundle import inspect

    package = read(folder)
    if not (root / "film.json").exists() or root.resolve() == folder.resolve():
        if package.get("approval"):
            raise ValueError("Dispatch a production job from the project root")
        return
    spec = read(root, cut)
    if not enabled(root, spec) and not package.get("approval"):
        return
    _, _, task = inspect(folder)
    shot = next((s for s in spec["shots"] if s["id"] == task["id"]), None)
    if not shot or not _blender(shot) or not package.get("approval"):
        raise ValueError("Recheck the approved shot and repack before dispatch")
    info = _approved_edit(root, spec, cut)
    _verify_recipe(root, spec, shot, folder, _scene_source(info, shot["id"]))


def delivery_inputs(root, spec, jobs, audio, *, cut=None):
    """Use the approved listening copy even after the working cache has been evicted."""
    if not enabled(root, spec):
        return None, audio
    info = _approved_edit(root, spec, cut)
    solo = info.get("mode") == "creator"
    scope = "preview" if solo else "sound"
    if not solo:
        require(info, "editorial")
    require(info, scope)
    sound = info["details"][scope]
    if spec.get("mix"):
        evidence = sound["evidence"]
        review = _mix_record(evidence)
        if audio is not None and fingerprint(root / Path(audio)) != evidence[review]:
            raise ValueError("Use the reviewed mix")
        audio = review
    elif audio != spec.get("audio") or (audio and audio not in sound["evidence"]):
        raise ValueError("Use the reviewed audio")
    if solo:
        from .creator import checked_frames

        paths = {sid: jobs / sid for sid in sound["shots"]}
        receipts = checked_frames(root, spec, sound, paths)
        return digest([info["details"]["delivery"]["key"], receipts]), audio
    for shot in spec["shots"]:
        if _blender(shot):
            scope = "render/" + shot["id"]
            require(info, scope, jobs / shot["id"] / "job.json")
            task = info["details"][scope]
            validate_evidence(
                root, spec, task, task["evidence"], info["details"], selected_job=jobs / shot["id"]
            )
    return info["details"]["delivery"]["key"], audio


def before_finish(root, spec, jobs, audio, *, cut=None):
    return delivery_inputs(root, spec, jobs, audio, cut=cut)[0]
