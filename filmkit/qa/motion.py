"""Physics checks in local metres. Inputs are measured poses, never rendering receipts."""

from dataclasses import dataclass
from math import cos, hypot, isfinite, sin


@dataclass(frozen=True)
class Body:
    """Centre and extent of one ground-plane footprint, yaw from +Y towards -X."""

    x: float
    y: float
    yaw: float
    width: float
    length: float

    def __post_init__(self):
        if min(self.width, self.length) <= 0 or not all(map(isfinite, vars(self).values())):
            raise ValueError("Expected a finite footprint with positive dimensions")


def overlap(a, b):
    """Separating axes of two oriented rectangles. Touching edges are allowed."""
    dx, dy = b.x - a.x, b.y - a.y
    c, s = abs(cos(b.yaw - a.yaw)), abs(sin(b.yaw - a.yaw))
    for base, other in ((a, b), (b, a)):
        right, front = cos(base.yaw), sin(base.yaw)
        if 2 * abs(dx * right + dy * front) >= base.width + c * other.width + s * other.length:
            return False
        if 2 * abs(-dx * front + dy * right) >= base.length + s * other.width + c * other.length:
            return False
    return True


def collisions(bodies):
    """Scan nearby footprints only. Pass a separate mapping per elevation or deck."""
    active = []
    bounds = [(b.x - 0.5 * hypot(b.width, b.length), n, b) for n, b in bodies.items()]
    for left, name, body in sorted(bounds, key=lambda item: item[0]):
        radius = body.x - left
        active = [(n, b, r) for n, b, r in active if left < b.x + r]
        for other, candidate, distance in active:
            if abs(body.y - candidate.y) < distance + radius and overlap(candidate, body):
                yield tuple(sorted((other, name)))
        active.append((name, body, radius))


def wheel_error(previous, current, radius):
    """Absolute travel mismatch for a forward-rolling wheel with unwrapped X rotation."""
    x, y, angle = previous
    u, v, next_angle = current
    if radius <= 0 or not all(map(isfinite, (x, y, angle, u, v, next_angle, radius))):
        raise ValueError("Invalid wheel measurement")
    return abs(hypot(u - x, v - y) + (next_angle - angle) * radius)


def contacts(samples, ground, *, slip=0.008, height=0.005):
    """Read (frame, {foot: (x, y, min_z, planted)}) at every frame of a walk."""
    if not all(map(isfinite, (ground, slip, height))) or min(slip, height) < 0:
        raise ValueError("Invalid ground or tolerance")
    count, max_slip, max_height = 0, 0.0, 0.0
    anchors, issues, landings = {}, [], []
    last = labels = None
    for frame, feet in samples:
        if type(frame) is not int or (last is not None and frame != last + 1):
            raise ValueError("Expected consecutive frames")
        if labels is not None and labels != set(feet):
            raise ValueError("Use the same foot IDs in every frame")
        labels = set(feet)
        last = frame
        count += 1
        if not feet or not any(v[3] for v in feet.values()):
            raise ValueError("A walking frame requires at least one supporting foot")
        for name, (x, y, z, stance) in feet.items():
            if not all(map(isfinite, (x, y, z))) or type(stance) is not bool:
                raise ValueError("Invalid sole sample")
            if stance:
                # Support already in progress on the first sample has no known impact.
                if count > 1 and name not in anchors:
                    landings.append(dict(frame=frame, foot=name, position=[x, y, z]))
                a, b = anchors.setdefault(name, (x, y))
                drift = hypot(x - a, y - b)
                max_slip = max(max_slip, drift)
                if drift > slip:
                    issues.append({"frame": frame, "object": name, "type": "foot_slip", "metres": drift})
            else:
                anchors.pop(name, None)
            error = z - ground
            if stance or error < 0:
                max_height = max(max_height, abs(error))
                if abs(error) > height:
                    kind = "floating" if error > 0 else "penetration"
                    issues.append({"frame": frame, "object": name, "type": kind, "metres": error})
    if not count:
        raise ValueError("No contact frames")
    return {
        "frames": count,
        "landings": landings,
        "max_slip_m": max_slip,
        "max_ground_error_m": max_height,
        "issues": issues,
    }
