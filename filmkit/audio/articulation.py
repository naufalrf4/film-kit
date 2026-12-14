"""Convert local character timings to editable mouth poses. No transcript in the result."""

from bisect import bisect_right

from .alignment import segments

CHANNELS = ("mouth", "round_lips", "spread", "seal", "tip")
# Optional, independently sculpted corrections over the five existing controls.
CONTACTS = {"labiodental": "FV", "interdental": "TH"}
CONTACT_PEAK = 0.9
SPEECH = frozenset(CHANNELS).union(CONTACTS)
SHAPES = {
    "REST": (0, 0, 0, 0, 0),
    "MBP": (0, 0, 0, 0.96, 0),
    "FV": (0.09, 0, 0.13, 0.16, 0),
    "A": (0.67, 0, 0.29, 0, 0),
    "E": (0.37, 0, 0.48, 0, 0),
    "I": (0.21, 0, 0.70, 0, 0),
    "O": (0.48, 0.73, 0, 0, 0),
    "U": (0.26, 0.90, 0, 0, 0),
    "EU": (0.27, 0.19, 0.08, 0, 0),
    "L": (0.18, 0, 0.14, 0, 0.78),
    "TH": (0.2, 0, 0.14, 0, 0.96),
    "S": (0.12, 0, 0.37, 0, 0.21),
    "K": (0.23, 0, 0.16, 0, 0),
    "BREATH": (0.24, 0.12, 0.05, 0, 0),
}


def validate(marks):
    if not isinstance(marks, list) or not marks:
        raise ValueError("Expected nonempty [source_ms, shape] markers")
    previous = -1
    for row in marks:
        if (
            not isinstance(row, list)
            or len(row) != 2
            or type(row[0]) is not int
            or row[0] <= previous
            or not isinstance(row[1], str)
            or row[1] not in SHAPES
        ):
            raise ValueError("Use increasing source milliseconds and known mouth shapes")
        previous = row[0]


def from_alignment(data, *, language="id"):
    method, units = segments(data, language)
    if not units:
        raise ValueError("No speech markers. Mark nonverbal sounds by hand")
    keys = {0: "REST"}
    previous = 0
    for shape, start, end in units:
        if start - previous > 150:
            keys[previous + 60] = "REST"
            keys[start - 70] = "REST"
        peak = max(0, (start + end) // 2 - 30)
        if shape == "MBP":
            keys[max(0, start - 28)] = shape
            keys[max(0, end - 22)] = shape
        elif shape == "REST":
            keys[start] = keys[max(start, end - 45)] = "REST"
        elif keys.get(peak) != "MBP":
            keys[peak] = shape
        previous = end
    keys[previous + 80] = "REST"
    return method, [[t, keys[t]] for t in sorted(keys)]


def sample(marks, ms, *, half_frame=0, intensity=1, contacts=()):
    """Preserve short closures. Allow lip rounding to lead the jaw into a rounded vowel."""
    pos = bisect_right(marks, ms, key=lambda row: row[0])
    for time, shape in marks[max(0, pos - 1) : pos + 1]:
        if shape == "MBP" and abs(time - ms) <= half_frame:
            return SHAPES["MBP"] + (0,) * len(contacts)
    if not pos:
        return SHAPES["REST"] + (0,) * len(contacts)
    t, a = marks[pos - 1]
    if pos == len(marks):
        b = a
        u = 0
    else:
        end, b = marks[pos]
        u = (ms - t) / (end - t)
    weights = []
    for channel, x, y in zip(CHANNELS, SHAPES[a], SHAPES[b]):
        v = u
        if channel == "round_lips" and a != "REST" and b in {"U", "O"}:
            v = 1 - (1 - v) ** 1.6
        amount = x + (y - x) * v * v * (3 - 2 * v)
        if channel in ("mouth", "spread", "round_lips"):
            amount *= intensity
        weights.append(min(1, max(0, amount)))
    # Correctives follow the phonetic target, not the amount of vocal effort.
    blend = u * u * (3 - 2 * u)
    for channel in contacts:
        shape = CONTACTS[channel]
        weights.append((a == shape) * (1 - blend) + (b == shape) * blend)
    return tuple(weights)
