"""One radial profile for both Forma and the offline Blender builder. Metres."""

import argparse
import re

SEGMENTS = 128
PROFILE = (
    (0.041, 0.002),
    (0.047, 0.002),
    (0.048, 0.003),
    (0.048, 0.004),
    (0.04735, 0.00455),
    (0.04735, 0.0083),
    (0.048, 0.00895),
    (0.048, 0.0102),
    (0.0473, 0.0109),
    (0.0468, 0.0109),
    (0.0466, 0.0106),
    (0.04635, 0.0106),
    (0.0461, 0.0109),
    (0.0452, 0.0109),
    (0.0442, 0.0117),
    (0.0436, 0.0117),
    (0.0431, 0.0112),
    (0.0429, 0.01025),
    (0.041, 0.00925),
    (0.041, 0.0085),
    (0.0417, 0.0085),
    (0.0417, 0.004),
    (0.041, 0.0037),
)


def recipe(name):
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name):
        raise ValueError("Use a unique part identifier")
    # A repeated endpoint keeps the bore open in Forma 0.4.6.
    points = ",".join(f"({r},{z})" for r, z in (*PROFILE, PROFILE[0]))
    return (
        f"{name} = revolve([{points}],segs={SEGMENTS}) | smooth(angle=25) "
        '| mat("Meridian alloy",color=(0.83,0.48,0.13),metallic=1,roughness=0.26)'
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("part")
    print(recipe(cli.parse_args().part))
