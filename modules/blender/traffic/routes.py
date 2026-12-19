"""Directed street paths and deterministic one-lane queues. Metres, seconds, local XY."""

import itertools
from bisect import bisect_right
from dataclasses import dataclass
from math import atan2, ceil, cos, hypot, isfinite, pi, sin, sqrt, tan, tau


def _unit(a, b):
    length = hypot(b[0] - a[0], b[1] - a[1])
    if length < 0.001:
        raise ValueError("Duplicate lane point")
    return (b[0] - a[0]) / length, (b[1] - a[1]) / length, length


def _rounded(points, offset, radius):
    """Tangent arcs clip bends. Reject reversals and corners too tight for a car."""
    segments = [_unit(a, b) for a, b in itertools.pairwise(points)]
    x, y, _ = segments[0]
    yield [(points[0][0] - offset * y, points[0][1] + offset * x)], None
    for (px, py), (x, y, a), (u, v, b) in zip(points[1:-1], segments, segments[1:]):
        delta = atan2(x * v - y * u, x * u + y * v)
        if abs(delta) < 0.0001:
            continue
        sign = 1 if delta > 0 else -1
        trim = min(0.48 * min(a, b), radius * tan(abs(delta) / 2))
        centre_r = trim / tan(abs(delta) / 2)
        lane_r = centre_r - sign * offset
        if abs(delta) > 2.9 or lane_r < 3.6:
            raise ValueError("Bend too tight for a car. Check the junction and resample GIS points.")
        cx, cy = px - trim * x - sign * y * centre_r, py - trim * y + sign * x * centre_r
        steps = max(1, ceil(abs(delta) * 48))
        arc = []
        for i in range(steps + 1):
            angle = delta * i / steps
            arc.append(
                (
                    cx + sign * lane_r * (x * sin(angle) + y * cos(angle)),
                    cy + sign * lane_r * (y * sin(angle) - x * cos(angle)),
                )
            )
        yield arc, lane_r
    u, v, _ = segments[-1]
    yield [(points[-1][0] - offset * v, points[-1][1] + offset * u)], None


class Route:
    def __init__(self, points, *, offset=0.0, radius=8.0):
        points = [tuple(p) for p in points]
        if (
            len(points) < 2
            or any(len(p) != 2 or not all(map(isfinite, p)) for p in points)
            or not all(map(isfinite, (radius, offset)))
            or radius <= 0
        ):
            raise ValueError("Expected finite XY street points, offset and positive turn radius")
        self.points, self.distances, self.bends = [], [], []
        self.length = 0.0
        for part, bend_radius in _rounded(points, offset, radius):
            start = len(self.points)
            for point in part:
                if self.points:
                    self.length += _unit(self.points[-1], point)[2]
                self.distances.append(self.length)
                self.points.append(point)
            if bend_radius is not None:
                self.bends.append((self.distances[start], self.length, bend_radius))

    @classmethod
    def from_path(cls, path, *, reverse=False, left_hand=True, offset=None, radius=8.0):
        """Take a projected filmkit.geo path. Offset is positive to the driver's left."""
        return cls.from_chain([(path, reverse)], left_hand=left_hand, offset=offset, radius=radius)

    @classmethod
    def from_chain(cls, segments, *, left_hand=True, offset=None, radius=8.0):
        """Join the selected (GIS path, reverse) legs without guessing turns at junctions."""
        points, modes, widths = [], set(), []
        for path, reverse in segments:
            leg, directed, width = cls._leg(path, reverse)
            if len(leg) < 2:
                raise ValueError("Incomplete route segment")
            if points and hypot(points[-1][0] - leg[0][0], points[-1][1] - leg[0][1]) > 0.01:
                raise ValueError("Road endpoints must connect in the selected direction")
            points.extend(leg[1:] if points else leg)
            modes.add(directed)
            widths.append(width)
        if not widths:
            raise ValueError("Select at least one road segment")
        width = min(widths)
        if offset is None:
            if len(modes) > 1:
                raise ValueError("Choose the lane offset for a change of road directionality")
            offset = 0 if True in modes else width / 4 * (1 if left_hand else -1)
        if abs(offset) + 1.15 > width / 2:
            raise ValueError("Lane centre or width leaves no room for a car")
        return cls(points, offset=offset, radius=radius)

    @staticmethod
    def _leg(path, reverse):
        road = path.get("highway")
        if road not in {
            "motorway",
            "trunk",
            "primary",
            "secondary",
            "tertiary",
            "unclassified",
            "residential",
            "service",
            "living_street",
        }:
            raise ValueError("Check vehicle access for this road")
        one = str(path.get("oneway")).lower()
        if one not in ("none", "no", "0", "false", "yes", "1", "true", "-1"):
            raise ValueError("Resolve conditional traffic direction before routing")
        directed = one in ("yes", "1", "true", "-1")
        if directed and reverse:
            raise ValueError("Cannot reverse one-way traffic")
        width = path["width"]
        if not isfinite(width) or width < 2.4:
            raise ValueError("Road too narrow for a car")
        points = path["points"]
        return (points[::-1] if reverse or one == "-1" else points), directed, width

    def _point(self, distance):
        i = min(bisect_right(self.distances, distance), len(self.points) - 1)
        ratio = (distance - self.distances[i - 1]) / (self.distances[i] - self.distances[i - 1])
        return tuple(a + (b - a) * ratio for a, b in zip(self.points[i - 1], self.points[i]))

    def _heading(self, distance):
        x, y = self._point(max(0.0, distance - 0.24))
        u, v = self._point(min(self.length, distance + 0.24))
        return atan2(x - u, v - y)

    def sample(self, distance):
        """Return X, Y, yaw from +Y, and signed curvature in inverse metres."""
        if not 0 <= distance <= self.length:
            raise ValueError("Station outside route")
        a, b = max(0.0, distance - 0.8), min(self.length, distance + 0.8)
        angle = (self._heading(b) - self._heading(a) + pi) % tau - pi
        return *self._point(distance), self._heading(distance), angle / (b - a)


