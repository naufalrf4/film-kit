"""Create a private, editable recovery copy of one project. No upload or cache traversal."""

import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path

from . import registry
from .pipeline import ledger
from .pipeline.requirements import require, validate_evidence
from .pipeline.stages import enabled
from .plan import digest, edit_path, fingerprint, read, snapshot, visual_inputs
from .records import local, put
from .template import PRODUCTION_NOTES
from .timeline import named_cues, resolve
from .voices import receipts

INDEX = ".filmkit/archive.json"
MARKER = ".filmkit/project.json"


def _read(root, name):
    return json.loads(local(root, name).read_text(encoding="utf-8"))


def _check_name(name, private):
    parts = name.casefold().split("/")
    reserved = {"secrets", "credentials", "private", ".cache", ".git", ".ssh", "__pycache__", "node_modules"}
    if (
        name == INDEX
        or reserved.intersection(parts)
        or any(p.startswith(".env") or p.endswith(".pending") for p in parts)
        or parts[-1].endswith((".key", ".pem", ".p12", ".ppk", ".pfx", ".token"))
        or re.match(r"^(id_rsa|id_ecdsa|id_ed25519|credentials|secrets?)(\.|$)", parts[-1])
    ):
        raise ValueError(f"Keep reserved or sensitive files outside the archive: {name}")
    if ".local." in parts[-1] and not private:
        raise ValueError("Inspect referenced private inputs locally before choosing --include-private")


def _review_files(root, spec, info):
    from .farm.bundle import FILES

    yield ledger.AUTHORITY
    for number in range(1, info["count"] + 1):
        path = f"{ledger.LEDGER}/{number:08d}.json"
        yield path
        for name, sha in _read(root, path)["evidence"].items():
            if fingerprint(local(root, name)) != sha:
                raise ValueError(f"Recover the historical evidence first: {name}")
            yield name
    for task in info["details"].values():
        creator = task.get("mode") == "creator" and task["stage"] == "delivery"
        if task["stage"] != "render" and not creator:
            continue
        results = validate_evidence(root, spec, task, task["evidence"], info["details"])
        for name in task["evidence"]:
            if Path(name).name != "job.json" or not results:
                continue
            base = Path(name).parent
            receipt = results[base.name] if creator else results
            for file in FILES:
                yield (base / file).as_posix()
            for n in range(receipt["first"], receipt["stop"]):
                for suffix in ("png", "sha256"):
                    yield (base / "results" / receipt["job"] / f"{n:06}.{suffix}").as_posix()


