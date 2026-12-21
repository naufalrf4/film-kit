"""Exercise the real package verifier without starting Blender or an external worker."""

import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.budget import estimate
from filmkit.farm.bundle import FILES
from filmkit.plan import digest, fingerprint


class BudgetTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        self.job = self.home / "job"
        for rel in FILES:
            path = self.job / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        spec = dict(
            version=1,
            width=1080,
            height=1920,
            fps=24,
            shots=[{"in": 10, "out": 16, "id": "hero", "beat": "render", "inputs": ["film.json"]}],
        )
        (self.job / "film.json").write_text(json.dumps(spec))
        manifest = dict(blender="5.3.0", files={rel: fingerprint(self.job / rel) for rel in FILES})
        (self.job / "job.json").write_text(json.dumps(manifest))
        self.key = digest(manifest)
        self.results = self.job / "results" / self.key
        self.results.mkdir(parents=True)
        self.row = dict(
            job=self.key, first=10, stop=13, elapsed=4.5, seconds=4, rendered=2, reused=1, bytes=2000
        )
        self.receipt = self.save("first", self.row)

    def save(self, name, data):
        path = self.home / (name + ".json")
        path.write_text(json.dumps(data))
        return path

    def frame(self, index, valid=True):
        png = self.results / f"{index:06}.png"
        png.write_bytes(b"frame")
        png.with_suffix(".sha256").write_text(fingerprint(png) if valid else "broken")

    def test_only_verified_frames_and_fixed_batches(self):
        for index in (10, 11, 13):
            self.frame(index)
        self.frame(14, valid=False)
        (self.results / "000015.png").write_bytes(b"unstamped")
        result = estimate(self.job, [self.receipt], batch_frames=2)
        self.assertEqual(result["frames"], dict(total=6, verified=3, missing=1, invalid=2, remaining=3))
        forecast = result["forecast"]
        self.assertEqual(forecast["batches"], 2)
        self.assertEqual(forecast["render_seconds"], 6)
        self.assertEqual(forecast["wall_seconds"], 7)
        self.assertEqual(forecast["additional_bytes"], 3 * (1000 + 64))
        self.assertEqual((self.results / "000014.sha256").read_text(), "broken")

    def test_live_batch_ignores_partial_tail_and_refuses_foreign_data(self):
        log = self.home / "batch.log"
        self.frame(10)
        self.frame(11)
        prefix = f"Selected OPTIX test\nFrame folder {self.results}\n"
        log.write_text(prefix + "Frame 10 in 5.000s\nFrame 11 in 3.500s\nFrame 12 in 2")
        result = estimate(self.job, [], live_log=log)
        self.assertEqual(result["frames"]["remaining"], 4)
        self.assertEqual(result["sample"]["last"], 11)
        self.assertEqual(result["forecast"]["render_seconds"], 17)
        self.assertEqual(result["sample"]["bytes_per_frame"], 5)
        with self.assertRaisesRegex(ValueError, "either"):
            estimate(self.job, [self.receipt], live_log=log)
        for invalid in (
            "Frame folder /elsewhere\n",
            prefix + prefix,
            prefix + "Frame 11 in 4s\nFrame 10 in 3s\n",
            prefix + "Frame 24 in 1s\n",
            prefix + "Frame 12 in 1s\n",
            prefix + "Frame 10 in 0s\n",
        ):
            log.write_text(invalid)
            with self.assertRaises(ValueError):
                estimate(self.job, [], live_log=log)

    def test_weighted_batches_setup_and_transfer(self):
        other = self.save(
            "second",
            dict(self.row, first=13, stop=16, seconds=12, elapsed=13.5, rendered=3, reused=0, bytes=6000),
        )
        bundle = sum((self.job / rel).stat().st_size for rel in (*FILES, "job.json"))
        result = estimate(
            self.job, [self.receipt, other], setup_seconds=3, upload_mbps=8, download_mbps=4, batch_frames=3
        )
        sample, forecast = result["sample"], result["forecast"]
        self.assertEqual(sample["batch_rate_range"], [2, 4])
        self.assertEqual(sample["seconds_per_frame"], 3.2)
        self.assertEqual(sample["bytes_per_frame"], 1600)
        self.assertEqual(forecast["worker_overhead_seconds"], 2)
        self.assertEqual(forecast["upload_seconds"], round(bundle / 1e6, 3))
        predicted = 3 + 6 * 3.2 + 2 + bundle / 1e6 + 6 * 1664 / 5e5
        self.assertEqual(forecast["wall_seconds"], round(predicted, 3))

    def test_reused_receipt_does_not_imply_free_rendering(self):
        reused = self.save("cached", dict(self.row, elapsed=0.1, rendered=0, reused=3, seconds=0, bytes=0))
        with self.assertRaisesRegex(ValueError, "Reused-only"):
            estimate(self.job, [reused])
        mixed = estimate(self.job, [self.receipt, reused])
        self.assertEqual(mixed["forecast"]["wall_seconds"], 12.5)
        for index in range(10, 16):
            self.frame(index)
        finished = estimate(self.job, [reused], setup_seconds=20, upload_mbps=1, download_mbps=1)
        self.assertEqual(finished["forecast"]["wall_seconds"], 0)
        self.assertEqual(finished["forecast"]["additional_bytes"], 0)
        self.assertIsNone(finished["sample"]["seconds_per_frame"])

    def test_inconsistent_and_stale_receipts(self):
        for change in (
            dict(job="stale"),
            dict(first=9),
            dict(stop=17),
            dict(rendered=True),
            dict(rendered=1),
            dict(reused=-1),
            dict(seconds=8),
            dict(elapsed=float("nan")),
            dict(seconds=0),
            dict(bytes=0),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                estimate(self.job, [self.save("invalid", dict(self.row, **change))])
        with self.assertRaises(ValueError):
            estimate(self.job, [self.receipt, self.receipt])
        (self.job / "shot.blend").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "checksum"):
            estimate(self.job, [self.receipt])

    @patch("filmkit.budget.shutil.disk_usage")
    def test_limits_and_local_disk(self, disk):
        disk.return_value.free = 20
        result = estimate(
            self.job,
            [self.receipt],
            limits=[
                ("tokens", 100, 100),
                ("elevenlabs_credits", 20, 25),
                ("revisions", 4, 3),
                ("ram_mib", 12, 32),
                ("vram_mib", 20, 16),
                ("wall_seconds", 1, 13),
                ("disk_mib", 2, 2),
            ],
        )
        self.assertCountEqual(
            result["flags"], ["tokens", "revisions", "vram_mib", "wall_seconds", "disk_mib", "local_disk"]
        )
        self.assertEqual(result["limits"]["wall_seconds"]["remaining"], -0.5)
        self.assertEqual(result["limits"]["elevenlabs_credits"]["remaining"], 5)

    def test_invalid_controls_and_destination(self):
        for opts in (
            dict(setup_seconds=-1),
            dict(batch_frames=True),
            dict(batch_frames=0),
            dict(upload_mbps=0),
            dict(download_mbps=float("inf")),
            dict(limits=[("tokens", 1.5, 100)]),
            dict(limits=[("other", 1, 100)]),
        ):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                estimate(self.job, [self.receipt], **opts)
        self.results.rmdir()
        self.results.symlink_to(self.home)
        with self.assertRaisesRegex(ValueError, "results"):
            estimate(self.job, [self.receipt])

    def test_seeded_resume_patterns(self):
        rng = random.Random(77)
        for _ in range(12):
            width = rng.randint(1, 7)
            pending = set()
            for i in range(10, 16):
                if rng.random() < 0.5:
                    pending.add(i)
                self.frame(i, i not in pending)
            data = estimate(self.job, [self.receipt], batch_frames=width)
            groups = sum(
                any(i in pending for i in range(start, min(16, start + width)))
                for start in range(10, 16, width)
            )
            self.assertEqual(data["forecast"]["wall_seconds"], 2 * len(pending) + 0.5 * groups)

    def test_strict_cli(self):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "filmkit.budget",
                self.job,
                self.receipt,
                "--limit",
                "tokens",
                "10",
                "10",
                "--strict",
            ],
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["flags"], ["tokens"])