@dataclass(frozen=True)
class Vehicle:
    start: float
    cruise: float
    speed: float = 0.0
    length: float = 4.6


@dataclass(frozen=True)
class Crossing:
    distance: float
    first: int
    stop: int
    width: float = 3.0


@dataclass(frozen=True)
class Sample:
    frame: int
    distance: float
    speed: float
    acceleration: float


def _advance(v, limit, available, dt, boost, brake):
    # Keep enough road for a full stop even after this frame's acceleration.
    if available + 1e-7 < v * v / (2 * brake):
        raise ValueError("Insufficient stopping distance. Signal earlier or reduce initial speed.")
    minimum = max(0.0, v - brake * dt)
    if available < v * dt / 2:
        return v * v / (2 * brake), 0.0
    half = brake * dt / 2
    safe = sqrt(half * half + 2 * brake * (available - v * dt / 2)) - half
    end = max(minimum, min(limit, v + boost * dt, safe))
    return (v + end) * dt / 2, end


def queue(
    route,
    vehicles,
    first,
    stop,
    fps,
    *,
    crossings=(),
    gap=2.0,
    headway=1.1,
    acceleration=1.8,
    brake=3.0,
    lateral=2.1,
):
    """Produce sample lists by ID. Stations measure car centres along the lane."""
    settings = (fps, gap, headway, acceleration, brake, lateral)
    if (
        not vehicles
        or first >= stop
        or min(settings) <= 0
        or not all(map(isfinite, settings))
        or type(first) is not int
        or type(stop) is not int
    ):
        raise ValueError("Invalid queue or clock")
    crossings = tuple(crossings)
    for line in crossings:
        if (
            not (0 < line.distance < line.distance + line.width <= route.length and line.first < line.stop)
            or type(line.first) is not int
            or type(line.stop) is not int
        ):
            raise ValueError("Crossing needs a positive window and width on this route")
    ordered = sorted(vehicles.items(), key=lambda pair: -pair[1].start)
    traces = {}
    rear = route.length + gap
    for name, car in ordered:
        if (
            not all(map(isfinite, vars(car).values()))
            or not 0 <= car.speed <= car.cruise
            or min(car.length, car.cruise) <= 0
            or car.start < car.length / 2
            or car.start + car.length / 2 + gap > rear + 1e-8
        ):
            raise ValueError(f"Invalid speed, bounds or spacing at {name}")
        rear = car.start - car.length / 2
        traces[name] = [Sample(first, car.start, car.speed, 0.0)]
    dt = 1 / fps
    for frame in range(first, stop):
        leader = None
        for name, car in ordered:
            prev = traces[name][-1]
            s, v = prev.distance, prev.speed
            front = s + car.length / 2
            limit = car.cruise
            available = route.length - front
            # Approach each arc at a speed compatible with the lateral acceleration limit.
            for entry, exit_at, radius in route.bends:
                if s - car.length / 2 > exit_at:
                    continue
                speed_cap = sqrt(lateral * radius)
                if front < entry:
                    available = min(available, entry - front + speed_cap**2 / (2 * brake))
                else:
                    if v > speed_cap + 1e-7:
                        raise ValueError(f"{name} starts too fast in a bend")
                    limit = min(limit, speed_cap)
            for line in crossings:
                if line.first <= frame < line.stop and s - car.length / 2 < line.distance + line.width:
                    if front > line.distance + 1e-7:
                        raise ValueError(f"{name} occupies crossing at frame {frame}")
                    available = min(available, line.distance - front)
            if leader is not None:
                rear, speed = leader
                space = rear - front - gap
                if space < -1e-6:
                    raise ValueError(f"Insufficient headway at {name}, frame {frame}")
                available = min(available, space + speed * speed / (2 * brake))
                limit = min(limit, max(0.0, space / headway))
            leader = s - car.length / 2, v
            if frame + 1 < stop:
                distance, next_speed = _advance(v, limit, max(0.0, available), dt, acceleration, brake)
                traces[name].append(Sample(frame + 1, s + distance, next_speed, (next_speed - v) / dt))
    return traces
