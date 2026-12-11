"""Local filename search and explicit Poly Haven metadata lookup."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

KINDS = {
    "model": ".blend .fbx .glb .gltf .obj .abc .usd .usdz .usda .usdc",
    "texture": ".png .jpg .jpeg .webp .exr .hdr .tif .tiff .vdb",
    "sound": ".wav .flac .aif .aiff .mp3 .ogg .m4a",
    "motion": ".bvh .fbx .blend .abc .glb",
    "font": ".ttf .otf .woff .woff2",
    "plate": ".mov .mp4 .webm .mkv .mxf",
}
REMOTE = ("hdri", "texture", "model")
MAPS = {
    "Diffuse": "Base Color",
    "Rough": "Roughness",
    "nor_gl": "Normal",
    "Displacement": "Height",
    "Metal": "Metallic",
}


def find(root, kind, query):
    if root.is_symlink() or not root.is_dir() or not query.strip():
        raise ValueError("Expected an asset directory and a search term")
    terms = query.casefold().split()
    for item in root.rglob("*"):
        relative = item.relative_to(root)
        if any(p.startswith(".") for p in relative.parts) or item.is_symlink():
            continue
        if item.suffix.lower() in KINDS[kind].split() and item.is_file():
            if all(word in str(relative).casefold() for word in terms):
                yield str(relative)


def check_url(url, host="dl.polyhaven.org"):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != host or parts.fragment:
        raise ValueError("Expected a public Poly Haven URL")
    if host == "dl.polyhaven.org" and (parts.query or not parts.path.startswith("/file/ph-assets/")):
        raise ValueError("Expected a Poly Haven asset path")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _open(url):
    request = Request(url, headers={"User-Agent": "FilmKitLocal/1.0 (local film asset library)"})
    return build_opener(_NoRedirect).open(request, timeout=30)


def download(url):
    check_url(url)
    return _open(url)


def _metadata(endpoint):
    url = f"https://api.polyhaven.com/{endpoint}"
    check_url(url, "api.polyhaven.com")
    with _open(url) as response:
        limit = 16 * 1024 * 1024
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Poly Haven metadata exceeds 16 MiB")
    return json.loads(data)


def search(kind, query):
    terms = query.casefold().split()
    if not terms or kind not in REMOTE:
        raise ValueError("Expected an asset type and a search term")
    results = _metadata(f"assets?type={kind}s")
    matches = []
    for key, row in results.items():
        words = " ".join([key, row["name"], row.get("category") or "", *(row.get("tags") or [])])
        if all(term in words.casefold() for term in terms):
            matches.append(dict(id=key, name=row["name"], source=f"https://polyhaven.com/a/{key}"))
    matches.sort(key=lambda row: (-sum(t in row["id"].casefold() for t in terms), row["id"]))
    return dict(provider="Poly Haven", count=len(matches), first=matches[:12])


def polyhaven(asset, resolution, texture_format="jpg", height=False):
    """Return a bounded, inspectable plan before transferring any asset bytes."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", asset) or not re.fullmatch(r"[1-9]\d?k", resolution):
        raise ValueError("Invalid Poly Haven ID or resolution")
    info = _metadata(f"info/{asset}")
    if type(info["type"]) is not int or not 0 <= info["type"] < len(REMOTE):
        raise ValueError("Unsupported Poly Haven asset type")
    kind = REMOTE[info["type"]]
    options = _metadata(f"files/{asset}")
    files = {}
    if kind == "texture":
        if texture_format not in ("jpg", "png"):
            raise ValueError("Choose jpg or png textures")
        formats = {"Diffuse": texture_format, "Rough": texture_format}
        if "Metal" in options:
            formats["Metal"] = texture_format
        if height:
            formats["Displacement"] = "exr"
        else:
            formats["nor_gl"] = texture_format
    else:
        if height or texture_format != "jpg":
            raise ValueError("Texture options require a texture asset")
        formats = {"hdri": "exr"} if kind == "hdri" else {"gltf": "gltf"}

    def include(name, item):
        check_url(item["url"])
        if not re.fullmatch(r"(?:textures/)?[A-Za-z0-9 _.-]+\.(?:jpg|png|exr|gltf|bin)", name):
            raise ValueError("Unexpected Poly Haven file path")
        if (
            name in files
            or type(item["size"]) is not int
            or item["size"] <= 0
            or not re.fullmatch("[a-f0-9]{32}", item["md5"])
        ):
            raise ValueError("Invalid or duplicate file in Poly Haven metadata")
        files[name] = {k: item[k] for k in ("url", "md5", "size")}

    for channel, fmt in formats.items():
        item = options.get(channel, {}).get(resolution, {}).get(fmt)
        if not item:
            raise ValueError(f"Missing {channel}/{resolution}/{fmt} for {asset}")
        filename = unquote(item["url"].split("/")[-1])
        include(filename, item)
        if not filename.endswith("." + fmt):
            raise ValueError("Unexpected file format")
        if channel in MAPS:
            files[filename]["role"] = MAPS[channel]
        for name, dependency in item.get("include", {}).items():
            include(name, dependency)
    return dict(
        provider="Poly Haven",
        id=asset,
        name=info["name"],
        kind=kind,
        resolution=resolution,
        authors=info["authors"],
        dimensions_mm=info.get("dimensions"),
        source=f"https://polyhaven.com/a/{asset}",
        license="CC0-1.0",
        terms="https://polyhaven.com/license",
        files=files,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("kind", choices=KINDS)
    parser.add_argument("query")
    args = parser.parse_args()
    matches = sorted(find(args.root, args.kind, args.query))
    print(json.dumps(dict(count=len(matches), first=matches[:12]), ensure_ascii=False))
