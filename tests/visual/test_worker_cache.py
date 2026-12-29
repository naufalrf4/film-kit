import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.farm.bundle import FILES, inspect
from filmkit.farm.worker import work
from filmkit.plan import digest, fingerprint


class ResumeTest(unittest.TestCase):
    def setUp(self):
        root = self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in FILES:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        shutil.copyfile("starter/film.json", root / "film.json")
        manifest = dict(blender="5.3.0", files={rel: fingerprint(root / rel) for rel in FILES})
        (root / "job.json").write_text(json.dumps(manifest))
        self.key = digest(manifest)
        self.frames = root / "results" / self.key
        self.frames.mkdir(parents=True)
        for i in (0, 1):
            frame = self.frames / f"{i:06}.png"
            frame.write_bytes(b"image")
            frame.with_suffix(".sha256").write_text(fingerprint(frame))

    def test_no_startup_when_complete(self):
        with patch("filmkit.farm.worker.version", side_effect=AssertionError("unexpected launch")):
            result = work(self.root, 0, 2)
        self.assertEqual((result["rendered"], result["reused"]), (0, 2))
        with self.assertRaises(ValueError):
            work(self.root, 0, 2, "unrelated")
        with self.assertRaises(ValueError):
            work(self.root, 0, 90)

    def test_symlink_rejected(self):
        target = self.root / "shot.blend"
        target.unlink()
        target.symlink_to("batch.py")
        with self.assertRaisesRegex(ValueError, "local package"):
            inspect(self.root)

    @unittest.skipUnless(shutil.which("blender"), "Needs Blender")
    def test_missing_texture(self):
        cmd = [
            "blender",
            "-b",
            "-t",
            "2",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python-expr",
            "import bpy; m=bpy.data.materials.new('Broken'); m.use_nodes=True; "
            "tree=m.node_tree; i=tree.nodes.new('ShaderNodeTexImage'); "
            "tree.links.new(i.outputs[0],tree.nodes['Principled BSDF'].inputs[0]); "
            "bpy.context.object.data.materials.append(m)",
            "-P",
            "modules/blender/tools/preflight.py",
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing texture", result.stdout)
