"""Media-independent edit decisions. All source intervals are half-open."""

import hashlib
import json
import re
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def design_base(shot):
    design = shot.get("design")
    if "design" not in shot:
        return False
    if (
        not isinstance(design, dict)
        or set(design) != {"file", "mode"}
        or design["mode"] not in ("base", "overlay")
        or not isinstance(design["file"], str)
        or not design["file"].strip()
    ):
        raise ValueError("Expected a design file and mode base or overlay")
    return design["mode"] == "base"


def render_settings(spec, shot):
    """Only sampling cost may vary between shots in the same project."""
    if design_base(shot):
        raise ValueError("Motion graphics do not need a Blender worker")
    if "plate" in shot:
        raise ValueError("An imported plate cannot be rendered in Blender")
    overrides = shot.get("render", {})
    if not isinstance(overrides, dict) or set(overrides) - {"samples", "threshold"}:
        raise ValueError("Shot render may override samples and threshold only")
    if not isinstance(spec.get("render"), dict):
        raise ValueError("Blender shots require project render settings")
    settings = {"engine": "CYCLES", "seed": 0, "samples": 1, **spec["render"], **overrides}
    if set(settings) - {"engine", "samples", "seed", "device", "threshold", "persistent", "color", "denoise"}:
        raise ValueError("Unexpected render setting")
    if settings.get("engine", "CYCLES") != "CYCLES" or settings.get("device") not in (
        None,
        "CPU",
        "CUDA",
        "OPTIX",
    ):
        raise ValueError("Use Cycles with CPU, CUDA, OPTIX or the saved device")
    if type(settings.get("persistent", False)) is not bool or type(settings.get("seed", 0)) is not int:
        raise ValueError("Expected boolean persistent and integer seed settings")
    samples, threshold = settings.get("samples", 1), settings.get("threshold", 0.01)
    if type(samples) is not int or not 1 <= samples <= 16777216:
        raise ValueError("Expected a positive Cycles sample count")
    if type(threshold) not in (float, int) or not 0 <= threshold <= 1:
        raise ValueError("Expected Cycles noise threshold between 0 and 1")
    if type(settings.get("denoise", True)) is not bool or not 0 <= settings["seed"] <= 2147483647:
        raise ValueError("Invalid denoise flag or seed")
    if "color" in settings:
        color = settings["color"]
        if (
            not isinstance(color, dict)
            or set(color) != {"display", "view", "look", "exposure", "gamma"}
            or any(not isinstance(color[k], str) or not color[k].strip() for k in ("display", "view", "look"))
            or type(color["exposure"]) not in (int, float)
            or not -32 <= color["exposure"] <= 32
            or type(color["gamma"]) not in (int, float)
            or not 0 < color["gamma"] <= 5
        ):
            raise ValueError("Set a complete display, view, look, exposure and gamma profile")
    return settings


def crop_window(spec, shot):
    width, height = spec["width"], spec["height"]
    box = shot.get("crop", [0, 0, width, height])
    if not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box):
        raise ValueError("Expected crop [x, y, width, height] in pixels")
    x, y, w, h = box
    if x < 0 or y < 0 or min(w, h) <= 0 or w % 2 or h % 2 or x + w > width or y + h > height:
        raise ValueError("Keep crop inside the plate with even width and height")
    return x, y, w, h


def output_size(spec):
    sizes = {crop_window(spec, shot)[2:] for shot in spec["shots"]}
    if len(sizes) != 1:
        raise ValueError("All shots in an edit need matching crop dimensions")
    return sizes.pop()


def visual_inputs(spec, shot):
    if design_base(shot):
        return []
    if "plate" in shot:
        return [str(Path(shot["plate"]) / "plate.json")]
    return spec.get("shared", []) + shot["inputs"]


CONFIG_FIELDS = {
    "visual": {"fps", "width", "height", "delivery"},
    "render": {"render", "auto_clean_days"},
    "audio": {"voices", "mix", "audio", "audio_assets"},
}


