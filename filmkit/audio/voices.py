"""Prepare role-specific Eleven v4 takes. One explicit paid take per invocation."""

import argparse
import json
import re
from pathlib import Path

from .direction import text as has_text
from .plan import digest
from .takes import record


def casting(script):
    """Preserve v1 voice-ID maps. New scripts specify a playable role for every speaker."""
    cast = script["cast"]
    if not isinstance(cast, dict) or not cast or not all(map(has_text, cast)):
        raise ValueError("Use a distinct voice ID per role")
    legacy = all(isinstance(value, str) for value in cast.values())
    roles = {}
    for role, entry in cast.items():
        if legacy:
            entry = dict(voice=entry, kind="legacy", style="unspecified")
        if not isinstance(entry, dict) or set(entry) != {"voice", "kind", "style"}:
            raise ValueError(f"Specify voice, kind and style for {role}")
        voice, kind, style = entry["voice"], entry["kind"], entry["style"]
        if not has_text(voice) or voice != voice.strip() or voice in [v["voice"] for v in roles.values()]:
            raise ValueError("Use a distinct voice ID per role")
        if not legacy and (
            kind not in ("character", "narrator")
            or style not in ("natural", "distinctive")
            or kind == "character"
            and style != "natural"
        ):
            raise ValueError(f"Use a natural character voice. Only narrators can be distinctive ({role})")
        roles[role] = entry
    return roles


def plan(script):
    cast = casting(script)
    takes = {}
    for line in script["lines"]:
        name, role = line["id"], line["role"]
        if not has_text(name) or name in takes or not re.fullmatch("[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name):
            raise ValueError("Use unique kebab-case line IDs")
        if not has_text(line["text"]) or not has_text(role) or role not in cast:
            raise ValueError(f"Invalid v4 text or role at {name}")
        text = line["text"].strip()
        if re.search(r"<\s*break\b", text, re.I) or not re.sub(r"\[[^]]*\]", "", text).strip():
            raise ValueError(f"Invalid v4 text or role at {name}")
        if cast[role]["kind"] != "legacy" and not all(has_text(line.get(k)) for k in ("intent", "emotion")):
            raise ValueError(f"Give {name} an intent and emotion before casting")
        # Private direction is for the performer and reviewer. Only text is spoken.
        takes[name] = dict(voice=cast[role]["voice"], role=role, text=text, model="eleven_v4")
    if not takes:
        raise ValueError("No lines")
    return takes


def project_lines(root, spec):
    """Join private direction to the spoken request without sending it to the provider."""
    if not spec.get("voices"):
        return {}
    script = json.loads((root / spec["voices"]).read_text(encoding="utf-8"))
    takes = plan(script)
    return {
        line["id"]: dict(takes[line["id"]], intent=line.get("intent"), emotion=line.get("emotion"))
        for line in script["lines"]
    }


def receipts(cues):
    """Imported recordings need no service receipt. Keep adjacent receipts bound to the review."""
    paths = {}
    for cue in cues:
        if cue["bus"] == "vo" and cue.get("id") and cue.get("path"):
            path = Path(cue["path"] + ".local.json")
            if path.is_symlink():
                raise ValueError(f"Linked take receipt at {cue['id']}")
            if path.exists():
                paths[cue["id"]] = path
    return paths


def matches_take(line, path, sha):
    """Check the original CLI request for either timed or ordinary v4 synthesis. Never dispatch."""
    from modules.providers.elevenlabs import speech

    evidence = json.loads(path.read_text(encoding="utf-8"))
    return (
        isinstance(evidence, dict)
        and evidence.get("sha256") == sha
        and any(evidence.get("request") == digest(speech(line, path, timing)[:-1]) for timing in (None, "id"))
    )


def overview(path):
    script = json.loads(path.read_text())
    takes = plan(script)
    return dict(
        lines=len(takes), roles={role: f"{v['kind']}/{v['style']}" for role, v in casting(script).items()}
    )


def generate(take, target, *, timing_language=None):
    if not re.fullmatch("[a-zA-Z0-9]{10,64}", take["voice"]) or take["voice"].startswith("PLACEHOLDER"):
        raise ValueError("Set the real voice ID locally")
    if target.exists() or target.suffix != ".mp3":
        raise ValueError("Use an unused .mp3 filename")
    from modules.providers.elevenlabs import speech

    return record(speech(take, target, timing_language), timing_language=timing_language)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("script", type=Path)
    cli.add_argument("--generate", metavar="LINE")
    cli.add_argument("--output", type=Path)
    cli.add_argument(
        "--timings", choices=("id", "en", "su"), help="Keep private mouth markers. Choose spelling language"
    )
    args = cli.parse_args()
    takes = plan(json.loads(args.script.read_text()))
    for name, take in takes.items():
        print(name, take["role"], len(take["text"]), digest(take)[:12])
    if args.generate:
        if not args.output or args.generate not in takes:
            cli.error("Specify an existing line and --output")
        try:
            print("Take seconds", generate(takes[args.generate], args.output, timing_language=args.timings))
        except (ValueError, RuntimeError, OSError) as error:
            cli.error(str(error))
