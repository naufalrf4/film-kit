"""Disposable media products. A matching file hash alone cannot identify the recipe that made it."""

import tempfile
from pathlib import Path

from .plan import digest, fingerprint


def group(cache, label):
    if not label or Path(label).name != label or label == "..":
        raise ValueError("Expected one cache group")
    directory = cache / label
    if cache.is_symlink() or directory.is_symlink():
        raise ValueError("Unexpected cache symlink")
    return directory


def location(cache, label, recipe):
    folder = group(cache, label) / digest(["cache-v2", label, recipe])
    if folder.is_symlink():
        raise ValueError("Unexpected cache symlink")
    return folder


def media(cache, label, name, recipe, build):
    """Reuse or rebuild one product. Keep the old entry intact until encoding and validation finish."""
    if not name or Path(name).name != name or name in {"..", "sha256"}:
        raise ValueError("Expected one media filename")
    folder = location(cache, label, recipe)
    output, stamp = folder / name, folder / "sha256"

    def seal(path):
        return digest([folder.name, name, fingerprint(path)]).encode("ascii")

    if output.is_symlink() or stamp.is_symlink():
        raise ValueError("Unexpected cache symlink")
    if output.is_file() and stamp.is_file() and stamp.read_bytes() == seal(output):
        stamp.touch()
        return output
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        clip, receipt = Path(tmp) / name, Path(tmp) / stamp.name
        build(clip)
        if not clip.is_file() or clip.is_symlink() or not clip.stat().st_size:
            raise ValueError("Encoder did not return a local media file")
        receipt.write_bytes(seal(clip))
        clip.replace(output)
        receipt.replace(stamp)
    return output
