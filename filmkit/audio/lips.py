"""Bind only visible speaking roles to isolated, trimmed VO cues in the selected edit."""

import argparse
import json
import subprocess
from pathlib import Path

from .articulation import CHANNELS, CONTACT_PEAK, CONTACTS, SHAPES, from_alignment, sample, validate
from .plan import digest, fingerprint, read
from .timeline import RATE, named_cues, number


def markers(audio, alignment, *, language="id"):
    method, marks = from_alignment(alignment, language=language)
    return dict(take_sha256=fingerprint(audio), method=method, language=language, marks=marks)


def tracks(root, spec, shot, timeline=None):
    """Store cue times relative to this shot. Gain, pan and other speakers cannot move lips."""
    if "plate" in shot or not spec.get("mix"):
        raise ValueError("Visible speech needs an editable 3D shot and a mix with named VO cues")
    fps = spec["fps"]
    offset = 0
    for prior in spec["shots"]:
        if prior["id"] == shot["id"]:
            break
        offset += prior["out"] - prior["in"]
    else:
        raise ValueError("Speech shot is outside this edit")
    first, stop = shot["in"], shot["out"]
    start = round(offset * RATE / fps)
    end = round((offset + stop - first) * RATE / fps)
    cues = {c["id"]: c for c in named_cues(root, spec, timeline) if c["bus"] == "vo" and c["id"]}
    roles = {}
    for s in spec["shots"]:
        for line in s.get("story", {}).get("vo", []):
            if "role" in line:
                if roles.setdefault(line["id"], line["role"]) != line["role"]:
                    raise ValueError(f"Conflicting story roles for {line['id']}")
    if spec.get("voices"):
        from .voices import project_lines

        for name, take in project_lines(root, spec).items():
            if roles.setdefault(name, take["role"]) != take["role"]:
                raise ValueError(f"Voice and story roles disagree at {name}")
    speakers = {}
    seen = set()
    for line in shot["speech"]:
        role, cue = line["role"], line["cue"]
        if (
            not isinstance(role, str)
            or not role.strip()
            or cue in seen
            or cue not in cues
            or roles.get(cue, role) != role
            or type(line.get("contacts", False)) is not bool
            or set(line) - {"role", "cue", "file", "intensity", "contacts"}
        ):
            raise ValueError(f"Check visible speaker, unique VO cue and marker file in {shot['id']}")
        seen.add(cue)
        row = cues[cue]
        a, b = row["start"], row["start"] + row["length"]
        if a >= end or b <= start:
            raise ValueError(f"VO cue {cue} never reaches {shot['id']}")
        source = json.loads((root / Path(line["file"]).expanduser()).read_text())
        if source["take_sha256"] != row["sha"]:
            raise ValueError(f"Take changed for {cue}. Retiming the mouth is required")
        marks = source["marks"]
        validate(marks)
        speakers.setdefault(role, []).append(
            dict(
                cue=cue,
                sha=row["sha"],
                marks=marks,
                start=a - start,
                stop=b - start,
                trim=row["trim"],
                intensity=number(line.get("intensity", 1), 0.5, 1.4),
                **({"contacts": True} if line.get("contacts") else {}),
            )
        )
    if not speakers:
        raise ValueError("Omit speech when nobody speaks on camera")
    for role, events in speakers.items():
        events.sort(key=lambda row: row["start"])
        if any(x["stop"] > y["start"] for x, y in zip(events, events[1:])):
            raise ValueError(f"Two takes on the same mouth at once for {role}")
    return dict(fps=fps, phase=offset % fps if RATE % fps else 0, first=first, stop=stop, speakers=speakers)


def controls(track, role):
    """Keep legacy tracks unchanged. Require only corrections requested on this face."""
    shapes = {shape for line in track["speakers"][role] if line.get("contacts") for _, shape in line["marks"]}
    return CHANNELS + tuple(name for name, shape in CONTACTS.items() if shape in shapes)


def poses(track, role):
    """Source time = local sampled frame minus cue placement plus the edit trim."""
    events = track["speakers"][role]
    extra = controls(track, role)[len(CHANNELS) :]
    neutral = (0,) * len(extra)
    index = 0
    phase = track.get("phase", 0)
    for frame in range(track["first"], track["stop"]):
        time = round((phase + frame - track["first"]) * RATE / track["fps"]) - round(
            phase * RATE / track["fps"]
        )
        while index < len(events) and time >= events[index]["stop"]:
            index += 1
        pose = SHAPES["REST"] + neutral
        if index < len(events) and time >= events[index]["start"]:
            line = events[index]
            ms = (time - line["start"] + line["trim"]) * 1000 / RATE
            pose = sample(
                line["marks"],
                ms,
                half_frame=500 / track["fps"],
                intensity=line["intensity"],
                contacts=extra if line.get("contacts") else (),
            )
            if not line.get("contacts"):
                pose += neutral
        yield frame, pose


def contact_frames(track, role):
    """Require geometry evidence only for authored peaks actually sampled in this shot."""
    names = controls(track, role)
    indices = {i: name for i, name in enumerate(names) if name in CONTACTS}
    peaks = {}
    if indices:
        for frame, weights in poses(track, role):
            for i, name in indices.items():
                if weights[i] >= CONTACT_PEAK:
                    peaks.setdefault(name, []).append(frame)
    return peaks


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="command", required=True)
    new = actions.add_parser("marks")
    new.add_argument("take", type=Path)
    new.add_argument("alignment", type=Path)
    new.add_argument("output", type=Path)
    new.add_argument("--language", choices=("id", "en", "su"), default="id")
    check = actions.add_parser("check")
    check.add_argument("shot")
    check.add_argument("--cut")
    args = cli.parse_args()
    try:
        if args.command == "marks":
            data = markers(args.take, json.loads(args.alignment.read_text()), language=args.language)
            with args.output.open("x") as out:
                json.dump(data, out, indent=2)
            print(data["method"], len(data["marks"]), "markers · check closures and pronunciation")
        else:
            root = Path.cwd()
            spec = read(root, args.cut)
            shot = next((s for s in spec["shots"] if s["id"] == args.shot), None)
            if not shot or not shot.get("speech"):
                raise ValueError("Expected a shot with visible speech")
            track = tracks(root, spec, shot)
            print(
                json.dumps(
                    dict(
                        shot=args.shot,
                        signature=digest(track),
                        contact_frames={role: contact_frames(track, role) for role in track["speakers"]},
                        active_frames={
                            role: sum(max(pose) > 0.05 for _, pose in poses(track, role))
                            for role in track["speakers"]
                        },
                    )
                )
            )
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
