"""One rigid, untextured solid per GLB. Validate in metres before placement or shading."""

import json
import math
import struct
from pathlib import Path

import bpy
from filmkit.plan import fingerprint

from .validation import geometry, material


def _import(path, sha256):
    path = Path(path)
    if path.suffix.lower() != ".glb" or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a local GLB file")
    actual = fingerprint(path)
    if sha256 is not None and actual != sha256:
        raise ValueError("GLB digest mismatch")
    with path.open("rb") as stream:
        head = stream.read(20)
        if len(head) != 20:
            raise ValueError("Incomplete GLB")
        magic, version, size, length, kind = struct.unpack("<4sIII4s", head)
        if (magic, version, size, kind) != (b"glTF", 2, path.stat().st_size, b"JSON") or length > size - 20:
            raise ValueError("Invalid GLB header")
        meta = json.loads(stream.read(length))
    if (
        len(meta.get("nodes", [])) != 1
        or len(meta.get("meshes", [])) != 1
        or len(meta.get("buffers", [])) != 1
        or "uri" in meta["buffers"][0]
        or any(meta.get(key) for key in ("images", "animations", "skins", "cameras", "extensionsRequired"))
    ):
        raise ValueError("Export one solid with a self-contained buffer and plain PBR material")
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(path.resolve())):
        raise ValueError("Cannot import GLB")
    return actual


def solid(glb, *, bounds, pbr, genus=None, landmarks=(), tolerance=1e-5, sha256=None, build=None):
    """Import one GLB, or pass None and a Blender builder that adds one object. Never mask a bad GLB."""
    if not 0 < tolerance < math.inf or (glb is None and (build is None or sha256 is not None)):
        raise ValueError("Check tolerance, source and fallback builder")
    if bpy.context.scene.unit_settings.scale_length != 1:
        raise ValueError("Use a Blender unit scale of one metre")
    before = set(bpy.data.objects)
    try:
        if glb is None:
            build()
            digest = None
        else:
            digest = _import(glb, sha256)
        added = set(bpy.data.objects) - before
        if len(added) != 1:
            raise ValueError("Expected exactly one new object")
        obj = added.pop()
        bpy.context.view_layer.update()
        obj["filmkit_genus"] = geometry(obj, bounds, landmarks, genus, tolerance)
        material(obj, pbr)
        obj["filmkit_source"] = "GLB" if digest else "Blender"
        if digest:
            obj["filmkit_sha256"] = digest
        return obj
    except Exception:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)
        raise
