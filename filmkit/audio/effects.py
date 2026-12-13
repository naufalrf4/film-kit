"""One versioned sound take. Preview the command before opting into generation."""

import argparse
import json
from pathlib import Path

from .takes import record


def command(provider, text, target, seed=17):
    if not text.strip() or target.exists():
        raise ValueError("Provide a description and unused output path")
    if provider == "earshot" and target.suffix == ".wav":
        from modules.providers.earshot import sound

        return sound(text, target, seed)
    if provider == "elevenlabs" and target.suffix == ".mp3":
        from modules.providers.elevenlabs import sound

        return sound(text, target)
    raise ValueError("Use .wav for Earshot and .mp3 for ElevenLabs")


def generate(provider, text, target, seed=17):
    return record(command(provider, text, target, seed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=["earshot", "elevenlabs"])
    parser.add_argument("description")
    parser.add_argument("target", type=Path)
    parser.add_argument("--seed", type=int, default=17, help="Earshot variation")
    parser.add_argument("--generate", action="store_true", help="ElevenLabs consumes credits")
    args = parser.parse_args()
    params = args.provider, args.description, args.target, args.seed
    if args.generate:
        try:
            print("Take seconds", generate(*params))
        except (ValueError, RuntimeError, OSError) as error:
            parser.error(str(error))
    else:
        print(json.dumps(command(*params)))
