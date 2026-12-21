"""Run with colab exec -s SESSION -f colab_t4.py only in an eligible, authorised T4 session."""

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def prepare():
    if sys.version_info < (3, 11) or not Path("/content").is_dir():
        raise RuntimeError("Expected a Colab runtime with Python 3.11+")
    gpu = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"], text=True
    ).strip()
    if "T4" not in gpu.split(",")[0].split():
        raise RuntimeError(f"Expected T4, found {gpu}")
    print(gpu, flush=True)
    name = "blender-5.3.0-linux-x64"
    sha = "dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05"
    base = Path("/content")
    target = base / name
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            archive = Path(tmp) / "blender.tar.xz"
            url = f"https://download.blender.org/release/Blender5.3/{name}.tar.xz"
            subprocess.run(["curl", "-fsSL", "--max-time", "420", url, "-o", archive], check=True)
            with archive.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != sha:
                    raise ValueError("Blender download checksum mismatch")
            subprocess.run(["tar", "-xf", archive, "-C", tmp], check=True)
            (Path(tmp) / name).rename(target)
    probe = """
import bpy
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'CUDA'
prefs.refresh_devices()
assert bpy.app.version == (5,3,0)
assert any(d.type == 'CUDA' and 'T4' in d.name.split() for d in prefs.devices)
"""
    subprocess.run(
        [target / "blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", probe],
        check=True,
    )
    paths = os.environ["PATH"].split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join([str(target)] + [p for p in paths if p != str(target)])
    print("Film Kit CUDA ready", flush=True)


if __name__ == "__main__":
    prepare()
