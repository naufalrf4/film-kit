"""blender -b scene.blend --python-exit-code 1 -P still.py -- ID FRAME NEW.png"""

import os
import sys
import tempfile
from pathlib import Path

name, local, target = sys.argv[sys.argv.index("--") + 1 :]
sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parents[3])]
from filmkit.plan import read

spec = read(Path.cwd())
shot = next(s for s in spec["shots"] if s["id"] == name)
path = Path(target).absolute()
if path.is_symlink() or path.exists() or path.suffix != ".png" or not shot["in"] <= int(local) < shot["out"]:
    raise ValueError("Expected unused PNG and frame inside the shot")
from filmkit.plan import bake_stamps, render_settings

from modules.blender.rendering.quality import configure, render_png, verify_bake

scene = configure(dict(spec, render=render_settings(spec, shot)))
verify_bake(scene, bake_stamps(Path.cwd(), spec, shot))
path.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
    staged = Path(tmp) / path.name
    render_png(scene, int(local), staged)
    os.link(staged, path)
