"""Project-local immutable records and portable, content-addressed file references."""

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path, PureWindowsPath

from .plan import fingerprint


def local(root, name):
    if (
        not isinstance(name, str)
        or not name.strip()
        or "\\" in name
        or PureWindowsPath(name).drive
        or Path(name).is_absolute()
        or any(p in {"", ".", ".."} for p in name.split("/"))
    ):
        raise ValueError(f"Use a portable relative path: {name!r}")
    origin = root.resolve()
    path = origin / name
    if path.resolve() != path or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Missing, empty or linked file: {name}")
    return path


def hashes(root, names):
    return {name: fingerprint(local(root, name)) for name in names}


@contextmanager
def new_record(root, name):
    """Publish a complete record only if its slot is still free."""
    origin = root.resolve()
    dest = origin / name
    if dest.resolve() != dest or not dest.is_relative_to(origin) or ".." in dest.parts:
        raise ValueError("Record destination must be inside the project")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp) / "record"
        yield path
        try:
            dest.hardlink_to(path)
        except FileExistsError as exc:
            raise FileExistsError(f"Record exists, refresh state before retrying: {name}") from exc


def put(root, name, data):
    with new_record(root, name) as path:
        with path.open("x", encoding="utf-8") as output:
            json.dump(data, output, ensure_ascii=False, allow_nan=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
    return root.resolve() / name
