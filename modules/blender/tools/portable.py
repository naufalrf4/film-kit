"""Save a self-contained copy without leaking weak append provenance to the worker."""

import sys
from pathlib import Path

import bpy


def export_copy(output):
    """Run only on an isolated background load. The source is never resaved."""
    if not bpy.app.background or not bpy.data.filepath or output.suffix != ".blend":
        raise ValueError("Open the source in a fresh Blender background process and choose a .blend")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if bpy.data.libraries:
        raise ValueError("Localise linked libraries before exporting")
    count = 0
    for item in bpy.data.user_map():
        weak = item.library_weak_reference
        if weak and weak.filepath:
            weak.filepath = ""
            count += 1
    for i, image in enumerate(bpy.data.images):
        if image.packed_files and image.source == "FILE":
            # Keep the file extension for unpacking a private working copy.
            image.filepath_raw = f"//packed/{i:05d}" + Path(bpy.path.abspath(image.filepath_raw)).suffix
    if any(bpy.utils.blend_paths(absolute=True, packed=False)):
        raise ValueError("Pack all actual external dependencies before exporting")
    output.parent.mkdir(parents=True, exist_ok=True)
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(
        filepath=str(output), copy=True, relative_remap=False, compress=True
    ):
        raise RuntimeError("Could not save the portable copy")
    print("Cleared weak append paths", count)


if __name__ == "__main__":
    (out,) = sys.argv[sys.argv.index("--") + 1 :]
    export_copy(Path(out).absolute())
