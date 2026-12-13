"""Render immutable stems and a peak-limited review master with FFmpeg."""

import math
import re
import shutil
import subprocess

from .artifacts import media
from .plan import fingerprint
from .records import new_record
from .timeline import BUSES, RATE


def stem_graph(cues, total):
    graph = []
    for i, cue in enumerate(cues):
        n = cue["length"]
        effects = [
            f"aresample={RATE}",
            "aformat=sample_fmts=fltp:channel_layouts=stereo",
            f"atrim=start_sample={cue['trim']}:end_sample={cue['trim'] + n}",
            "asetpts=PTS-STARTPTS",
            f"volume={cue['gain']}dB",
        ]
        if cue.get("pan"):
            # Equal-power balance for a mono source after the stereo conversion.
            angle = (cue["pan"] + 1) * math.pi / 4
            left, right = math.sqrt(2) * math.cos(angle), math.sqrt(2) * math.sin(angle)
            effects.append(f"pan=stereo|c0={left:.8f}*c0|c1={right:.8f}*c1")
        if cue["attack"]:
            effects.append(f"afade=t=in:ns={cue['attack']}")
        if cue["release"]:
            effects.append(f"afade=t=out:ss={n - cue['release']}:ns={cue['release']}")
        effects.append(f"adelay={cue['start']}S:all=1")
        graph.append(f"[{i}:a:0]" + ",".join(effects) + f"[a{i}]")
    streams = "".join(f"[a{i}]" for i in range(len(cues)))
    graph.append(
        f"{streams}amix=inputs={len(cues)}:normalize=0,apad=whole_len={total},atrim=end_sample={total}[out]"
    )
    return ";".join(graph)


def master_graph(buses, timeline):
    tags = {bus: f"[{i}:a:0]" for i, bus in enumerate(buses)}
    graph = []
    if timeline["duck"] and "vo" in tags and "music" in tags:
        graph += [
            tags["vo"] + "asplit[voice][key]",
            tags["music"] + "[key]sidechaincompress=threshold=0.04:ratio=4:attack=12:release=280[bed]",
        ]
        tags.update(vo="[voice]", music="[bed]")
    graph.append(
        "".join(tags.values()) + f"amix=inputs={len(tags)}:normalize=0,"
        f"volume={timeline['gain']}dB,alimiter=limit=0.84:level=0:latency=1,"
        f"apad=whole_len={timeline['samples']},atrim=end_sample={timeline['samples']}[out]"
    )
    return ";".join(graph)


def artifact(cache, label, sources, graph, codec):
    def build(path):
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]
        for source, _ in sources:
            cmd.extend(["-i", str(source)])
        subprocess.run(
            cmd + ["-filter_complex", graph, "-map", "[out]", "-c:a", codec, "-ar", str(RATE), str(path)],
            check=True,
        )

    recipe = [[sha for _, sha in sources], graph, codec]
    return media(cache, label, "audio.wav", recipe, build)


def render(cache, timeline):
    stems = {}
    for bus in BUSES:
        cues = [c for c in timeline["cues"] if c["bus"] == bus]
        if cues:
            sources = [(c["path"], c["sha"]) for c in cues]
            stems[bus] = artifact(cache, bus, sources, stem_graph(cues, timeline["samples"]), "pcm_f32le")
    sources = [(str(p), fingerprint(p)) for p in stems.values()]
    master = artifact(cache, "master", sources, master_graph(stems, timeline), "pcm_s24le")
    return {**stems, "master": master}


def save_review(root, master, name):
    """Copy the auditioned WAV out of the cache. Its lifetime follows the decision history."""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("Choose a unique kebab-case mix name")
    relative = f"reviews/{name}.mix.wav"
    identity = fingerprint(master)
    with new_record(root, relative) as path:
        shutil.copyfile(master, path)
        if fingerprint(path) != identity:
            raise ValueError("Mix changed while saving the review")
    return root.resolve() / relative
