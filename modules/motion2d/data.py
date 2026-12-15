"""Charts, linked points and north-up routes. Inputs are the author's own data."""

import math

from filmkit.geo import projection

from .components import box, path
from .motion import number
from .vector import tag


def chart(c, n):
    w, h = box(c, n)
    rows = n["rows"]
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("Expected at least two chart rows [label, value]")
    size = number(n.get("size", 38), 1)
    values = [number(value, 0) for _, value in rows]
    peak = number(n.get("max", max(values)), max(values))
    if not peak:
        raise ValueError("Use a positive chart maximum")
    t = max(0, min(1, number(n.get("progress", 1))))
    accent = c.paint(n["accent"])
    result = ""
    if n.get("style", "bars") == "bars":
        gap = h / len(rows)
        for i, (label, value) in enumerate(rows):
            y = i * gap
            result += c.text(n, label, y=y, size=size)
            result += c.text(n, f"{value:g}" + n.get("unit", ""), x=w, y=y, size=size, anchor="end")
            result += tag(
                "rect",
                y=y + size * 0.35,
                width=w * t * value / peak,
                height=number(n.get("thickness", size * 0.55), 1),
                fill=accent,
            )
    elif n["style"] == "line":
        points = [(i * w / (len(values) - 1), h * (1 - value / peak)) for i, value in enumerate(values)]
        result += path(c, dict(points=points, stroke=n["accent"], width=n.get("thickness", 5), trim=t))
        length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        passed = 0
        for i, ((x, y), (label, value)) in enumerate(zip(points, rows)):
            if i:
                passed += math.dist(points[i - 1], points[i])
            result += c.text(n, label, x, h + 1.5 * size, size=size, anchor="middle")
            if passed <= t * length:
                result += tag("circle", cx=x, cy=y, r=size / 4, fill=accent)
                result += c.text(
                    n, f"{value:g}" + n.get("unit", ""), x, y - size / 2, size=size, anchor="middle"
                )
    else:
        raise ValueError("Choose chart style bars or line")
    return result


def diagram(c, n):
    parts = [(label, number(x), number(y)) for label, x, y in n["items"]]
    links = ""
    for a, b in n["links"]:
        if any(type(v) is not int or not 0 <= v < len(parts) for v in (a, b)):
            raise ValueError("Diagram link outside item list")
        links += path(
            c, dict(points=[parts[a][1:], parts[b][1:]], stroke=n["accent"], width=n.get("width", 4))
        )
    size = number(n.get("size", 38), 1)
    for label, x, y in parts:
        links += tag("circle", cx=x, cy=y, r=size * 0.29, fill=c.paint(n["accent"]))
        links += c.text(n, label, x, y - size * 0.6, size=size, anchor="middle")
    return links


def route(c, n):
    w, h = box(c, n)
    project = projection(*n["origin"])
    points = [project(point) for point in n["lonlat"]]
    if len(points) < 2:
        raise ValueError("Expected at least two route coordinates")
    east, north = zip(*points)
    west, top = min(east), max(north)
    dx, dy = max(east) - west, top - min(north)
    if not dx and not dy:
        raise ValueError("Empty route")
    k = min(w / dx if dx else math.inf, h / dy if dy else math.inf)
    x0, y0 = (w - dx * k) / 2, (h - dy * k) / 2
    line = [(x0 + k * (x - west), y0 + k * (top - y)) for x, y in points]
    result = path(
        c, dict(points=line, stroke=n["accent"], width=n.get("width", 10), trim=n.get("progress", 1))
    )
    size = number(n.get("size", 38), 1)
    for i, label in n.get("labels", []):
        if type(i) is not int or not 0 <= i < len(line):
            raise ValueError("Route label outside coordinate list")
        x, y = line[i]
        result += tag("circle", cx=x, cy=y, r=size * 0.35, fill=c.paint(n["accent"]))
        result += c.text(n, label, x, y - size * 0.65, size=size, anchor="middle")
    return result
