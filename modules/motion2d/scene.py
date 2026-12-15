"""Resolve the chosen layout, external data, deterministic fonts and local assets."""

import base64
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree

from filmkit.plan import fingerprint, output_size

from .motion import Clock, coord

TEXT = {"title", "kinetic", "number", "lower-third", "credits", "chart", "diagram", "route", "logo"}
COMMON = set("id type x y in out depth rotate scale opacity blur clip matte".split())
TYPOGRAPHY = set("font weight size fill anchor tracking against".split())
FIELDS = {
    "title": "text",
    "kinetic": "text unit duration stagger rise ease",
    "number": "value prefix suffix decimals",
    "lower-third": "text detail accent",
    "credits": "lines leading",
    "logo": "file w h text",
    "group": "children",
    "shape": "w h fill radius ellipse stroke width",
    "path": "points d length trim fill stroke width",
    "image": "file w h",
    "sprite": "file w h grid index",
    "transition": "direction progress fill",
    "chart": "w h rows max style unit accent progress thickness",
    "diagram": "items links accent width",
    "route": "w h origin lonlat labels accent width progress",
}
WEIGHTS = ("thin", "extralight", "light", "regular", "medium", "demibold", "bold", "extrabold", "black")


def _face(family, weight):
    if not isinstance(family, str) or not re.fullmatch(r"[\w .-]+", family):
        raise ValueError(f"Expected a single installed font family: {family}")
    if type(weight) is not int or weight not in range(100, 901, 100):
        raise ValueError("Font weight must be 100, 200, …, 900")
    pattern = f"{family}:weight={WEIGHTS[weight // 100 - 1]}"
    try:
        output = subprocess.check_output(
            ["fc-match", "-f", "%{family}\\n%{file}\\n%{index}\\n%{charset}", "--", pattern], text=True
        )
    except FileNotFoundError as error:
        raise ValueError("Install Fontconfig (fc-match) for graphics") from error
    names, file, index, charset = output.split("\n")
    if family not in ("sans-serif", "serif", "monospace") and family.casefold() not in (
        name.casefold() for name in names.split(",")
    ):
        raise ValueError(f"Missing font family {family!r}, Fontconfig selected {names!r}")
    ranges = []
    for interval in charset.split():
        ends = interval.split("-")
        ranges.append((int(ends[0], 16), int(ends[-1], 16)))
    return dict(file=file, family=names.split(",")[0], index=index), ranges


def _image(path, raw):
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif raw.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif path.suffix.lower() == ".svg":
        # A self-contained vector mark cannot hide font or external file dependencies.
        svg = raw.decode("utf-8")
        if not re.search(r"<svg\b", svg) or re.search(
            r"<!|<(?:[\w-]+:)?(?:text|image|style|script|foreignObject)\b|href\s*=|@import|url\(\s*[^#]",
            svg,
            re.I,
        ):
            raise ValueError(f"Use a self-contained SVG with outlined text: {path.name}")
        try:
            ElementTree.fromstring(svg)
        except ElementTree.ParseError as error:
            raise ValueError(f"Invalid SVG: {path.name}") from error
        mime = "image/svg+xml"
    else:
        raise ValueError(f"Expected PNG, JPEG or an outlined SVG: {path.name}")
    if mime != "image/svg+xml":
        codec = "png" if mime == "image/png" else "mjpeg"
        check = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-f",
                "image2pipe",
                "-c:v",
                codec,
                "-i",
                "pipe:0",
                "-frames:v",
                "1",
                "-f",
                "null",
                "-",
            ],
            input=raw,
        )
        if check.returncode:
            raise ValueError(f"Invalid graphic: {path.name}")
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def _replace(value, tables):
    if isinstance(value, dict):
        return {k: _replace(v, tables) for k, v in value.items()}
    if isinstance(value, list):
        return [_replace(v, tables) for v in value]
    if isinstance(value, str) and value and value[0] in tables:
        if value.startswith(("$$", "@@")):
            return value[1:]
        table = tables[value[0]]
        if table is None:
            return value
        if value[1:] not in table:
            raise ValueError(f"Unknown design token or data key: {value}")
        return table[value[1:]]
    return value


