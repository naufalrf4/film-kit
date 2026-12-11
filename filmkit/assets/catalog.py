"""Versioned local assets with a source receipt and an offline integrity check."""

import argparse
import errno
import hashlib
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .assets import KINDS, REMOTE, download, polyhaven, search
from .plan import digest, fingerprint


def _root(root):
    root = root.expanduser()
    if root.is_symlink():
        raise ValueError("Use a real catalog directory")
    return root.resolve()


def _entry(root, plan):
    return root / f"asset-{digest(plan)}"


def _path(folder, name):
    path = folder / name
    if (
        not name
        or Path(name).is_absolute()
        or ".." in Path(name).parts
        or any(p.startswith(".") for p in Path(name).parts)
        or path.is_symlink()
        or path.resolve() != path
    ):
        raise ValueError(f"Unsafe catalog path: {name}")
    return path


def _read(folder, verify=False, *, terms=()):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid catalog entry")
    receipt = json.loads(_path(folder, "record.json").read_text())
    plan = receipt["asset"]
    hashes = receipt["sha256"]
    if folder != _entry(folder.parent, plan) or not hashes or hashes.keys() != plan["files"].keys():
        raise ValueError(f"Invalid receipt in {folder}")
    if terms:
        names = " ".join([plan["kind"], plan["name"], plan["provider"], *plan["files"]]).casefold()
        if not all(term in names for term in terms):
            return None
    for name, sha in hashes.items():
        path = _path(folder, name)
        info = plan["files"][name]
        if not path.is_file() or path.stat().st_size != info["size"]:
            raise ValueError(f"Missing file or wrong size: {path}")
        if verify:
            with path.open("rb") as stream:
                if _transfer(stream, info) != sha:
                    raise ValueError(f"Digest mismatch: {path}")
    return dict(folder=str(folder), **receipt)


def pbr_maps(folder):
    """Load and verify one material before passing it to scene.surface.pbr."""
    folder = _root(folder)
    asset = _read(folder, verify=True)["asset"]
    if asset["kind"] != "texture" or asset["provider"] != "Poly Haven":
        raise ValueError("Expected a cataloged Poly Haven texture")
    return {info["role"]: folder / name for name, info in asset["files"].items()}


def inventory(root, query="", *, verify=False):
    root = _root(root)
    if not root.is_dir():
        raise ValueError("Catalog directory not found")
    found = []
    terms = query.casefold().split()
    for folder in sorted(root.glob("asset-*")):
        item = _read(folder, verify, terms=terms)
        if item is None:
            continue
        asset = item["asset"]
        found.append(
            dict(
                folder=item["folder"],
                name=asset["name"],
                kind=asset["kind"],
                provider=asset["provider"],
                license=asset["license"],
                source=asset["source"],
                files=list(asset["files"]),
            )
        )
    if verify and not terms and not found:
        raise ValueError("No entries to verify")
    return dict(count=len(found), verified=verify, first=found[:12])


def _transfer(source, info, out=None):
    size = 0
    sha = hashlib.sha256()
    # Poly Haven supplies MD5 as a transport checksum. Keep SHA-256 for local identity.
    md5 = hashlib.md5(usedforsecurity=False) if "md5" in info else None
    while block := source.read(min(1024 * 1024, info["size"] - size + 1)):
        size += len(block)
        if size > info["size"]:
            raise ValueError("Asset larger than announced")
        sha.update(block)
        if md5 is not None:
            md5.update(block)
        if out is not None:
            out.write(block)
    if size != info["size"] or (md5 and md5.hexdigest() != info["md5"]):
        raise ValueError("Incomplete file or checksum mismatch")
    if "sha256" in info and sha.hexdigest() != info["sha256"]:
        raise ValueError("Digest mismatch, source changed")
    return sha.hexdigest()


def _share(store, path, sha):
    """Immutable versions share identical payloads without linking the user's originals."""
    blob = store / sha
    path.chmod(0o400)
    try:
        blob.hardlink_to(path)
    except FileExistsError:
        if blob.is_symlink() or not blob.is_file() or fingerprint(blob) != sha:
            raise ValueError(f"Invalid shared object: {blob}")
        path.unlink()
        path.hardlink_to(blob)


