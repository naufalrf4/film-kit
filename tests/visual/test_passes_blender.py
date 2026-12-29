"""Exercise CPU Cycles with a moving parcel, an alpha background and two blur settings."""

import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from filmkit import passes


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixtures(folder):
    import bpy

    folder.mkdir()
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 4
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 2
    scene.cycles.use_denoising = False
    scene.render.filepath = str(folder / "untouched.png")
    scene.render.film_transparent = True
    scene.render.resolution_x = 128
    scene.render.resolution_y = 96
    scene.render.resolution_percentage = 50
    scene.view_settings.exposure = 0.5
    layer = scene.view_layers[0]
    layer.name = "Test.Layer"
    layer.pass_cryptomatte_depth = 4
    obj = bpy.data.objects["Cube"]
    obj.name = "Parcel"
    material = bpy.data.materials.new("Orange paper")
    if not material.node_tree:
        material.use_nodes = True
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.14, 0.02, 1)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for frame, x in ((0, -1.0), (4, 1.0)):
        obj.location.x = x
        obj.keyframe_insert(data_path="location", frame=frame)
    scene.frame_set(0)
    for name, blur, layer_blur in (("sharp", False, True), ("blur", True, True), ("layer", True, False)):
        scene.render.use_motion_blur = blur
        layer.use_motion_blur = layer_blur
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{name}.blend"))


class PassesTest(unittest.TestCase):
    def test_optional_reader_and_limits_before_starting_blender(self):
        with tempfile.TemporaryDirectory() as tmp, patch("filmkit.passes.subprocess.run") as run:
            folder = Path(tmp)
            source = folder / "source.blend"
            source.write_bytes(b"test")
            out = folder / "result"
            with patch.dict(sys.modules, {"OpenImageIO": None}):
                self.assertIsNone(passes._reader(False))
                with self.assertRaisesRegex(ValueError, "signature"):
                    passes._inspect(source, {}, None)
                probe = folder / "magic-only.exr"
                probe.write_bytes(bytes.fromhex("76 2f 31 01"))
                self.assertEqual(passes._inspect(probe, {}, None)["status"], "unverified")
                with self.assertRaisesRegex(RuntimeError, "OpenImageIO"):
                    passes.export(source, 0, out, require_verification=True)
            for frame in (-1, 0.5, True):
                with self.assertRaises(ValueError):
                    passes.export(source, frame, out)
            out.symlink_to(folder / "missing")
            with self.assertRaises(FileExistsError):
                passes.export(source, 0, out)
            run.assert_not_called()