class Design:
    def __init__(self, root, spec, shot, discover=False):
        self.root = root
        self.shot = shot
        self.clock = Clock(root, spec, shot)
        self.size = output_size(spec)
        self.scale = min(self.size) / 1000
        self.width, self.height = (v / self.scale for v in self.size)
        self.files, self.faces, self.images, self.glyphs = {}, {}, {}, {}
        self.contents = {}
        self.nodes = {}
        config = shot["design"]
        from filmkit.plan import design_base

        design_base(shot)
        self.mode = config["mode"]

        def include(name):
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Expected a local design asset path")
            path = root / Path(name).expanduser()
            self.files[name] = path
            return path

        def load(name):
            # Hash the exact bytes the renderer used, even if a linked file changes mid-run.
            raw = self.files[name].read_bytes()
            self.contents[name] = hashlib.sha256(raw).hexdigest()
            return raw

        def document(name):
            path = include(name)
            if discover and not path.is_file():
                return None
            result = json.loads(load(name))
            if not isinstance(result, dict):
                raise ValueError(f"Expected an object in {name}")
            return result

        raw = document(config["file"])
        if raw is None:
            return
        allowed = {"version", "tokens", "data", "layouts", "camera", "safe", "background", "against", "nodes"}
        if raw.get("version") != 1 or set(raw) - allowed or not raw.get("nodes"):
            raise ValueError("Expected design v1 with nodes and known fields")
        tables = {
            char: document(raw[field]) if field in raw else {}
            for char, field in (("$", "tokens"), ("@", "data"))
        }
        ratio = ":".join(str(v // math.gcd(*self.size)) for v in self.size)
        overrides = raw.pop("layouts", {}).get(ratio, {})
        doc = _replace(raw, tables)
        if (self.mode == "base") != ("background" in doc):
            raise ValueError("Set an opaque background for base designs only")
        self.against = doc.get("against")
        if not discover:
            margins = doc.get("safe", ["5%"] * 4)
            if not isinstance(margins, list) or len(margins) != 4:
                raise ValueError("Use safe [left, top, right, bottom]")
            left, top, right, bottom = [coord(v, s) for v, s in zip(margins, (self.width, self.height) * 2)]
            self.safe = left, top, self.width - right, self.height - bottom
            if min(left, top, right, bottom) < 0 or left >= self.safe[2] or top >= self.safe[3]:
                raise ValueError("Keep the safe area inside the frame")

        def visit(nodes):
            if not isinstance(nodes, list) or not nodes:
                raise ValueError("Expected a non-empty node list")
            for node in nodes:
                if not isinstance(node, dict) or not {"id", "type"} <= node.keys():
                    raise ValueError("Each node needs an id and type")
                name = node["id"]
                if (
                    not isinstance(name, str)
                    or not re.fullmatch("[a-z][a-z0-9-]*", name)
                    or name in self.nodes
                ):
                    raise ValueError(f"Invalid or duplicate node ID: {name}")
                change = overrides.get(name, {})
                if {"id", "type", "children"} & change.keys():
                    raise ValueError("Layouts may only override node properties")
                node.update(_replace(change, tables))
                kind = node["type"]
                if not isinstance(kind, str) or kind not in FIELDS:
                    raise ValueError(f"Unknown graphics component: {kind}")
                valid = COMMON.union(FIELDS[kind].split(), TYPOGRAPHY if kind in TEXT else ())
                if extra := node.keys() - valid:
                    raise ValueError(f"Unknown {kind} fields in {name}: {sorted(extra)}")
                self.nodes[name] = kind
                if kind == "group":
                    visit(node["children"])
                if kind in ("image", "sprite", "logo"):
                    file = node["file"]
                    if not (discover and file.startswith(("$", "@"))):
                        path = include(file)
                        if not discover and file not in self.images:
                            self.images[file] = _image(path, load(file))
                if kind in TEXT and not (discover and None in tables.values()):
                    family, weight = node.get("font", "sans-serif"), node.get("weight", 400)
                    key = f"{family}/{weight}"
                    if key not in self.faces:
                        face, glyphs = _face(family, weight)
                        self.faces[key], self.glyphs[key] = face, glyphs
                        include(face["file"])
                    node["face"] = key
                if not discover:
                    a = self.clock.time(node.get("in", 0))
                    b = self.clock.time(node.get("out", self.clock.frames))
                    if not 0 <= a < b <= self.clock.frames:
                        raise ValueError(f"Node {name} outside local shot interval")
                    node["in"], node["out"] = a, b

        visit(doc["nodes"])
        if overrides.keys() - self.nodes.keys():
            raise ValueError("Unknown layout node ID")
        if not discover:
            self.tracks = self.clock.compile(
                {k: doc[k] for k in ("camera", "nodes", "background") if k in doc}
            )

    def identity(self, renderer):
        return dict(
            renderer=renderer,
            mode=self.mode,
            size=list(self.size),
            fps=self.clock.spec["fps"],
            frames=self.clock.frames,
            times=self.clock.used,
            components=self.nodes,
            fonts=self.faces,
            files={name: self.contents.get(name) or fingerprint(path) for name, path in self.files.items()},
        )