def _save(root, plan, local=None):
    root = _root(root)
    target = _entry(root, plan)
    if target.exists() or target.is_symlink():
        return _read(target, verify=True)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    store = root / ".objects"
    if store.is_symlink():
        raise ValueError("Invalid shared storage path")
    store.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".import-") as tmp:
        folder = Path(tmp) / "bundle"
        folder.mkdir(mode=0o700)
        hashes = {}
        for name, info in plan["files"].items():
            dest = _path(folder, name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            source = local.open("rb") if local is not None else download(info["url"])
            with source, dest.open("xb") as out:
                hashes[name] = _transfer(source, info, out)
        for name in hashes:
            if Path(name).suffix.lower() == ".gltf":
                model = json.loads((folder / name).read_text())
                for slot in (*model.get("images", []), *model.get("buffers", [])):
                    uri = slot.get("uri")
                    if uri and not uri.startswith("data:") and uri not in hashes:
                        raise ValueError("Unbundled glTF dependency, use a self-contained GLB")
        for name, sha in hashes.items():
            _share(store, folder / name, sha)
        receipt = dict(asset=plan, sha256=hashes)
        (folder / "record.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False))
        try:
            folder.rename(target)
        except OSError as exc:
            # Another worker may have published this exact bundle during transfer.
            if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                raise
            return _read(target, verify=True)
    return _read(target)


def add(root, path, source, author, license_name, kind=None):
    matches = [k for k, suffixes in KINDS.items() if path.suffix.lower() in suffixes.split()]
    if path.is_symlink() or not path.is_file() or not path.stat().st_size or not matches:
        raise ValueError("Expected a supported nonempty regular file")
    if kind and kind not in matches:
        raise ValueError("File type does not match kind")
    url = urlsplit(source)
    if (
        url.username
        or url.password
        or url.query
        or url.fragment
        or not all(s.strip() for s in (source, author, license_name))
    ):
        raise ValueError("Supply author, license and a plain source reference without credentials or query")
    info = dict(size=path.stat().st_size, sha256=fingerprint(path))
    plan = dict(
        provider="Local",
        name=path.name,
        kind=kind or matches[0],
        authors=[author],
        source=source,
        license=license_name,
        files={path.name: info},
    )
    return _save(root, plan, path)


def fetch(root, asset, resolution="1k", *, apply=False, max_mib=128, texture_format="jpg", height=False):
    plan = polyhaven(asset, resolution, texture_format, height)
    size = sum(row["size"] for row in plan["files"].values())
    if not apply:
        return dict(asset=plan, bytes=size, download=False)
    if type(max_mib) is not int or not 0 < size <= max_mib * 1024 * 1024:
        raise ValueError(f"Bundle of {size} bytes exceeds the download limit")
    return _save(root, plan)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    lookup = cmds.add_parser("search", help="Query the public Poly Haven API")
    lookup.add_argument("kind", choices=REMOTE)
    lookup.add_argument("query")
    get = cmds.add_parser("fetch", help="Inspect a Poly Haven bundle before download")
    put = cmds.add_parser("add", help="Copy one local file with a source receipt")
    show = cmds.add_parser("list", help="Find cataloged assets offline")
    check = cmds.add_parser("verify", help="Read and verify all cataloged files offline")
    for command in (get, put, show, check):
        command.add_argument("root", type=Path)
    get.add_argument("asset")
    get.add_argument("--resolution", default="1k")
    get.add_argument("--max-mib", type=int, default=128)
    get.add_argument("--texture-format", choices=("jpg", "png"), default="jpg")
    get.add_argument("--height", action="store_true", help="EXR height instead of OpenGL normal")
    get.add_argument("--download", action="store_true")
    put.add_argument("file", type=Path)
    put.add_argument("--kind", choices=KINDS)
    for field in ("source", "author", "license"):
        put.add_argument("--" + field, required=True)
    show.add_argument("query", nargs="?", default="")
    args = cli.parse_args()
    if args.command == "search":
        return search(args.kind, args.query)
    if args.command == "fetch":
        return fetch(
            args.root,
            args.asset,
            args.resolution,
            apply=args.download,
            max_mib=args.max_mib,
            texture_format=args.texture_format,
            height=args.height,
        )
    if args.command == "add":
        return add(args.root, args.file, args.source, args.author, args.license, args.kind)
    return inventory(args.root, getattr(args, "query", ""), verify=args.command == "verify")


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (KeyError, ValueError, TypeError, OSError) as error:
        raise SystemExit(str(error))
