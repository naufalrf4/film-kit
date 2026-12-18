"""Artist-posed wrist arcs in rig space, with independent finger curl, roll and clavicle keys."""

from bisect import bisect_right
from math import hypot, isfinite


def _slope(a, b):
    # A turn or hold must not overshoot the keyed extremum.
    return 2 * a * b / (a + b) if a * b > 0 else 0


class Gesture:
    """Keys are (frame, wrist_xyz_metres, finger_direction, roll_rad, curl_0_1, lift_rad)."""

    def __init__(self, keys):
        self.frames = []
        self.values = []
        for frame, point, direction, roll, curl, lift in keys:
            values = (*point, *direction, roll, curl, lift)
            if (
                type(frame) is not int
                or self.frames
                and self.frames[-1] >= frame
                or len(point) != 3
                or len(direction) != 3
                or not all(type(x) in (float, int) and isfinite(x) for x in values)
                or hypot(*direction) < 1e-5
                or not -0.45 <= lift <= 0.45
                or not 0 <= curl <= 1
                or abs(roll) > 3.15
            ):
                raise ValueError("Set ordered wrist keys, nonzero directions and valid curl, roll and lift")
            unit = tuple(x / hypot(*direction) for x in direction)
            if self.values and sum(a * b for a, b in zip(self.values[-1][3:6], unit)) < -0.95:
                raise ValueError("Add an intermediate finger direction for a turn near 180 degrees")
            self.frames.append(frame)
            self.values.append((*point, *unit, roll, curl, lift))
        if len(self.frames) < 2:
            raise ValueError("A gesture needs at least two poses")

    def sample(self, frame):
        """Time-weighted Hermite interpolation through every authored position."""
        i = bisect_right(self.frames, frame) - 1
        if i < 0 or i >= len(self.frames) - 1:
            row = self.values[0 if i < 0 else -1]
        else:
            n = self.frames[i + 1] - self.frames[i]
            t = (frame - self.frames[i]) / n
            row = []
            for j, (a, b) in enumerate(zip(self.values[i], self.values[i + 1])):
                rate = (b - a) / n
                m0 = (
                    _slope((a - self.values[i - 1][j]) / (self.frames[i] - self.frames[i - 1]), rate)
                    if i
                    else 0
                )
                m1 = (
                    _slope(rate, (self.values[i + 2][j] - b) / (self.frames[i + 2] - self.frames[i + 1]))
                    if i + 2 < len(self.frames)
                    else 0
                )
                row.append(a + (b - a) * t * t * (3 - 2 * t) + n * t * (1 - t) * ((1 - t) * m0 - t * m1))
        length = hypot(*row[3:6])
        if length < 1e-5:
            raise ValueError("Ambiguous finger direction between gesture keys")
        return tuple(row[:3]), tuple(x / length for x in row[3:6]), *row[6:]
