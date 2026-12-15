"""Small, escaped SVG vocabulary. Librsvg shapes the same text for review and export."""

import cmath
import math
import re
import subprocess
from functools import lru_cache
from html import escape
from xml.etree import ElementTree

from .motion import coord, number, sample


def tag(kind, body="", **attrs):
    props = "".join(
        f' {name.replace("_", "-")}="{escape(str(v), quote=True)}"'
        for name, v in attrs.items()
        if v is not None
    )
    return f"<{kind}{props}>{body}</{kind}>" if body else f"<{kind}{props}/>"


def svg(body, width, height, view):
    return tag(
        "svg",
        body,
        width=width,
        height=height,
        viewBox=view,
        xmlns="http://www.w3.org/2000/svg",
        **{"xmlns:xlink": "http://www.w3.org/1999/xlink"},
    )


def color(value):
    if not isinstance(value, str) or not re.fullmatch("#[a-fA-F0-9]{6}", value):
        raise ValueError(f"Expected #rrggbb color: {value}")
    return value


def contrast(fg, bg):
    def luminance(value):
        rgb = (v / 255 for v in bytes.fromhex(color(value)[1:]))
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
        return sum(w * v for w, v in zip((0.2126, 0.7152, 0.0722), linear))

    a, b = luminance(fg), luminance(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


@lru_cache(maxsize=1024)
def ink_box(markup, version):
    # Exporting the union with a known point at each corner gives the true ink
    # offsets from the baseline, including side bearings, accents and kerning.
    def edge(position):
        marker = tag("rect", x=position, y=position, width=1, height=1)
        frame = svg(tag("g", marker + markup, id="ink"), 1000, 1000, "0 0 1000 1000")
        bounds = subprocess.check_output(["rsvg-convert", "-f", "svg", "-i", "ink"], input=frame.encode())
        xml = ElementTree.fromstring(bounds)
        return [float(xml.get(axis)) for axis in ("width", "height")]

    return tuple([16001 - v for v in edge(16000)] + [v - 16000 for v in edge(-16000)])


class Canvas:
    def __init__(self, design, frame, findings=None):
        self.design = design
        self.w, self.h = design.width, design.height
        self.frame = frame
        self.findings = findings
        self.defs = []
        self.origin, self.factor = 0j, 1
        self.doc = sample(design.tracks, frame)
        self.camera = complex(*[number(v) for v in self.doc.get("camera", [0, 0])])

    def note(self, node, issue, detail):
        if self.findings is not None:
            key = node["id"], issue
            self.findings.setdefault(key, dict(id=key[0], frame=self.frame, issue=issue, detail=detail))

    def define(self, kind, body, **attrs):
        key = f"g{len(self.defs)}"
        self.defs.append(tag(kind, body, id=key, **attrs))
        return f"url(#{key})"

    def paint(self, fill, segment=None):
        if not isinstance(fill, dict):
            return color(fill)
        colors = fill["colors"]
        if not isinstance(colors, list) or len(colors) < 2:
            raise ValueError("Use at least two gradient colors")
        stops = "".join(
            tag("stop", offset=i / (len(colors) - 1), stop_color=color(c)) for i, c in enumerate(colors)
        )
        if segment:
            # A horizontal or vertical stroke has no two-dimensional bounding box.
            (x1, y1), (x2, y2) = segment
            return self.define(
                "linearGradient", stops, gradientUnits="userSpaceOnUse", x1=x1, x2=x2, y1=y1, y2=y2
            )
        angle = number(fill.get("angle", 0))
        return self.define("linearGradient", stops, gradientTransform=f"rotate({angle} .5 .5)")

    def filter(self, radius):
        if radius:
            return self.define(
                "filter",
                tag("feGaussianBlur", stdDeviation=number(radius, 0, 300)),
                x="-50%",
                y="-50%",
                width="200%",
                height="200%",
            )

    def _text_check(self, node, box, size, fill):
        left, top, right, bottom = self.design.safe
        a, b, c, d = box
        points = [self.origin + self.factor * complex(x, y) for x in (a, c) for y in (b, d)]
        if any(not (left <= z.real <= right and top <= z.imag <= bottom) for z in points):
            self.note(node, "overflow", "Text extends outside the safe area")
        pixels = size * abs(self.factor) * self.design.scale
        if size * abs(self.factor) < 32:
            self.note(node, "small_type", f"{pixels:.1f}px at output size, under 3.2% of short side")
        bg = node.get("against", self.design.against or self.doc.get("background"))
        if not isinstance(bg, str) or not isinstance(fill, str):
            self.note(node, "check_background", "Inspect text on the actual background")
            return
        ratio = contrast(fill, bg)
        minimum = 3 if pixels >= (18.67 if node.get("weight", 400) >= 700 else 24) else 4.5
        if ratio < minimum:
            self.note(node, "contrast", f"{ratio:.2f}:1 below {minimum}:1 on declared background")

    def text(self, node, label, x=0, y=0, *, size=None, fill=None, anchor=None, spans=None):
        if not isinstance(label, str) or not label.strip() or "\n" in label:
            raise ValueError(f"Expected a non-empty text line: {node['id']}")
        face = self.design.faces[node["face"]]
        for cp in set(map(ord, label)):
            if not any(a <= cp <= b for a, b in self.design.glyphs[node["face"]]):
                raise ValueError(f"{face['family']} missing glyph U+{cp:04X} in {node['id']}")
        anchor = anchor or node.get("anchor", "start")
        if anchor not in ("start", "middle", "end"):
            raise ValueError("Expected text anchor start, middle or end")
        size = number(size if size is not None else node.get("size", 64), 1, 3000)
        style = dict(
            font_family=face["family"],
            font_size=size,
            font_weight=node.get("weight", 400),
            letter_spacing=number(node.get("tracking", 0)),
            text_anchor=anchor,
            **{"xml:space": "preserve"},
        )
        fill = fill or node.get("fill", "#ffffff")
        body = spans if spans is not None else escape(label)
        if self.findings is not None:
            box = ink_box(tag("text", body, **style), face["file"])
            self._text_check(node, (box[0] + x, box[1] + y, box[2] + x, box[3] + y), size, fill)
        return tag("text", body, x=x, y=y, fill=self.paint(fill), **style)

    def draw(self, node):
        from .components import component

        if not node["in"] <= self.frame < node["out"]:
            return ""
        opacity = max(0, min(1, number(node.get("opacity", 1))))
        scale = number(node.get("scale", 1))
        if not opacity or not scale:
            return ""
        offset = complex(coord(node.get("x", 0), self.w), coord(node.get("y", 0), self.h))
        offset -= self.camera * number(node.get("depth", 0))
        angle = number(node.get("rotate", 0))
        transform = f"translate({offset.real} {offset.imag}) rotate({angle}) scale({scale})"
        previous = self.origin, self.factor
        self.origin += self.factor * offset
        self.factor *= cmath.rect(scale, math.radians(angle))
        body = component(self, node)
        self.origin, self.factor = previous
        attrs = dict(transform=transform, opacity=opacity, filter=self.filter(node.get("blur")))
        if "clip" in node:
            x, y, w, h = [number(v) for v in node["clip"]]
            attrs["clip_path"] = self.define("clipPath", tag("rect", x=x, y=y, width=w, height=h))
        if "matte" in node:
            matte = node["matte"]
            mask = tag(
                "path",
                d=matte["d"],
                fill="white",
                opacity=number(matte.get("opacity", 1), 0, 1),
                filter=self.filter(matte.get("feather")),
            )
            attrs["mask"] = self.define("mask", mask)
        return tag("g", body, **attrs)

    def markup(self):
        body = ""
        if "background" in self.doc:
            body = tag("rect", width=self.w, height=self.h, fill=self.paint(self.doc["background"]))
        body += "".join(self.draw(n) for n in self.doc["nodes"])
        return svg(tag("defs", "".join(self.defs)) + body, *self.design.size, f"0 0 {self.w} {self.h}")
