"""Shared vocabulary for the director's brief and Blender's coverage rig."""

import math

FIELDS = {
    "premise": "Premise",
    "audience": "Audience",
    "platform": "Platform",
    "language": "Language",
    "tone": "Tone",
    "look": "Look",
    "sound": "Sound",
}
# Initial vertical field in metres for an adult subject. Override for a real set or prop.
SPANS = {
    "extreme-wide": 12,
    "wide": 4,
    "full": 2.1,
    "medium": 1.15,
    "medium-close": 0.72,
    "close": 0.43,
    "detail": 0.16,
    "insert": 0.26,
}
ELEVATIONS = {"ground": -28, "low": -13, "eye": 0, "high": 28, "overhead": 90}
MOVES = ("static", "push", "pull", "arc-left", "arc-right", "follow", "custom")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate_camera(camera):
    required = {"size", "angle", "move", "lens_mm", "purpose"}
    bounds = {"lens_mm": (1, 5000), "span_m": (0.001, 1e6), "azimuth": (-360, 360), "roll": (-180, 180)}
    if (
        not isinstance(camera, dict)
        or not required <= camera.keys()
        or camera.keys() - required - bounds.keys()
        or not text(camera["purpose"])
    ):
        raise ValueError("Camera needs size, angle, move, lens_mm and purpose. See docs/guides/camera.md")
    for key, choices in (("size", SPANS), ("angle", ELEVATIONS), ("move", MOVES)):
        if not text(camera[key]) or camera[key] not in choices:
            raise ValueError(f"Unknown camera {key}. See docs/guides/camera.md")
    for key in bounds.keys() & camera.keys():
        value = camera[key]
        lo, hi = bounds[key]
        if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
            raise ValueError(f"Invalid camera {key}")


def validate(spec):
    direction = spec.get("direction", {})
    if (
        not isinstance(direction, dict)
        or direction.keys() - FIELDS.keys()
        or not all(map(text, direction.values()))
    ):
        raise ValueError("Use nonempty direction fields from docs/getting-started/configuration.md")
    if "voices" in spec and not text(spec["voices"]):
        raise ValueError("Expected a project-relative voices script")
    for shot in spec["shots"]:
        if "camera" in shot:
            validate_camera(shot["camera"])
        acting = shot.get("acting", {})
        if not isinstance(acting, dict) or not all(text(k) and text(v) for k, v in acting.items()):
            raise ValueError(f"Expected role and acting intention in {shot['id']}")


def camera_parameters(config):
    """Include resolved presets so changes also invalidate previously baked cameras."""
    validate_camera(config)
    return {
        **{k: v for k, v in config.items() if k != "purpose"},
        "span_m": config.get("span_m", SPANS[config["size"]]),
        "elevation": ELEVATIONS[config["angle"]],
    }
