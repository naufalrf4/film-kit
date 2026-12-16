"""Display-referred finish and straight-alpha artwork in output pixels."""

import re
from fractions import Fraction
from pathlib import Path

from .media import check_geometry, probe
from .plan import crop_window
from .specification import check_source, delivery


def with_design(root, spec, shot):
    """Render only at composition time, leaving the original shot and its 3D identity unchanged."""
    if "design" not in shot:
        return shot, None
    from .graphics import render

    clip = render(root, spec, shot)
    if shot["design"]["mode"] == "base":
        return shot, clip
    artwork = [*shot.get("layers", []), dict(id="filmkit-design", file=str(clip.resolve()))]
    return dict(shot, layers=artwork), None


def layers(shot):
    items = shot.get("layers", [])
    if not isinstance(items, list):
        raise ValueError("Expected a layer list")
    seen = set()
    for item in items:
        if not isinstance(item, dict) or set(item) - {"id", "file", "in", "out", "at", "to", "fade"}:
            raise ValueError("Unknown layer field")
        name = item["id"]
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or name in seen:
            raise ValueError("Expected unique layer IDs per shot")
        seen.add(name)
        start, stop = item.get("in", shot["in"]), item.get("out", shot["out"])
        if type(start) is not int or type(stop) is not int or not shot["in"] <= start < stop <= shot["out"]:
            raise ValueError(f"Layer outside shot: {name}")
        at = item.get("at", [0, 0])
        end = item.get("to", at)
        fade = item.get("fade", [0, 0])
        for pair in (at, end, fade):
            if not isinstance(pair, list) or len(pair) != 2 or any(type(n) is not int for n in pair):
                raise ValueError("Use integer pairs for at, to, fade")
        if min(fade) < 0 or sum(fade) >= stop - start:
            raise ValueError("Leave at least one opaque frame in a layer")
        yield dict(
            id=name,
            file=item["file"],
            start=start - shot["in"],
            length=stop - start,
            at=list(at),
            to=list(end),
            fade=list(fade),
        )


def grade(shot):
    values = shot.get("grade", {})
    ranges = {
        "contrast": (0.5, 2),
        "saturation": (0, 2),
        "bloom": (0, 1),
        "radius": (0.5, 256),
        "threshold": (0, 1),
    }
    if not isinstance(values, dict) or set(values) - ranges.keys():
        raise ValueError("Expected grade with known controls")
    for name, value in values.items():
        low, high = ranges[name]
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError(f"Invalid grade.{name}")
    if ("radius" in values or "threshold" in values) and not values.get("bloom"):
        raise ValueError("Set bloom before specifying its radius or threshold")
    return dict(values)


def _rgb(expression):
    return "lutrgb=" + ":".join(f"{ch}='{expression}'" for ch in "rgb")


def _plate(base, values):
    """Work in planar 16-bit RGB. Grade the plate before adding any typography."""
    filters = [f"[0:v:0]{base}", "setpts=PTS-STARTPTS", "setsar=1"]
    if values:
        filters.append("format=gbrp16le")
    if "contrast" in values:
        filters.append(_rgb(f"(val-0.43*maxval)*{values['contrast']}+0.43*maxval"))
    if "saturation" in values:
        sat = values["saturation"]
        weights = (0.2126, 0.7152, 0.0722)
        matrix = [
            f"{a}{b}={weight * (1 - sat) + (sat if a == b else 0):.8f}"
            for a in "rgb"
            for b, weight in zip("rgb", weights)
        ]
        filters.append("colorchannelmixer=" + ":".join(matrix))
    glow = values.get("bloom", 0)
    if glow:
        threshold, radius = values.get("threshold", 0.68), values.get("radius", 12)
        extract = _rgb(f"max(val-{threshold}*maxval,0)")
        filters.append(
            f"split[sharp][bright];[bright]{extract},gblur=sigma={radius}[halo];"
            f"[sharp][halo]blend=all_mode=addition:all_opacity={glow}:shortest=1"
        )
    return ",".join(filters) + "[plate0]"


def signature(shot, fingerprint):
    artwork = [dict(item, file=fingerprint(item["file"])) for item in layers(shot)]
    color = grade(shot)
    if "crop" in shot:
        return dict(crop=shot["crop"], grade=color, layers=artwork)
    return dict(grade=color, layers=artwork) if color else artwork


def compose(root, spec, shot, base, post):
    """Return additional inputs and one filter graph for both animatic and delivery."""
    args = []
    if "crop" in shot:
        x, y, w, h = crop_window(spec, shot)
        base += f",crop={w}:{h}:{x}:{y}:exact=1"
    graph = [_plate(base, grade(shot))]
    fps = spec["fps"]
    last = 0
    for i, layer in enumerate(layers(shot), 1):
        path = (root / Path(layer["file"]).expanduser()).resolve(strict=True)
        info = probe(path, "-select_streams", "v:0", "-count_frames", "-show_streams")["streams"][0]
        check_geometry(info)
        if delivery(spec):
            check_source(info, path.name)
        if not info["pix_fmt"].startswith(("rgba", "bgra", "argb", "abgr", "yuva", "gbrap", "ya")):
            raise ValueError(f"Expected straight alpha: {path.name}")
        if info["codec_name"] == "png" and int(info["nb_read_frames"]) == 1:
            args.extend(["-loop", "1", "-framerate", str(fps)])
        elif (
            Fraction(info["avg_frame_rate"]) != fps
            or int(info["nb_read_frames"]) != layer["length"]
            or Fraction(info["r_frame_rate"]) != fps
        ):
            raise ValueError(f"Expected a full constant-rate layer: {path.name}")
        args.extend(["-i", str(path)])
        start, n = layer["start"], layer["length"]
        chain = [f"[{i}:v:0]trim=end_frame={n}", "format=rgba"]
        attack, release = layer["fade"]
        if attack:
            chain.append(f"fade=in:s=0:n={attack}:alpha=1")
        if release:
            chain.append(f"fade=out:s={n - release - 1}:n={release}:alpha=1")
        chain.append(f"setpts=(N+{start})/({fps}*TB)[image{i}]")
        graph.append(",".join(chain))
        t = f"clip((n-{start})/{max(n - 1, 1)},0,1)"
        coords = [f"'{a}+({b - a})*{t}*{t}*(3-2*{t})'" for a, b in zip(layer["at"], layer["to"])]
        graph.append(
            f"[plate{last}][image{i}]overlay=x={coords[0]}:y={coords[1]}:"
            f"enable='between(n,{start},{start + n - 1})':eof_action=pass:format=auto[plate{i}]"
        )
        last = i
    graph.append(f"[plate{last}]{post}[video]")
    return args + ["-filter_complex_threads", "2", "-filter_complex", ";".join(graph), "-map", "[video]"]