@unittest.skipUnless(shutil.which("blender"), "Blender required")
class CyclesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.scenes = cls.root / "scenes"
        subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
                "--",
                cls.scenes,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=90,
        )
        cls.reader = passes._reader(False)

    def check_export(self, name, *, vector):
        source = self.scenes / f"{name}.blend"
        before = fingerprint(source)
        out = self.root / name
        report = passes.export(source, 2, out, require_vector=vector, require_verification=bool(self.reader))
        self.assertEqual({f.name for f in out.iterdir()}, {"frame.exr", "receipt.json"})
        self.assertEqual(json.loads((out / "receipt.json").read_text()), report)
        self.assertEqual(report["scene_sha256"], before)
        self.assertEqual(fingerprint(source), before)
        self.assertFalse((self.scenes / "untouched.png").exists())
        image = out / report["file"]
        self.assertEqual(fingerprint(image), report["sha256"])
        with self.assertRaises(FileExistsError):
            passes.export(source, 2, out)
        spec = report["settings"]
        self.assertEqual(spec["resolution"], [64, 48])
        self.assertEqual(spec["frame"], 2)
        self.assertEqual(
            (spec["engine"], spec["device"], spec["bits"], spec["compression"]), ("CYCLES", "CPU", 32, "ZIP")
        )
        self.assertEqual(spec["color"]["exposure"], 0.5)
        self.assertTrue(spec["color"]["linear_space"])
        self.assertTrue(spec["color"]["view"])
        self.assertEqual(spec["motion_blur"], not vector)
        self.assertEqual(spec["vector"], vector)
        self.assertEqual(spec["vector_omitted"], None if vector else "native_motion_blur")
        check = report["verification"]
        self.assertEqual(check["status"], "verified" if self.reader else "unverified")
        if self.reader:
            self.assertEqual(check["parts"], 8 if vector else 7)
            self.assertEqual(len(check["channels"]), 28 if vector else 24)
            self.assertEqual("Test.Layer.Vector.X" in check["channels"], vector)
            self.assertGreater(check["manifest_entries"]["Test.Layer.CryptoObject"], 0)
            self.assertGreater(check["manifest_entries"]["Test.Layer.CryptoMaterial"], 0)
        return image, spec

    def test_motion_vectors_and_real_channel_values(self):
        image, spec = self.check_export("sharp", vector=True)
        if not self.reader:
            return
        data = self.reader.ImageInput.open(str(image))
        center = {}
        try:
            self.assertFalse(data.spec().get_string_attribute("File"))
            for i in range(data.spec().get_int_attribute("oiio:subimages")):
                self.assertTrue(data.seek_subimage(i, 0))
                part = data.spec()
                pixels = data.read_image(i, 0, 0, part.nchannels, self.reader.FLOAT)
                for j, channel in enumerate(part.channelnames):
                    center[channel.removeprefix("Test.Layer.")] = pixels[24, 32, j]
                    if channel.endswith(".Combined.A"):
                        self.assertEqual(pixels[0, 0, j], 0)
        finally:
            data.close()
        self.assertGreater(center["Combined.R"], center["Combined.B"])
        self.assertEqual(center["Combined.A"], 1)
        self.assertTrue(0 < center["Depth.Z"] < 100)
        self.assertAlmostEqual(math.hypot(*(center[f"Normal.{axis}"] for axis in "XYZ")), 1, places=5)
        self.assertGreater(abs(center["Vector.X"]), 0)
        for kind in ("CryptoObject00", "CryptoMaterial00"):
            self.assertNotEqual(center[f"{kind}.r"], 0)
            self.assertGreater(center[f"{kind}.g"], 0)
        with self.assertRaisesRegex(ValueError, "Missing EXR channels"):
            passes._inspect(image, dict(spec, cryptomatte_depth=6), self.reader)
        damaged = self.root / "truncated.exr"
        damaged.write_bytes(image.read_bytes()[:-32])
        with self.assertRaisesRegex(ValueError, "Unreadable EXR|Missing EXR"):
            passes._inspect(damaged, spec, self.reader)

    def test_native_blur_preserved_and_strict_conflict_rejected(self):
        self.check_export("blur", vector=False)
        rejected = self.root / "rejected"
        with self.assertRaisesRegex(RuntimeError, "Vector conflicts"):
            passes.export(self.scenes / "blur.blend", 2, rejected, require_vector=True)
        self.assertFalse(rejected.exists())

    def test_vector_when_only_the_layer_disables_blur(self):
        self.check_export("layer", vector=True)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        fixtures(Path(sys.argv[sys.argv.index("--") + 1]))
    else:
        unittest.main()


class PortableEXR(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_standalone_worker_entrypoint(self):
        from filmkit.template import create

        project = Path(self.enterContext(tempfile.TemporaryDirectory())) / "short"
        create(Path(__file__).resolve().parents[2], project, study=True)
        child = subprocess.run(
            [
                "blender",
                "-b",
                "-t",
                "2",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                ".filmkit/modules/blender/tools/pass_frame.py",
                "--",
                "--help",
            ],
            cwd=project,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(child.returncode, 0, child.stdout[-1300:] + child.stderr[-400:])
        self.assertIn("usage:", child.stdout)
