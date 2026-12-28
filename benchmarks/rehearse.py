"""One-second CPU rehearsal using only the kit, Blender and FFmpeg."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def rehearse(root):
    kit = Path(__file__).resolve().parents[1]
    python = [sys.executable, "-m", "filmkit"]
    subprocess.run([*python, "new", "--study", root], cwd=kit, check=True)
    env = dict(os.environ, XDG_CACHE_HOME=str(root / ".cache"))
    env.pop("PYTHONPATH", None)

    def run(*command):
        return subprocess.check_output(command, cwd=root, env=env, text=True)

    def call(module, *args):
        return json.loads(run(sys.executable, "-m", "filmkit" + module, *args))

    sys.path.insert(0, str(kit))
    from filmkit.plan import read

    spec = read(root)
    shot = {
        "id": "courtyard",
        "in": 0,
        "out": 12,
        "beat": "Light at the end of the corridor.",
        "inputs": ["set.blend"],
        "story": {"reveal": 6, "hold": 5},
    }
    spec.update(shots=[shot], mix="mix.json", fps=12, width=144, height=256)
    spec["render"].update(samples=2, device="CPU")
    run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "lavfi",
        "-i",
        "anoisesrc=color=pink:r=48000:seed=17:d=1:amplitude=0.12",
        "air.wav",
    )
    cue = dict(id="air", bus="ambience", file="air.wav", frame=0, fade_in_ms=80, fade_out_ms=100)
    (root / "mix.json").write_text(json.dumps({"cues": [cue]}, indent=2))

    def save():
        (root / "film.json").write_text(json.dumps(spec, indent=2) + "\n")

    save()
    run(
        "blender",
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "-P",
        ".filmkit/modules/blender/tools/courtyard.py",
        "--",
        "courtyard",
        "set.blend",
    )
    call(".story", "--strict")
    run(*python, "snapshot", "base.json")
    job = "jobs/courtyard"
    run(sys.executable, "-m", "filmkit.farm", "pack", "courtyard", "set.blend", job)
    receipt = call(".farm", "run", job, "0", "12")
    (root / "bench.json").write_text(json.dumps(receipt, indent=2))
    reuse = call(".farm", "run", job, "0", "12")
    if reuse["reused"] != 12 or reuse["rendered"]:
        raise RuntimeError("Expected full reuse")
    budget = call(".budget", job, "bench.json")
    if budget["frames"]["remaining"]:
        raise RuntimeError("Missing verified frames")
    run(*python, "finish", "jobs", "clean.mp4")
    shot.update(proxy="clean.mp4", grade=dict(contrast=1.04, bloom=0.3, radius=3))
    save()
    delta = call("", "plan", "--since", "base.json")
    if delta["frames"] or delta["composite_shots"] != ["courtyard"]:
        raise RuntimeError("Grading affected render plan")
    run(*python, "preview", "animatic.mp4")
    run(*python, "finish", "jobs", "final.mp4")
    call(".listen", "master", "final.mp4", "--seconds", "1", "--strict")
    sample = call(".sheet", "final.mp4", "sample.png", "--edit")
    call(".compare", "clean.mp4", "final.mp4", "difference.png", "--mark", "6")
    report = dict(
        reused=reuse["reused"],
        sample=sample,
        regrade_frames=delta["frames"],
        review=call("", "brief")["next"],
    )
    (root / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Unused directory with a kebab-case name")
    print(json.dumps(rehearse(parser.parse_args().root.resolve())))
