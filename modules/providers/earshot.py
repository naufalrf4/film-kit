"""Use the configured offline listener when present. Sound generation stays local."""

import os
from pathlib import Path


def sound(text, target, seed):
    return ["earshot", "make", text, "--seed", str(seed), "-o", str(target)]


def listener():
    isolated = Path.home() / ".local/share/filmkit/earshot-v1/bin/earshot"
    tool = os.environ.get("FILMKIT_EARSHOT") or (isolated if isolated.is_file() else "earshot")
    return tool, dict(os.environ, EARSHOT_OFFLINE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
