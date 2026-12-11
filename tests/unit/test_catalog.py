"""Offline Poly Haven fixtures and library corruption checks."""

import hashlib
import io
import json
import random
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from filmkit.catalog import add, fetch, inventory, pbr_maps

from filmkit.assets import download, polyhaven, search


def resource(name, data):
    return dict(
        url="https://dl.polyhaven.org/file/ph-assets/" + name,
        size=len(data),
        md5=hashlib.md5(data, usedforsecurity=False).hexdigest(),
    )


class CatalogTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        self.root = self.home / "library"
        self.sample = self.home / "sound.wav"
        self.sample.write_bytes(b"sample")
        self.info = dict(type=1, name="Cobblestone", authors={"Artist": "Scan"}, dimensions=[2000, 2000])
        self.maps = {}
        self.payloads = {}
        for role in ("Diffuse", "Rough", "nor_gl", "Displacement", "Metal"):
            fmt = "exr" if role == "Displacement" else "jpg"
            data = role.encode()
            item = resource(f"stone_{role}.{fmt}", data)
            self.maps[role] = {"1k": {fmt: item}}
            self.payloads[item["url"]] = data
        network = patch("filmkit.assets._open", side_effect=self.response)
        self.network = network.start()
        self.addCleanup(network.stop)

    def response(self, url):
        if url == "https://api.polyhaven.com/info/stone":
            return io.BytesIO(json.dumps(self.info).encode())
        if url == "https://api.polyhaven.com/files/stone":
            return io.BytesIO(json.dumps(self.maps).encode())
        return io.BytesIO(self.payloads[url])

    def register(self, path, author="Owner"):
        return add(self.root, path, "own recording", author, "personal use")

    def test_import_dedup_version_and_no_network(self):
        a = self.register(self.sample)
        b = self.register(self.sample, "Owner alias")
        self.assertEqual(a, self.register(self.sample))
        self.assertNotEqual(a["folder"], b["folder"])
        first = Path(a["folder"]) / self.sample.name
        self.assertTrue(first.samefile(Path(b["folder"]) / self.sample.name))
        self.assertFalse(first.samefile(self.sample))
        self.sample.write_bytes(b"later")
        self.assertNotEqual(a["folder"], self.register(self.sample)["folder"])
        self.assertEqual(first.read_bytes(), b"sample")
        self.assertEqual(inventory(self.root, "sound", verify=True)["count"], 3)
        self.assertEqual(inventory(self.root, "stone")["count"], 0)
        self.network.assert_not_called()

    def test_verify_bytes_and_receipt(self):
        entry = self.register(self.sample)
        folder = Path(entry["folder"])
        path = folder / self.sample.name
        path.unlink()
        path.write_bytes(b"damage")
        with self.assertRaisesRegex(ValueError, "Digest"):
            inventory(self.root, verify=True)
        with self.assertRaises(ValueError):
            self.register(self.sample)
        record = folder / "record.json"
        receipt = json.loads(record.read_text())
        receipt["asset"]["license"] = "CC0"
        record.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "receipt"):
            inventory(self.root)

    def test_block_symlinks_and_sensitive_sources(self):
        for value in ("", "https://user:pass@host", "https://host/path?token=test"):
            with self.assertRaises(ValueError):
                add(self.root, self.sample, value, "Me", "Owned")
        self.root.symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.register(self.sample)
        self.root.unlink()
        self.root.mkdir()
        (self.root / ".objects").symlink_to(self.home)
        with self.assertRaises(ValueError):
            self.register(self.sample)
        self.assertEqual(list(self.root.glob("asset-*")), [])

    def test_search_credits_and_local_filter(self):
        url = "https://api.polyhaven.com/assets?type=textures"
        self.payloads[url] = json.dumps(
            {"stone": dict(name="Stone", tags=["worn"]), "other": dict(name="Clay", tags=None)}
        ).encode()
        result = search("texture", "worn stone")
        self.assertEqual(result["provider"], "Poly Haven")
        self.assertEqual(result["first"][0]["id"], "stone")
        self.network.assert_called_once_with(url)

    def test_inspect_then_fetch_reuse_and_verified_maps(self):
        preview = fetch(self.root, "stone")
        self.assertFalse(preview["download"])
        self.assertEqual(self.network.call_count, 2)
        self.assertFalse(self.root.exists())
        entry = fetch(self.root, "stone", apply=True)
        self.assertEqual(entry["asset"]["license"], "CC0-1.0")
        self.assertEqual(entry["asset"]["authors"], self.info["authors"])
        maps = pbr_maps(Path(entry["folder"]))
        self.assertEqual(set(maps), {"Roughness", "Metallic", "Normal", "Base Color"})
        self.assertEqual(maps["Normal"].read_bytes(), b"nor_gl")
        self.network.reset_mock()
        self.assertEqual(fetch(self.root, "stone", apply=True), entry)
        self.assertEqual(self.network.call_count, 2)
        other = fetch(self.root, "stone", apply=True, height=True)
        other_maps = pbr_maps(Path(other["folder"]))
        self.assertIn("Height", other_maps)
        self.assertNotIn("Normal", other_maps)
        self.assertTrue(other_maps["Base Color"].samefile(maps["Base Color"]))

    def test_interruption_and_validation_leave_no_bundle(self):
        rng = random.Random(152)
        url = self.maps["Rough"]["1k"]["jpg"]["url"]
        for size in (4, 5, 6, 1024):
            self.payloads[url] = rng.randbytes(size)
            with self.assertRaises(ValueError):
                fetch(self.root, "stone", apply=True)
            self.assertFalse(list(self.root.glob("asset-*")))
            self.assertFalse(list(self.root.glob(".import-*")))
        del self.maps["Rough"]
        with self.assertRaisesRegex(ValueError, "Missing Rough"):
            fetch(self.root, "stone", apply=True)

    def test_limits_and_source_allowlist(self):
        for ref in ("../etc", "asset?token", "", "/etc", "https://example.org"):
            with self.assertRaises(ValueError):
                polyhaven(ref, "1k")
        for url in (
            "http://dl.polyhaven.org/file/ph-assets/t.jpg",
            "file:///tmp/other",
            "https://dl.polyhaven.org.evil/file/ph-assets/t.jpg",
            "https://bad@dl.polyhaven.org/",
        ):
            with self.assertRaises(ValueError):
                download(url)
        self.network.assert_not_called()
        with self.assertRaises(ValueError):
            fetch(self.root, "stone", apply=True, max_mib=0)
        self.assertFalse(self.root.exists())

    def test_gltf_include_is_preserved_and_restricted(self):
        self.info["type"] = 2
        data = b'{"images":[{"uri":"textures/street.jpg"}]}'
        main = resource("street.gltf", data)
        side = resource("street.jpg", b"image")
        self.payloads[main["url"]] = data
        self.payloads[side["url"]] = b"image"
        self.maps = {"gltf": {"1k": {"gltf": main}}}
        for invalid in ("../street.jpg", "/street.jpg", "textures/../secret.jpg", "other.jpg"):
            main["include"] = {invalid: side}
            with self.assertRaises(ValueError):
                fetch(self.root, "stone", apply=True)
        main["include"] = {"textures/street.jpg": side}
        entry = fetch(self.root, "stone", apply=True)
        self.assertEqual((Path(entry["folder"]) / "textures/street.jpg").read_bytes(), b"image")
        self.assertEqual(inventory(self.root, verify=True)["count"], 1)

    def test_missing_local_dependencies_and_broken_links(self):
        model = self.home / "scene.gltf"
        model.write_text('{"buffers":[{"uri":"../source.bin"}]}')
        with self.assertRaisesRegex(ValueError, "glTF"):
            self.register(model)
        item = self.register(self.sample)
        path = Path(item["folder"]) / self.sample.name
        path.unlink()
        path.symlink_to(self.sample)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            inventory(self.root, verify=True)

    def test_parallel_import_reuses_published_bundle(self):
        sync = Barrier(4, timeout=10)
        rename = Path.rename

        def publish(source, destination):
            sync.wait()
            return rename(source, destination)

        with patch.object(Path, "rename", publish), ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(self.register, [self.sample] * 4))
        self.assertEqual(len({row["folder"] for row in results}), 1)
        self.assertEqual(inventory(self.root, verify=True)["count"], 1)
        self.assertFalse(list(self.root.glob(".import-*")))

    def test_targeted_verification_only_reads_matching_payloads(self):
        self.register(self.sample)
        other = self.home / "other.wav"
        other.write_bytes(b"second")
        damaged = Path(self.register(other)["folder"]) / other.name
        damaged.unlink()
        damaged.write_bytes(b"broken")
        result = inventory(self.root, self.sample.name, verify=True)
        self.assertEqual(result["count"], 1)
        self.assertEqual(inventory(self.root, "unknown", verify=True)["count"], 0)
        with self.assertRaisesRegex(ValueError, "Digest"):
            inventory(self.root, verify=True)
