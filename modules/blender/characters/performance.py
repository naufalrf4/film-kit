"""Deterministic, frame-addressable acting cues. Positive gaze is actor-left and up."""

from math import isfinite, sin, tau
from random import Random


def _ease(t):
    u = max(0, min(1, t))
    return u * u * (3 - 2 * u)


def stride_time(t, duration, phase):
    """Warp root and feet together. Bound the speed change and preserve both endpoints."""
    if phase is None or duration <= 0 or t <= 0 or t >= duration:
        return t

    def drift(x):
        return 0.015 * sin(2.7 * x + phase) + 0.005 * sin(5.1 * x - phase)

    return t + drift(t) - drift(0) - (drift(duration) - drift(0)) * t / duration


class Performance:
    """Sample a reaction without resetting the previous pose when a new cue arrives."""

    def __init__(self, first, stop, fps, *, seed=0, gaze=(), shifts=(), nods=(), blinks=None, darts=()):
        if any(type(n) is not int for n in (first, stop, fps, seed)) or first < 0 or stop <= first or fps < 8:
            raise ValueError("Expected an integer performance interval, fps and seed")
        self.first, self.stop, self.fps = first, stop, fps
        rng = Random(seed)
        self.phase = rng.random() * tau
        self.bias = rng.uniform(-0.085, 0.085)
        self.period = rng.uniform(3.25, 4.9)

        def events(rows, columns):
            previous = first - 1
            result = []
            for row in rows:
                if not isinstance(row, (tuple, list)) or len(row) != columns + 1:
                    raise ValueError("Expected a frame and one value per axis")
                at, *values = row
                if type(at) is not int or not previous < at < stop:
                    raise ValueError("Expected increasing frames inside the performance")
                if any(type(v) not in (int, float) or not isfinite(v) or abs(v) > 1 for v in values):
                    raise ValueError("Expected an acting intensity within [-1, 1]")
                result.append((at, *values))
                previous = at
            return result

        self.gaze = events(gaze, 2)
        self.darts = events(darts, 2)
        self.shifts = events(shifts, 1)
        self.nods = events(nods, 1)
        if blinks is None:
            blinks = []
            frame = first + round(fps * rng.uniform(0.65, 2.6))
            while frame < stop:
                blinks.append(frame)
                frame += round(fps * rng.uniform(2.2, 5.2))
        self.blinks = [row[0] for row in events(((at,) for at in blinks), 0)]

    def pose(self, frame):
        if type(frame) is not int or not self.first <= frame < self.stop:
            raise ValueError("Frame outside the performance")
        t = (frame - self.first) / self.fps

        def track(cues, axis, delay, duration):
            value = 0.0
            for cue in cues:
                at = cue[0]
                if at > frame:
                    break
                blend = 1 if at == self.first else _ease(((frame - at) / self.fps - delay) / duration)
                value += (cue[axis] - value) * blend
            return value

        eyes = [track(self.gaze, i, 0, 0.068) for i in (1, 2)]
        x, y = [track(self.gaze, i, 0.07, 0.24) for i in (1, 2)]
        body = track(self.gaze, 1, 0.18, 0.36)
        weight = track(self.shifts, 1, 0, 0.49)
        breath = sin(t * tau / self.period + self.phase)
        nod = sum(
            v * (_ease((frame - at) / self.fps / 0.13) - _ease(((frame - at) / self.fps - 0.13) / 0.24))
            for at, v in self.nods
        )
        blink = max(
            (1 - _ease(abs(frame - at) / self.fps / (0.069 if frame < at else 0.116)) for at in self.blinks),
            default=0,
        )
        # A short refixation stays in the eye layer. Do not chase it with the neck.
        look = [0.82 * eyes[0] - 0.57 * x, 0.76 * eyes[1] - 0.48 * y]
        for at, dx, dy in self.darts:
            dt = (frame - at) / self.fps
            if 0 < dt < 0.20:
                dart = 0.16 * (_ease(dt / 0.046) - _ease((dt - 0.089) / 0.11))
                look[0] += dart * dx
                look[1] += dart * dy
        return dict(
            look=tuple(max(-1, min(1, v)) for v in look),
            head=(-0.22 * y + 0.12 * nod + 0.005 * breath, -0.025 * x, 0.38 * x - 0.075 * body),
            torso=(0.012 * breath, -0.036 * weight, 0.115 * body),
            blink=blink,
            weight=weight,
            breath=breath,
        )
