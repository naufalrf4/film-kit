"""Bind the assets a shot actually uses to immutable versions, dependencies and usage rights."""

import json
import re
from pathlib import Path

from .plan import design_base, digest, fingerprint, visual_inputs
from .records import hashes, local


def _groups(root, spec, shot):
    """Media outside the registry is not assumed to be cleared, even a system typeface."""
    paths = list(visual_inputs(spec, shot))
    overlays = [layer["file"] for layer in shot.get("layers", [])]
    if shot.get("design"):
        from .graphics import dependencies

        (paths if design_base(shot) else overlays).extend(dependencies(root, spec, shot))
    if "plate" in shot:
        from .plates import verify

        verify(root / shot["plate"], spec, shot)

    def media(items):
        return {
            name
            for name in items
            if Path(name).suffix.lower() not in (".py", ".md", ".json", ".txt")
            or Path(name).name == "plate.json"
        }

    post = media(overlays)
    if shot.get("proxy"):
        # Blocking references need clearance but never enter the Blender recipe.
        post.add(shot["proxy"])
    return media(paths), post


def references(root, spec, shot):
    base, overlays = _groups(root, spec, shot)
    return base | overlays


def _ids(items):
    if (
        not isinstance(items, list)
        or any(not isinstance(i, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", i) for i in items)
        or len(items) != len(set(items))
    ):
        raise ValueError("Expected unique asset ids in kebab-case")
    return items


def inspect(root, spec, *, purpose="production", pending=None):
    """Verify the dependency closure per shot. Only relevant assets enter that shot's stamp."""
    if purpose not in ("study", "production", "redistribute"):
        raise ValueError("Unknown asset usage")
    manifest = json.loads(local(root, "assets/manifest.json").read_text(encoding="utf-8"))
    items = manifest.get("assets")
    if manifest.get("version") != 1 or not isinstance(items, list):
        raise ValueError("Expected an assets/manifest.json v1 asset list")
    keys = _ids([row.get("id") for row in items])
    library = dict(zip(keys, items))
    verified = {}
    files = {}

    def visit(key, stack):
        if key in stack or key not in library:
            raise ValueError(f"Missing or circular asset dependency: {key}")
        if key in verified:
            return verified[key]
        row = library[key]
        if any(
            not isinstance(row.get(field), str) or not row[field].strip()
            for field in ("version", "source", "author", "license", "credit")
        ):
            raise ValueError(f"Missing license, version or attribution for {key}")
        allowed = row.get("use")
        if (
            not isinstance(allowed, list)
            or purpose not in allowed
            or set(allowed) - {"production", "study", "redistribute"}
        ):
            raise ValueError(f"Asset not cleared for {purpose}: {key}")
        payload = row.get("files")
        if not isinstance(payload, dict) or not payload or hashes(root, payload) != payload:
            raise ValueError(f"Asset checksum mismatch: {key}")
        for path in payload:
            if path in files:
                raise ValueError(f"Multiple asset owners for {path}")
            files[path] = key
        owned = {key}
        for dep in _ids(row.get("depends", [])):
            owned.update(visit(dep, (*stack, key)))
        verified[key] = owned
        return owned

    def scope(keys, primary, overlay, stage, overlay_stage=None):
        selected = set()
        for name in _ids(keys):
            selected.update(visit(name, ()))

        def owners(media, label):
            hits = set()
            for name in sorted(media):
                path = Path(name)
                owner = files.get(name)
                if path.is_absolute() and path.suffix.lower() in (".ttf", ".otf", ".ttc"):
                    identity = fingerprint(path)
                    owner = next(
                        (k for k in sorted(selected) if identity in library[k]["files"].values()), None
                    )
                if owner not in selected:
                    message = f"Unregistered media or font in {purpose} ({label}): {path.name}"
                    if pending is None:
                        raise ValueError(message)
                    pending.setdefault(label, []).append(message)
                else:
                    hits.update(verified[owner])
            return hits

        base, post = owners(primary, stage), owners(overlay, overlay_stage)
        # Keep implicit dependencies (including embedded props) attached to the
        # base. Only assets used exclusively in post can skip the scene review.
        scene = set()
        for item in set(keys) - (post - base):
            scene.update(verified[item])
        scene.update(base)

        def stamp(ids):
            return digest({k: library[k] for k in sorted(ids)})

        return stamp(scene), stamp(post) if post else None

    shots, overlays = {}, {}
    for shot in spec["shots"]:
        sid = shot["id"]
        shots[sid], overlays[sid] = scope(
            shot.get("assets", []), *_groups(root, spec, shot), f"assets/{sid}", f"compositing/{sid}"
        )
    sources = []
    if spec.get("mix"):
        mix = json.loads(local(root, spec["mix"]).read_text(encoding="utf-8"))
        sources.extend(cue["file"] for cue in mix["cues"])
    elif spec.get("audio"):
        sources.append(spec["audio"])
    sound, _ = scope(spec.get("audio_assets", []), sources, [], "sound")
    return dict(
        shots=shots,
        overlays=overlays,
        sound=sound,
        credits={k: library[k]["credit"] for k in sorted(verified)},
        files=sorted(files),
    )
