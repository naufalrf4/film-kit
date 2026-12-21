"""Stage only trusted, self-contained scenes and the minimal render runtime."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..plan import bake_stamps, controls, design_base, digest, fingerprint, read, render_settings

RUNTIME = (
    "batch.py",
    "scene/quality.py",
    "filmkit/__init__.py",
    "filmkit/plan.py",
    "filmkit/farm/__init__.py",
    "filmkit/farm/worker.py",
    "filmkit/farm/bundle.py",
)
FILES = (*RUNTIME, "film.json", "shot.blend")


def _source(root, name):
    """Keep old self-contained projects and the public worker layout readable."""
    if not (root / ".filmkit/project.json").is_file() or name == "filmkit/__init__.py":
        return root / name
    if name in ("batch.py", "preflight.py"):
        return root / ".filmkit/modules/blender/tools" / name
    if name == "scene/quality.py":
        return root / ".filmkit/modules/blender/rendering/quality.py"
    engine = root / ".filmkit/engine"
    if name == "filmkit/plan.py":
        return engine / "project/plan.py"
    return engine / "rendering" / name.removeprefix("filmkit/")


def version():
    line = subprocess.check_output(["blender", "--version"], text=True).splitlines()[0]
    return line.split()[1]


def visual_hash(root, spec, shot):
    paths = spec.get("shared", []) + shot["inputs"]
    identity = [fingerprint(root / Path(p).expanduser()) for p in paths]
    if parameters := controls(root, spec, shot):
        identity.append(parameters)
    return digest(identity)


def recipe(root, spec, shot, consent):
    """The exact worker-visible recipe used for staging, dispatch and acceptance."""
    name = shot["id"]
    public = {k: spec[k] for k in ("version", "fps", "width", "height", "render")}
    public["render"] = render_settings(spec, shot)
    public["visual_hash"] = visual_hash(root, spec, shot)
    public["baked"] = bake_stamps(root, spec, shot)
    if consent:
        public["approval"] = consent
        public["baked"]["strict"] = True
        if "camera" in shot:
            public["baked"]["camera_scope"] = [
                name,
                shot["in"],
                shot["out"],
                spec["fps"],
                spec["width"],
                spec["height"],
            ]
        if not public["render"].get("color"):
            raise ValueError("Set the approved color profile before packing production jobs")
        public["baked"]["color"] = public["render"]["color"]
    public["shots"] = [
        dict(id=name, **{"in": shot["in"], "out": shot["out"]}, beat="render", inputs=["film.json"])
    ]
    return public


def stage(root, name, blend, output, *, cut=None):
    root = root.resolve()
    spec = read(root, cut)
    shot = next((s for s in spec["shots"] if s["id"] == name), None)
    if (
        not shot
        or design_base(shot)
        or "plate" in shot
        or blend.suffix != ".blend"
        or output.exists()
        or output.is_symlink()
    ):
        raise ValueError("Expected a Blender shot id, .blend and unused job directory")
    from filmkit.pipeline.requirements import before_render

    consent = before_render(root, spec, shot, blend, cut=cut)
    scene_hash = fingerprint(blend)
    public = recipe(root, spec, shot, consent)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        package = Path(tmp) / "job"
        package.mkdir()
        for rel in RUNTIME:
            (package / rel).parent.mkdir(parents=True, exist_ok=True)
            source = _source(root, rel)
            if source.is_symlink() or not source.resolve().is_relative_to(root.resolve()):
                raise ValueError(f"Runtime must be inside the project: {rel}")
            shutil.copyfile(source, package / rel)
        shutil.copyfile(blend, package / "shot.blend")
        subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                package / "shot.blend",
                "--python-exit-code",
                "1",
                "-P",
                _source(root, "preflight.py"),
                "--",
                json.dumps(public["baked"]),
            ],
            check=True,
        )
        if (
            read(root, cut) != spec
            or scene_hash != fingerprint(package / "shot.blend")
            or public["visual_hash"] != visual_hash(root, spec, shot)
            or consent != before_render(root, spec, shot, blend, cut=cut)
        ):
            raise ValueError("Scene or inputs changed while packaging")
        (package / "film.json").write_text(json.dumps(public, sort_keys=True))
        manifest = dict(blender=version(), files={p: fingerprint(package / p) for p in FILES})
        (package / "job.json").write_text(json.dumps(manifest, indent=2))
        package.rename(output)
    return digest(manifest)


def inspect(folder):
    for rel in (*FILES, "job.json"):
        path = folder / rel
        if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError(f"Expected local package file {rel}")
    manifest = json.loads((folder / "job.json").read_text())
    if manifest["files"] != {p: fingerprint(folder / p) for p in FILES}:
        raise ValueError("Package checksum mismatch")
    return digest(manifest), manifest["blender"], read(folder)["shots"][0]


def verify(folder, first, stop):
    hashes = []
    for n in range(first, stop):
        file = folder / f"{n:06}.png"
        stamp = file.with_suffix(".sha256")
        if file.is_symlink() or stamp.is_symlink():
            raise ValueError(f"Invalid frame {n}")
        actual = fingerprint(file)
        if actual != stamp.read_text():
            raise ValueError(f"Invalid frame {n}")
        hashes.append(actual)
    return hashes


def rendered(folder):
    """Seal the actual pixel hashes as a separate reviewable artifact."""
    key, blender, shot = inspect(folder)
    package = read(folder)
    frames = folder / "results" / key
    if frames.resolve() != folder.resolve() / "results" / key:
        raise ValueError("Frames must be local to this package")
    hashes = verify(frames, shot["in"], shot["out"])
    return dict(
        version=1,
        job=key,
        approval=package.get("approval"),
        blender=blender,
        shot=shot["id"],
        first=shot["in"],
        stop=shot["out"],
        sha256=hashes,
    )
