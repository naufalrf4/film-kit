"""Check optional continuity notes against the edit and actual cut-relative cue times."""

import argparse
import json
import re
import subprocess
from bisect import bisect_right
from pathlib import Path

from .plan import read
from .timeline import BUSES, RATE, named_cues, resolve
from .voices import matches_take, project_lines, receipts


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _id(value):
    return _text(value) and re.fullmatch("[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value)


def _notes(shot):
    data = shot.get("story", {})
    fields = {
        "transition",
        "focus_in",
        "focus_out",
        "direction",
        "identity",
        "changes",
        "min_frames",
        "reveal",
        "hold",
        "vo",
    }
    if not isinstance(data, dict) or set(data) - fields:
        raise ValueError(f"Unknown story fields in {shot['id']}")
    if data.get("transition", "cut") not in ("cut", "match", "j-cut", "l-cut", "reset"):
        raise ValueError(f"Invalid incoming transition in {shot['id']}")
    for key in ("focus_in", "focus_out"):
        if key in data and not _text(data[key]):
            raise ValueError(f"Empty {key} in {shot['id']}")
    for key in ("direction", "identity", "changes"):
        values = data.get(key, {})
        if not isinstance(values, dict) or not all(_text(k) and _text(v) for k, v in values.items()):
            raise ValueError(f"Expected a text mapping for {key} in {shot['id']}")
    if any(v not in ("left", "right", "neutral") for v in data.get("direction", {}).values()):
        raise ValueError("Screen direction must be left, right or neutral")
    for key in ("min_frames", "hold", "reveal"):
        if key in data and (type(data[key]) is not int or data[key] < (0 if key == "reveal" else 1)):
            raise ValueError(f"Invalid {key} in {shot['id']}")
    if "hold" in data and "reveal" not in data:
        raise ValueError("hold requires a reveal frame")
    if not isinstance(data.get("vo", []), list):
        raise ValueError("Expected a list of VO lines")
    for line in data.get("vo", []):
        allowed = {"id", "role", "voice", "after_reveal", "overlap_with"}
        if not isinstance(line, dict) or set(line) - allowed or not _id(line.get("id")):
            raise ValueError(f"Invalid VO annotation in {shot['id']}")
        if ("role" in line or "voice" in line) and not (_text(line.get("role")) and _text(line.get("voice"))):
            raise ValueError("Provide both role and voice alias, or omit both")
        if (
            type(line.get("after_reveal", False)) is not bool
            or line.get("after_reveal")
            and "reveal" not in data
        ):
            raise ValueError("after_reveal requires a boolean and a reveal frame")
        others = line.get("overlap_with", [])
        if not isinstance(others, list) or not all(_id(key) and key != line["id"] for key in others):
            raise ValueError("List the other VO cue IDs allowed to overlap")
    return data


def _timings(root, spec, timeline, shot_ids, total):
    if spec.get("mix"):
        if timeline is None:
            timeline = resolve(root, spec)
        cues = named_cues(root, spec, timeline)
        source = "mix"
    elif timeline is not None:
        cues, source = timeline["cues"], "sidecar"
    else:
        return [], "none"
    if not isinstance(cues, list) or timeline.get("samples", total) != total:
        raise ValueError("Timing data does not match this edit")
    seen = set()
    for cue in cues:
        if not isinstance(cue, dict) or cue.get("bus") not in BUSES:
            raise ValueError("Unknown cue bus")
        key = cue.get("id")
        if key is not None:
            if not _id(key) or key in seen:
                raise ValueError("VO and audio cue IDs must be unique kebab-case names")
            seen.add(key)
        if cue.get("shot") is not None and cue["shot"] not in shot_ids:
            raise ValueError("Unknown cue shot")
        start, length = cue["start"], cue["length"]
        if type(start) is not int or type(length) is not int or not 0 <= start < start + length <= total:
            raise ValueError("Timing data outside the edit")
    return cues, source


def check(root, spec, timeline=None, *, limit=12):
    shots, fps = spec["shots"], spec["fps"]
    frames = sum(s["out"] - s["in"] for s in shots)

    def sample(frame):
        return round(frame * RATE / fps)

    cues, source = _timings(root, spec, timeline, {s["id"] for s in shots}, sample(frames))
    voices = [
        (c["start"], c["start"] + c["length"], c.get("id") or f"vo@{i}", c.get("shot"))
        for i, c in enumerate(cues)
        if c["bus"] == "vo"
    ]
    by_id = {key: (a, b, shot) for a, b, key, shot in voices}
    report = dict(shots=len(shots), frames=frames, timing=source, vo_cues=len(voices), count=0, issues=[])

    def note(code, shot, frame, **context):
        report["count"] += 1
        if limit is None or len(report["issues"]) < limit:
            report["issues"].append(dict(code=code, shot=shot, frame=frame, **context))

    details = [_notes(s) for s in shots]
    identities, cast, roles, declared, exceptions = {}, {}, {}, set(), set()
    script = project_lines(root, spec)
    starts = []
    first = 0
    for i, shot in enumerate(shots):
        key, data = shot["id"], details[i]
        incoming = data.get("transition", "cut")
        length = shot["out"] - shot["in"]
        cut, end = sample(first), sample(first + length)
        starts.append(cut)
        if length < data.get("min_frames", fps / 4):
            note("short_shot", key, first, frames=length)
        if "reveal" in data:
            if data["reveal"] >= length:
                note("reveal_outside", key, first, local=data["reveal"])
            elif data["reveal"] + data.get("hold", 1) > length:
                note("short_hold", key, first + data["reveal"], available=length - data["reveal"])
        if i:
            previous = details[i - 1]
            if incoming == "match" and (
                not data.get("focus_in") or data["focus_in"] != previous.get("focus_out")
            ):
                note("match_focus", key, first)
            if incoming in ("j-cut", "l-cut"):
                anchor = key if incoming == "j-cut" else shots[i - 1]["id"]
                if not any(
                    c.get("shot") == anchor and c["start"] < cut < c["start"] + c["length"] for c in cues
                ):
                    note("missing_audio_bridge", key, first, expected=incoming)
            for subject, direction in data.get("direction", {}).items():
                prior = previous.get("direction", {}).get(subject)
                if incoming != "reset" and {direction, prior} == {"left", "right"}:
                    note("direction_flip", key, first, subject=subject)
        elif incoming not in ("cut", "reset"):
            note("no_previous_shot", key, first, expected=incoming)
        for subject, identity in data.get("identity", {}).items():
            if (
                subject in identities
                and identity != identities[subject]
                and subject not in data.get("changes", {})
            ):
                note("identity_change", key, first, subject=subject)
            identities[subject] = identity

        for line in data.get("vo", []):
            name = line["id"]
            if name in declared:
                raise ValueError(f"Duplicate VO declaration {name}")
            declared.add(name)
            for other in line.get("overlap_with", []):
                exceptions.add(frozenset((name, other)))
            if "role" in line:
                role, voice = line["role"], line["voice"]
                if name in script and script[name]["role"] != role:
                    note("cast_role", key, first, cue=name)
                if cast.setdefault(role, voice) != voice:
                    note("voice_change", key, first, role=role, cue=name)
                if roles.setdefault(voice, role) != role:
                    note("shared_voice", key, first, role=role, cue=name)
            if name not in by_id:
                note("vo_unmeasured" if source == "none" else "missing_vo", key, first, cue=name)
                continue
            a, b, anchor = by_id[name]
            if (anchor is not None and anchor != key) or b <= cut or a >= end:
                note("vo_wrong_shot", key, first, cue=name)
                continue
            if a < cut and incoming != "j-cut":
                note("early_vo", key, first, cue=name)
            if b > end and (i + 1 == len(shots) or details[i + 1].get("transition") != "l-cut"):
                note("vo_overrun", key, first + length, cue=name)
            if line.get("after_reveal") and a < sample(first + data["reveal"]):
                note("vo_before_reveal", key, first + data["reveal"], cue=name)
        first += length

    if script and source == "mix":
        originals = receipts(cues)
        for cue in cues:
            name = cue.get("id")
            if name in originals and (
                name not in script or not matches_take(script[name], originals[name], cue["sha"])
            ):
                a = cue["start"]
                key = cue.get("shot") or shots[bisect_right(starts, a) - 1]["id"]
                note("stale_take", key, min(frames - 1, round(a * fps / RATE)), cue=name)
    active = []
    for a, b, name, shot in sorted(voices):
        active = [(stop, key) for stop, key in active if stop > a]
        anchor = shot or shots[bisect_right(starts, a) - 1]["id"]
        for stop, key in active:
            if frozenset((name, key)) not in exceptions:
                note(
                    "vo_overlap",
                    anchor,
                    min(frames - 1, round(a * fps / RATE)),
                    cues=[key, name],
                    ms=round((min(stop, b) - a) * 1000 / RATE, 2),
                )
        active.append((b, name))
    return report


def brief(root, spec, timeline=None):
    return check(root, spec, timeline, limit=3)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--timing", type=Path, help="Optional 48 kHz cue timing JSON when no mix exists")
    cli.add_argument("--strict", action="store_true")
    cli.add_argument("--cut", help="Read edits/NAME.json (or legacy cuts/NAME.json)", metavar="NAME")
    args = cli.parse_args()
    try:
        root = Path.cwd()
        spec = read(root, args.cut)
        if args.timing and spec.get("mix"):
            cli.error("Choose either --timing or the project's mix")
        timeline = json.loads(args.timing.read_text()) if args.timing else None
        result = check(root, spec, timeline)
    except (KeyError, ValueError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(int(args.strict and bool(result["count"])))
