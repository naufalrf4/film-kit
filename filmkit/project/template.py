"""Create a self-contained project from distributable sources in an empty staging folder."""

import json
import re
import shutil
import tempfile
from pathlib import Path

from filmkit.pipeline.policy import choose_mode, purpose_for

from .plan import read
from .records import local

PRODUCTION_NOTES = (
    "assets/SOURCES.md",
    "story/brief.md",
    "story/script.md",
    "story/storyboard.md",
    "story/notes.md",
)


def _starter(base, root, motion):
    """Publish only the declared starter content, even from an author's working checkout."""
    files = [
        "README.md",
        "AGENTS.md",
        "assets/manifest.json",
        "config/voices.example.json",
        "config/mix.example.json",
        *PRODUCTION_NOTES,
    ]
    if not motion:
        files.append("film.json")
        source = local(base, "starter/film.json")
        files.extend(f"shots/{shot['id']}/brief.md" for shot in read(source.parent)["shots"])
    for name in files:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local(base, "starter/" + name), target)


def template_ignore(directory, names):
    ignored = []
    for name in names:
        path = Path(directory) / name
        if (
            path.is_symlink()
            or name.startswith(".")
            or name == "__pycache__"
            or (Path(directory).name == "docs" and name == "development")
            or name.lower() in {"private", "secrets", "local", "credentials"}
            or set(name.lower().split(".")[:-1]) & {"private", "local", "secret", "credentials"}
            or path.is_file()
            and path.suffix not in {".md", ".py", ".json"}
            and name not in {"openai.yaml", "LICENSE"}
            or path.suffix == ".json"
            and name not in {"film.json", "mix.example.json", "voices.example.json", "manifest.json"}
        ):
            ignored.append(name)
    return ignored


def _write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _layout(base, root, *, mode, motion):
    manifest = root / "film.json"
    if motion:
        spec = json.loads(local(base, "examples/motion/film.json").read_text(encoding="utf-8"))
        for name in ("kinetic.json", "chart.json", "steps.json", "tokens.json"):
            source = local(base, "examples/motion/" + name)
            if name == "tokens.json":
                shutil.copyfile(source, root / "config/design.json")
            else:
                art = json.loads(source.read_text(encoding="utf-8"))
                for key in ("tokens", "data"):
                    if key in art:
                        art[key] = "config/design.json" if key == "tokens" else "graphics/" + art[key]
                _write(root / "graphics" / name, art)
        for shot in spec["shots"]:
            shot["design"]["file"] = "graphics/" + shot["design"]["file"]
        spec["direction"] = dict(
            premise="A compass turns once. How many marks pass the needle?",
            language="English",
            platform="Portrait",
            tone="Quiet and precise",
            audience="Viewers on phones",
            look="Ink and brass",
            sound="Silent",
        )
    else:
        spec = json.loads(manifest.read_text(encoding="utf-8"))
    spec["mode"] = mode
    spec["purpose"] = purpose_for(mode)
    spec.setdefault("delivery", {"profile": "srgb-h264"})
    groups = {
        "visual": ("fps", "width", "height", "delivery"),
        "audio": ("voices", "mix", "audio", "audio_assets"),
        "render": ("render", "auto_clean_days"),
    }
    spec["config"] = {}
    for group, keys in groups.items():
        values = {k: spec.pop(k) for k in keys if k in spec}
        if values:
            filename = f"config/{group}.json"
            _write(root / filename, values)
            spec["config"][group] = filename
    for shot in spec["shots"]:
        folder = root / "shots" / shot["id"]
        if not folder.exists():
            folder.mkdir(parents=True)
            (folder / "brief.md").write_text(f"# {shot['id']}\n\n{shot['beat']}\n", encoding="utf-8")
    _write(manifest, spec)
    _write(
        root / ".filmkit/project.json",
        dict(
            version=1,
            mode=mode,
            purpose=spec["purpose"],
            template="motion" if motion else "3d",
            kit=sorted(
                path.relative_to(root).as_posix()
                for folder in (
                    ".filmkit/engine",
                    ".filmkit/modules",
                    "filmkit",
                    "skills",
                    "knowledge",
                    "docs",
                )
                for path in (root / folder).rglob("*")
                if path.is_file()
            ),
        ),
    )
    read(root)


def create(base, dest, *, study=False, motion=False, mode=None):
    mode = choose_mode(mode=mode, study=study)
    if not re.fullmatch("[a-z][a-z0-9]*(-[a-z0-9]+)*", dest.name):
        raise ValueError("Use a kebab-case directory name")
    if not (base / "starter/film.json").is_file():
        raise ValueError("Create new projects from the Film Kit source folder")
    dest = dest.absolute()
    if dest.exists() or dest.is_symlink():
        raise ValueError("Choose a new project directory")
    sources = ("starter", "filmkit", "modules", "knowledge", "docs", "skills")
    if any(dest.resolve().is_relative_to(base / name) for name in sources):
        raise ValueError("Keep the new project outside the kit templates")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root = Path(tmp) / "project"

        _starter(base, root, motion)
        for name in ("filmkit", "modules", "knowledge", "docs", "skills"):
            if (base / name).is_dir():
                target = {"filmkit": ".filmkit/engine", "modules": ".filmkit/modules"}.get(name, name)
                shutil.copytree(base / name, root / target, ignore=template_ignore)
        (root / "filmkit").mkdir()
        (root / ".filmkit/engine/__init__.py").rename(root / "filmkit/__init__.py")
        for name in (".gitignore", ".python-version", "pyproject.toml"):
            shutil.copyfile(local(base, name), root / name)
        for folder in (
            "graphics",
            "edits",
            "reviews",
            "assets/models",
            "assets/textures",
            "assets/hdri",
            "assets/fonts",
            "assets/references",
            "audio/voiceover",
            "audio/dialogue",
            "audio/ambience",
            "audio/sfx",
            "audio/music",
            "renders/previews",
            "renders/frames",
            "renders/passes",
            "exports/master",
            "exports/social",
            "exports/covers",
            ".cache",
        ):
            (root / folder).mkdir(parents=True, exist_ok=True)
        _layout(base, root, mode=mode, motion=motion)
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        root.rename(dest)