def _manifest(root, path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    refs = spec.pop("config", {})
    if not isinstance(refs, dict) or refs.keys() - CONFIG_FIELDS.keys():
        raise ValueError("Unknown project configuration group")
    for group, name in refs.items():
        from .records import local

        fields = json.loads(local(root, name).read_text(encoding="utf-8"))
        if (
            not isinstance(fields, dict)
            or fields.keys() - CONFIG_FIELDS[group]
            or fields.keys() & spec.keys()
        ):
            raise ValueError(f"Unexpected or duplicate {group} configuration")
        spec.update(fields)
    return spec


def edit_path(root, cut=None):
    path = root / "film.json"
    if cut is not None:
        if not re.fullmatch("[a-z][a-z0-9]*(-[a-z0-9]+)*", cut):
            raise ValueError("Use a cut name in kebab-case")
        path = root / "edits" / f"{cut}.json"
        legacy = root / "cuts" / f"{cut}.json"
        if legacy.exists():
            if path.exists():
                raise ValueError("Duplicate edit in cuts/ and edits/")
            path = legacy
    return path


def read(root, cut=None):
    path = edit_path(root, cut)
    spec = _manifest(root, path)
    if type(spec.get("version")) is not int or spec.get("version") != 1 or not spec["shots"]:
        raise ValueError(f"Expected {path.name} v1 with at least one shot")
    for key in ("fps", "width", "height"):
        n = spec[key]
        if type(n) is not int or n < 1 or (key != "fps" and n % 2):
            raise ValueError(f"Invalid {key}")
    if cut is not None and (root / "film.json").is_file():
        base = _manifest(root, root / "film.json")
        for key in ("direction", "voices", "mode", "purpose", "delivery"):
            if key not in spec and key in base:
                spec[key] = base[key]
        if "silent" in base and not (spec.get("audio") or spec.get("mix")):
            spec.setdefault("silent", base["silent"])
    # The lean render worker ships only this reader and a stripped recipe.
    if "mode" in spec or "purpose" in spec or (root / ".filmkit/project.json").exists():
        from filmkit.pipeline.policy import resolve_mode

        resolve_mode(root, spec)
    if "silent" in spec and type(spec["silent"]) is not bool:
        raise ValueError("Use a boolean for silent")
    if spec.get("silent") and (
        spec.get("audio") or spec.get("mix") or any("speech" in s for s in spec["shots"])
    ):
        raise ValueError("A silent film cannot include audio, mix or speech")
    if "delivery" in spec:
        from .specification import delivery

        delivery(spec)
    if "direction" in spec or "voices" in spec or any("camera" in s or "acting" in s for s in spec["shots"]):
        from .direction import validate

        validate(spec)
    seen = set()
    for shot in spec["shots"]:
        name = shot["id"]
        if not re.fullmatch(r"(?:[a-z]|[0-9]+-[a-z])[a-z0-9-]*", name) or name in seen:
            raise ValueError(f"Invalid or duplicate id: {name}")
        seen.add(name)
        if design_base(shot):
            if set(shot) & {"plate", "inputs", "render", "crop", "camera", "speech", "simulation", "proxy"}:
                raise ValueError(
                    "Base designs are already in output coordinates and require no other picture source"
                )
        elif "plate" in shot:
            if (
                not isinstance(shot["plate"], str)
                or not shot["plate"].strip()
                or "inputs" in shot
                or "render" in shot
                or "simulation" in shot
            ):
                raise ValueError("Expected a plate folder without Blender inputs or render settings")
        elif not shot.get("inputs"):
            raise ValueError(f"Missing visual inputs: {name}")
        elif "render" in spec or "render" in shot:
            render_settings(spec, shot)
        a, b = shot["in"], shot["out"]
        if type(a) is not int or type(b) is not int or not 0 <= a < b:
            raise ValueError(f"Invalid range: {name}")
        if "expressions" in shot:
            from .acting import expression_tracks

            if design_base(shot) or "plate" in shot:
                raise ValueError("Author expression curves on a 3D shot")
            expression_tracks(shot)
        if not shot["beat"].strip():
            raise ValueError(f"Missing visual inputs or beat: {name}")
    output_size(spec)
    return spec


def controls(root, spec, shot, timeline=None):
    """Only controls that change the pixels belong to the render identity."""
    result = {}
    if "expressions" in shot:
        from .acting import expression_tracks

        result["expressions"] = expression_tracks(shot)
    if "simulation" in shot:
        from .simulation import verify

        result["simulation"] = verify(root, spec, shot)
    if "camera" in shot and "plate" not in shot:
        from .direction import camera_parameters

        result["camera"] = camera_parameters(shot["camera"])
    if "speech" in shot:
        from .lips import tracks

        result["speech"] = tracks(root, spec, shot, timeline)
    return result


def bake_stamps(root, spec, shot):
    return {k: digest(v) for k, v in controls(root, spec, shot).items()}


def snapshot(root, spec, timeline=None):
    files = {}

    def key(rel):
        if rel not in files:
            files[rel] = fingerprint(root / Path(rel).expanduser())
        return files[rel]

    from .layers import signature

    common = [spec[k] for k in ("fps", "width", "height")]
    shots = {}
    for shot in spec["shots"]:
        deps = {p: key(p) for p in visual_inputs(spec, shot)}
        settings = (
            "design" if design_base(shot) else "plate" if "plate" in shot else render_settings(spec, shot)
        )
        identity = [common + [settings], deps]
        if settings_used := controls(root, spec, shot, timeline):
            identity.append(settings_used)
        shots[shot["id"]] = [digest(identity), shot["in"], shot["out"]]
    output_size(spec)
    overlays = {
        s["id"]: signature(s, key) for s in spec["shots"] if any(k in s for k in ("layers", "grade", "crop"))
    }
    base_art = {}
    for shot in spec["shots"]:
        if "design" in shot:
            from .graphics import signature as design_signature

            name = shot["id"]
            artwork = digest(design_signature(root, spec, shot))
            overlays[name] = [overlays.get(name), artwork]
            if design_base(shot):
                base_art[name] = artwork
    if timeline:
        # Each resolved cue already identifies the source by its content hash.
        cues = [{k: v for k, v in cue.items() if k != "path"} for cue in timeline["cues"]]
        audio = digest(dict(timeline, cues=cues))
    else:
        audio = key(spec["audio"]) if spec.get("audio") else None
    result = dict(
        shots=shots,
        edit=list(shots),
        fps=spec["fps"],
        layers=overlays,
        audio=audio,
        graphics=[key(p) for p in spec.get("graphics", [])],
    )

    if "delivery" in spec:
        result["delivery"] = spec["delivery"]
    plates = [s["id"] for s in spec["shots"] if "plate" in s]
    if plates:
        result["plates"] = plates
    if bases := [s["id"] for s in spec["shots"] if design_base(s)]:
        result["design_bases"] = bases
        result["base_art"] = base_art
    return result


def changes(current, old):
    ranges, imported = [], set()
    plates = set(current.get("plates", [])) | set(current.get("design_bases", []))
    for name, (sig, a, b) in current["shots"].items():
        prior = old.get("shots", {}).get(name)
        if name in plates:
            if prior != [sig, a, b]:
                imported.add(name)
        elif not prior or sig != prior[0]:
            ranges.append((name, a, b))
        else:
            if a < prior[1]:
                ranges.append((name, a, min(b, prior[1])))
            if b > prior[2]:
                ranges.append((name, max(a, prior[2]), b))
    frames = sum(b - a for _, a, b in ranges)
    now, prior = current.get("layers", {}), old.get("layers", {})
    composite = sorted(k for k in now.keys() | prior.keys() if now.get(k) != prior.get(k))
    if current.get("delivery", {}).get("profile") != old.get("delivery", {}).get("profile"):
        imported.update(current["shots"])
    return dict(
        visual_ranges=ranges,
        frames=frames,
        composite_shots=sorted(imported.union(composite)),
        edit_changed=any(current[k] != old.get(k) for k in ("edit", "shots")),
        audio_changed=current["audio"] != old.get("audio"),
        delivery_changed=current.get("delivery") != old.get("delivery"),
        graphics_changed=bool(composite) or current["graphics"] != old.get("graphics", []),
    )
