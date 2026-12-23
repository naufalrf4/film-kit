"""A shot-local dependency graph. Editors consume reviewed pictures, sound can advance separately."""

from filmkit.plan import controls, digest, fingerprint, snapshot
from filmkit.records import local
from filmkit.registry import inspect
from filmkit.timeline import named_cues, resolve
from filmkit.voices import project_lines, receipts

from filmkit.story import check

from .policy import resolve_mode

# Production owners prepare evidence. The independent signatories live in the authority record.
OWNERS = {
    "development": "director",
    "preproduction": "producer",
    "animatic": "editor",
    "assets": "art",
    "layout": "camera",
    "animation": "animation",
    "lookdev": "lighting",
    "fx": "vfx",
    "render": "technical",
    "compositing": "compositor",
    "editorial": "editor",
    "sound": "sound",
    "delivery": "producer",
}


def graph(root, spec):
    """Changing a grade or sound mix must not discard the lighting or scene approval."""
    timeline = resolve(root, spec) if spec.get("mix") else None
    state = snapshot(root, spec, timeline)
    pending = {}
    registry = inspect(root, spec, pending=pending)
    direction = spec.get("direction", {})
    stages = {}

    def add(stage, value, *parents, shot=None):
        name = f"{stage}/{shot}" if shot else stage
        stages[name] = dict(
            stage=stage, owner=OWNERS[stage], shot=shot, inputs=digest(value), dependencies=list(parents)
        )
        if name in pending:
            stages[name]["requirements"] = pending[name]
        return name

    add("development", {k: v for k, v in direction.items() if k not in ("look", "sound")})
    size = [spec[k] for k in ("fps", "width", "height")]
    # Keep the existing input key for projects without an explicit export profile.
    add("preproduction", [spec["version"], size, None], "development")
    cut, comps, beats = [], [], []
    script = project_lines(root, spec)
    for shot in spec["shots"]:
        sid = shot["id"]
        interval = [sid, shot["in"], shot["out"]]
        cut.append(interval)
        beat = [interval, shot["beat"], shot.get("story")]
        beats.append(beat)
        proxy = fingerprint(local(root, shot["proxy"])) if shot.get("proxy") else None
        animatic = add("animatic", [beat, proxy], "preproduction", shot=sid)
        assets = add("assets", registry["shots"][sid], "preproduction", shot=sid)
        control = controls(root, spec, shot, timeline)
        layout = add("layout", shot.get("camera"), animatic, assets, shot=sid)
        performance = [shot.get("acting"), shot.get("expressions"), control.get("speech")]
        for line in shot.get("speech", []):
            if spoken := script.get(line["cue"]):
                performance.append([line["cue"], spoken["intent"], spoken["emotion"]])
        animation = add("animation", performance, layout, shot=sid)
        look = add("lookdev", [direction.get("look"), shot.get("look")], layout, shot=sid)
        fx = add("fx", [state["shots"][sid], control.get("simulation")], animation, look, shot=sid)
        base = state.get("base_art", {}).get(sid)
        picture = [state["shots"][sid], base] if base else state["shots"][sid]
        render = add("render", picture, fx, shot=sid)
        composite = state["layers"].get(sid)
        if overlay := registry["overlays"][sid]:
            composite = [composite, overlay]
        comps.append(add("compositing", composite, render, shot=sid))
    editorial = [cut, state.get("graphics")]
    profile = spec.get("delivery", {})
    if profile:
        editorial.append(profile["profile"])
    add("editorial", editorial, *comps)
    voices = fingerprint(root / spec["voices"]) if spec.get("voices") else None
    sound = [beats, voices, direction.get("sound"), registry["sound"], state["audio"]]
    if state["audio"]:
        sound.append("listening-copy-v1")
    if timeline:
        # Cue labels affect the editor's decisions even when the rendered samples are identical.
        cues = named_cues(root, spec, timeline)
        if any(c["id"] or c["shot"] for c in cues):
            sound.append([(c["id"], c["shot"], c["bus"]) for c in cues])
        if script and (originals := receipts(cues)):
            sound.append({name: fingerprint(path) for name, path in originals.items()})
    blockers = {"missing_vo", "vo_wrong_shot", "stale_take", "cast_role"}
    if not spec.get("audio"):
        blockers.add("vo_unmeasured")
    for finding in check(root, spec, timeline, limit=None)["issues"]:
        if finding["code"] in blockers:
            pending.setdefault("sound", []).append(
                f"{finding['code']} {finding['cue']} in {finding['shot']} at frame {finding['frame']}"
            )
    limits = {k: v for k, v in profile.items() if k != "profile"}
    if limits:
        sound.append(limits)
    add("sound", sound, "preproduction")
    add("delivery", [state, registry["credits"]], "editorial", "sound")
    if resolve_mode(root, spec) == "creator":
        from .creator import checkpoints

        return checkpoints(root, spec, stages)
    return stages


def enabled(root, spec):
    """A cut cannot downgrade a production to a study by omitting the main project's settings."""
    return resolve_mode(root, spec) != "quick"
