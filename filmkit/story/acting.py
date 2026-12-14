"""Director-authored expression curves. There is deliberately no audio-to-emotion classifier."""

import re

from .articulation import SPEECH
from .direction import text


def expression_tracks(shot):
    """Resolve an actor's calibrated action labels to actual rig controls, independent of speech."""
    roles = shot["expressions"]
    if not isinstance(roles, dict) or not roles or set(roles) - shot.get("acting", {}).keys():
        raise ValueError("Direct the intent of each face in shot.acting first")
    tracks = {}
    for role, score in roles.items():
        if (
            not isinstance(score, dict)
            or set(score) - {"subtext", "actions", "curves"}
            or not text(score.get("subtext"))
        ):
            raise ValueError("Set the character's unspoken thought and authored curves")
        actions = score.get("actions", {})
        curves = score.get("curves")
        if (
            not isinstance(curves, dict)
            or not curves
            or not isinstance(actions, dict)
            or set(actions) - set(curves)
            or any(not re.fullmatch(r"AU[1-9][0-9]?(?:\.[LR])?", code) for code in actions)
        ):
            raise ValueError("Map only the action units calibrated on this face")
        resolved = {}
        for label, points in curves.items():
            name = actions.get(label, label)
            if (
                not text(name)
                or name in resolved
                or name in SPEECH
                or name.startswith(("blink_", "look_", "AU"))
                or not isinstance(points, list)
                or len(points) < 2
            ):
                raise ValueError(
                    f"Keep unique, mapped expression controls apart from the eyes and speech: {label}"
                )
            prior = shot["in"] - 1
            for pair in points:
                if not isinstance(pair, list) or len(pair) != 2:
                    raise ValueError("Expected [frame, amount] expression keys")
                frame, value = pair
                if (
                    type(frame) is not int
                    or not prior < frame < shot["out"]
                    or type(value) not in (int, float)
                    or not 0 <= value <= 1
                ):
                    raise ValueError("Use ordered local keys inside the shot with weights in [0,1]")
                prior = frame
            resolved[name] = points
        tracks[role] = resolved
    return tracks