def inventory(root, *, include=(), private=False, cut=None):
    """Follow declared files. Unknown scratch trees and environment files stay outside."""
    root = root.resolve()
    spec = read(root, cut)
    production = enabled(root, spec)
    mode = "production" if production else "study"
    if _read(root, "film.json").get("purpose") not in ("production", "study"):
        raise ValueError("Select an explicit project purpose before archiving")
    marker = _read(root, MARKER)
    if marker.get("version") != 1 or not marker.get("kit"):
        raise ValueError("Expected a portable project with a kit file inventory")
    head = None
    names = {
        "film.json",
        MARKER,
        "assets/manifest.json",
        "filmkit/__init__.py",
        "README.md",
        "AGENTS.md",
        ".gitignore",
        ".python-version",
        "pyproject.toml",
    }
    names.update(marker["kit"])
    names.update(_read(root, "film.json").get("config", {}).values())
    if cut is not None:
        selected = edit_path(root, cut).relative_to(root).as_posix()
        names.add(selected)
        names.update(_read(root, selected).get("config", {}).values())
    if production:
        info = ledger.inspect(root, spec, cut=cut)
        require(info, "delivery")
        head = info["head"]
        names.update(_review_files(root, spec, info))
    assets = registry.inspect(root, spec, purpose=mode)
    names.update(assets["files"])
    timeline = resolve(root, spec) if spec.get("mix") else None
    state = snapshot(root, spec, timeline)
    for field in ("voices", "mix", "audio"):
        if spec.get(field):
            names.add(spec[field])
    if timeline and spec.get("voices"):
        for path in receipts(named_cues(root, spec, timeline)).values():
            names.add(path.relative_to(root.resolve()).as_posix())
    names.update(spec.get("graphics", []))
    for shot in spec["shots"]:
        names.update(visual_inputs(spec, shot))
        names.update(item["file"] for item in shot.get("layers", []))
        names.update(item["file"] for item in shot.get("speech", []))
        if "design" in shot:
            from .graphics import dependencies

            # The registered copy of a font is already included by registry.inspect.
            names.update(p for p in dependencies(root, spec, shot) if not Path(p).is_absolute())
        if "plate" in shot:
            names.update(
                (Path(shot["plate"]) / f"{n:06}.png").as_posix() for n in range(shot["in"], shot["out"])
            )
        if "proxy" in shot:
            names.add(shot["proxy"])
        if "simulation" in shot:
            name = shot["simulation"]
            names.add(name)
            receipt = _read(root, name)
            names.update(receipt["inputs"])
            names.update(receipt["files"])
        brief = f"shots/{shot['id']}/brief.md"
        if (root / brief).is_file():
            names.add(brief)
    for name in PRODUCTION_NOTES:
        if (root / name).is_file():
            names.add(name)
    names.update(include)
    if len(names) != len({s.casefold() for s in names}):
        raise ValueError("Case-sensitive file collision in portable archive")
    total = 0
    files = {}
    for name in sorted(names):
        _check_name(name, private)
        path = local(root, name)
        files[name] = fingerprint(path)
        total += path.stat().st_size
    return dict(
        version=1,
        purpose=mode,
        **({"mode": spec["mode"]} if "mode" in spec else {}),
        decision=head,
        edit=digest(state),
        **({"cut": cut} if cut is not None else {}),
        credits=assets["credits"],
        bytes=total,
        files=files,
    )


def verify(root, *, expected=None):
    """Validate a sealed copy without executing any of its scripts."""
    if root.is_symlink():
        raise ValueError("Use an unlinked archive folder")
    record = _read(root, INDEX)
    seal = digest(record)
    if record.get("version") != 1 or not record.get("files") or (expected is not None and seal != expected):
        raise ValueError("Unexpected archive identity")
    names = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Archive must not contain symbolic links")
        if not path.is_dir():
            names.add(path.relative_to(root).as_posix())
    if names != set(record["files"]) | {INDEX}:
        raise ValueError("Archive contents differ from the inventory")
    for name, sha in record["files"].items():
        _check_name(name, True)
        if fingerprint(local(root, name)) != sha:
            raise ValueError(f"Archive checksum mismatch: {name}")
    return dict(seal=seal, files=len(names) - 1, bytes=record["bytes"], purpose=record["purpose"])


def create(root, dest, **kwargs):
    root = root.resolve()
    if dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(root):
        raise ValueError("Choose a new archive folder outside the working project")
    record = inventory(root, **kwargs)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        copy = Path(tmp) / "recovery"
        for name in record["files"]:
            target = copy / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local(root, name), target)
        put(copy, INDEX, record)
        result = verify(copy, expected=digest(record))
        if inventory(root, **kwargs) != record:
            raise ValueError("Project changed during archival")
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        copy.rename(dest)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    for action in ("plan", "create", "verify"):
        cli = sub.add_parser(action)
        if action != "plan":
            cli.add_argument("folder", type=Path)
        if action == "verify":
            cli.add_argument("--expected", help="Separate digest recorded when creating the archive")
        else:
            cli.add_argument("--cut", help="Edit to recover, including its configuration and evidence")
            cli.add_argument(
                "--include", action="append", default=[], help="Additional project-relative file"
            )
            cli.add_argument(
                "--include-private",
                action="store_true",
                help="Include referenced .local. files in this local copy",
            )
    args = parser.parse_args()
    try:
        if args.action == "verify":
            result = verify(args.folder, expected=args.expected)
        else:
            options = dict(include=args.include, private=args.include_private, cut=args.cut)
            if args.action == "create":
                result = create(Path.cwd(), args.folder, **options)
            else:
                result = inventory(Path.cwd(), **options)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
