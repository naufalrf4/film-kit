"""Keyframes sampled on the cut's local clock. Stop frames are exclusive."""

import math
from dataclasses import dataclass
from fractions import Fraction

from filmkit.timeline import RATE, named_cues


def number(value, low=-1e6, high=1e6):
    if type(value) not in (float, int) or not low <= value <= high:
        raise ValueError(f"Expected a number between {low} and {high}: {value}")
    return value


def coord(value, span):
    if isinstance(value, str) and value.endswith("%"):
        return number(float(value[:-1])) * span / 100
    return number(value)


def ease(t, curve):
    if curve == "linear":
        return t
    if curve == "hold":
        return int(t >= 1)
    if curve == "smooth":
        return t * t * (3 - 2 * t)
    if curve == "in":
        return t**3
    if curve == "out":
        return 1 - (1 - t) ** 3
    if curve == "anticipate":
        return t * t * (2.5 * t - 1.5)
    if curve == "overshoot":
        return 1 - ease(1 - t, "anticipate")
    if curve == "spring":
        return 1 - (1 - t) ** 3 * math.cos(t * math.tau * 1.5)
    raise ValueError(f"Unknown easing: {curve}")


def blend(a, b, t):
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [blend(x, y, t) for x, y in zip(a, b)]
    if isinstance(a, str) and isinstance(b, str):
        if a.endswith("%") and b.endswith("%"):
            return f"{blend(float(a[:-1]), float(b[:-1]), t)}%"
        if a.startswith("#") and b.startswith("#") and len(a) == len(b) == 7:
            rgb = zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]), strict=True)
            return "#" + bytes(max(0, min(255, round(blend(x, y, t)))) for x, y in rgb).hex()
    return number(a) + (number(b) - a) * t


@dataclass(frozen=True)
class Track:
    keys: tuple

    def sample(self, frame):
        start, value, _ = self.keys[0]
        if frame <= start:
            return value
        for end, target, curve in self.keys[1:]:
            if frame < end:
                return blend(value, target, ease((frame - start) / (end - start), curve))
            start, value = end, target
        return value


def sample(value, frame):
    if isinstance(value, Track):
        return value.sample(frame)
    if isinstance(value, dict):
        return {k: sample(v, frame) for k, v in value.items()}
    if isinstance(value, list):
        return [sample(v, frame) for v in value]
    return value


class Clock:
    def __init__(self, root, spec, shot):
        self.root, self.spec, self.shot = root, spec, shot
        self.frames = shot["out"] - shot["in"]
        self.used = {}
        self.cues = None

    def _cue(self, name, edge):
        if not self.spec.get("mix") or edge not in ("start", "end"):
            raise ValueError("Cue times require a mix and edge start or end")
        if self.cues is None:
            # Preview and finish may already have attached the rendered mix as audio.
            cues = named_cues(self.root, dict(self.spec, audio=None))
            self.cues = {cue["id"]: cue for cue in cues if cue["id"]}
        if name not in self.cues:
            raise ValueError(f"Unknown cue: {name}")
        cue = self.cues[name]
        origin = 0
        for shot in self.spec["shots"]:
            if shot["id"] == self.shot["id"]:
                break
            origin += shot["out"] - shot["in"]
        samples = cue["start"] + (cue["length"] if edge == "end" else 0)
        frame = round(Fraction(samples * self.spec["fps"], RATE)) - origin
        self.used[f"{name}.{edge}"] = frame
        return frame

    def time(self, value):
        if type(value) is int:
            return value
        if not isinstance(value, dict) or type(value.get("offset", 0)) is not int:
            raise ValueError(f"Expected an integer frame or cue: {value}")
        if "cue" in value and set(value) <= {"cue", "edge", "offset"}:
            frame = self._cue(value["cue"], value.get("edge", "start"))
        elif "mark" in value and set(value) <= {"mark", "offset"}:
            marks = {"end": self.frames, "reveal": self.shot.get("story", {}).get("reveal")}
            frame = marks.get(value["mark"])
            if type(frame) is not int:
                raise ValueError(f"Unknown shot mark: {value['mark']}")
            self.used[value["mark"]] = frame
        else:
            raise ValueError(f"Invalid time reference: {value}")
        return frame + value.get("offset", 0)

    def compile(self, value):
        if isinstance(value, list):
            return [self.compile(v) for v in value]
        if not isinstance(value, dict):
            return value
        if "keys" not in value:
            return {k: self.compile(v) for k, v in value.items()}
        if set(value) != {"keys"} or not isinstance(value["keys"], list) or len(value["keys"]) < 2:
            raise ValueError("Expected keys with at least two keyframes")
        keys = []
        for row in value["keys"]:
            if not isinstance(row, list) or len(row) not in (2, 3) or not keys and len(row) == 3:
                raise ValueError("Use [frame, value] then [frame, value, optional easing]")
            frame = self.time(row[0])
            if not 0 <= frame <= self.frames or keys and frame <= keys[-1][0]:
                raise ValueError("Keep keys in increasing order within the shot")
            curve = row[2] if len(row) == 3 else "linear"
            ease(0, curve)
            if keys:
                blend(keys[-1][1], row[1], 0)
            keys.append((frame, row[1], curve))
        return Track(tuple(keys))
