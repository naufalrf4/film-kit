"""Composable marks, titles, sprite cutouts and data graphics in short-side units."""

import math
import re
import unicodedata
from html import escape

from .motion import coord, ease, number
from .vector import tag


def box(c, n):
    width, height = coord(n["w"], c.w), coord(n["h"], c.h)
    if min(width, height) < 0:
        raise ValueError("Use nonnegative component dimensions")
    return width, height


def path(c, n):
    segment = None
    attrs = dict(
        fill=c.paint(n["fill"]) if "fill" in n else "none",
        stroke_width=number(n.get("width", 4), 0),
        stroke_linejoin="round",
        stroke_linecap="round",
    )
    if "points" in n:
        points = [(number(x), number(y)) for x, y in n["points"]]
        if len(points) < 2 or "d" in n:
            raise ValueError("Use path points or SVG d")
        d = "M" + " L".join(f"{x} {y}" for x, y in points)
        length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        if any(len(set(axis)) == 1 for axis in zip(*points)):
            segment = points[0], points[-1]
    else:
        d, length = n["d"], n.get("length")
    if "stroke" in n:
        attrs["stroke"] = c.paint(n["stroke"], segment)
    if "trim" in n:
        if not length or "stroke" not in n:
            raise ValueError("Use a stroke and supply length for an SVG d trim")
        progress = max(0, min(1, number(n["trim"])))
        if not progress:
            return ""
        length = number(length, 0)
        attrs["stroke_dasharray"] = f"{length * progress} {length * 1.01}"
    return tag("path", d=d, **attrs)


def image(c, n):
    file = c.design.images[n["file"]]
    width, height = box(c, n)
    cols, rows = n.get("grid", [1, 1])
    if any(type(v) is not int or v <= 0 for v in (cols, rows)):
        raise ValueError("Expected positive integer sprite grid [columns, rows]")
    index = math.floor(number(n.get("index", 0), 0))
    if index >= cols * rows:
        raise ValueError("Sprite index outside grid")
    attrs = {"xlink:href": file}
    if n["type"] == "sprite":
        attrs["preserveAspectRatio"] = "none"
    tile = tag("image", width=width * cols, height=height * rows, **attrs)
    view = f"{index % cols * width} {index // cols * height} {width} {height}"
    return tag("svg", tile, width=width, height=height, viewBox=view, overflow="hidden")


def kinetic(c, n):
    text = n["text"]
    if n["unit"] == "word":
        parts = re.findall(r"\S+\s*", text)
    elif n["unit"] == "letter":
        parts = []
        for char in text:
            if parts and (unicodedata.combining(char) or char.isspace()):
                parts[-1] += char
            else:
                parts.append(char)
    else:
        raise ValueError("Expected kinetic unit word or letter")
    duration, stagger = number(n.get("duration", 8), 1), number(n.get("stagger", 2), 0)
    if duration + (len(parts) - 1) * stagger >= n["out"] - n["in"]:
        c.note(n, "short_reveal", "Last text unit never reaches full visibility")
    spans = ""
    previous = 0
    for i, part in enumerate(parts):
        t = max(0, min(1, (c.frame - n["in"] - i * stagger) / duration))
        dy = number(n.get("rise", 0)) * (1 - ease(t, n.get("ease", "out")))
        spans += tag(
            "tspan", escape(part), fill_opacity=t, dx=n.get("tracking", 0) if i else 0, dy=dy - previous
        )
        previous = dy
    return c.text(n, text, spans=spans)


def component(c, n):
    kind = n["type"]
    size = n.get("size", 64)
    if kind == "group":
        return "".join(c.draw(child) for child in n["children"])
    if kind == "shape":
        width, height = box(c, n)
        attrs = dict(
            fill=c.paint(n["fill"]) if "fill" in n else "none",
            stroke=c.paint(n["stroke"]) if "stroke" in n else "none",
            stroke_width=number(n.get("width", 4), 0),
        )
        if n.get("ellipse"):
            return tag("ellipse", cx=width / 2, cy=height / 2, rx=width / 2, ry=height / 2, **attrs)
        return tag("rect", width=width, height=height, rx=number(n.get("radius", 0), 0), **attrs)
    if kind == "path":
        return path(c, n)
    if kind in ("image", "sprite"):
        return image(c, n)
    if kind == "logo":
        return image(c, n) + c.text(n, n["text"], box(c, n)[0] + size * 0.38, (box(c, n)[1] + size * 0.7) / 2)
    if kind == "title":
        return c.text(n, n["text"])
    if kind == "kinetic":
        return kinetic(c, n)
    if kind == "lower-third":
        accent = c.paint(n["accent"])
        rule = tag("rect", x=0, y=-size * 0.8, width=size * 0.08, height=size * 1.75, fill=accent)
        return (
            rule
            + c.text(n, n["text"], size * 0.36)
            + c.text(n, n["detail"], size * 0.36, size * 0.9, size=size * 0.58)
        )
    if kind == "credits":
        return "".join(
            c.text(n, line, y=i * number(n.get("leading", size * 1.4))) for i, line in enumerate(n["lines"])
        )
    if kind == "number":
        digits = n.get("decimals", 0)
        if type(digits) is not int or not 0 <= digits <= 6:
            raise ValueError("Expected decimals in 0..6")
        value = f"{number(n['value']):.{digits}f}".replace(".", ",")
        return c.text(n, n.get("prefix", "") + value + n.get("suffix", ""))
    if kind == "transition":
        t = max(0, min(1, number(n["progress"])))
        fill = c.paint(n["fill"])
        if n.get("direction") == "iris":
            return tag("circle", cx=c.w / 2, cy=c.h / 2, r=math.hypot(c.w, c.h) / 2 * t, fill=fill)
        if n.get("direction", "right") == "right":
            return tag("rect", width=c.w * t, height=c.h, fill=fill)
        if n["direction"] == "up":
            return tag("rect", y=c.h * (1 - t), width=c.w, height=c.h * t, fill=fill)
        raise ValueError("Choose transition right, up or iris")
    if kind in ("chart", "diagram", "route"):
        from .data import chart, diagram, route

        return {"chart": chart, "diagram": diagram, "route": route}[kind](c, n)
    raise ValueError(f"Unknown graphics component: {kind}")
