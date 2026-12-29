import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from filmkit.farm.bundle import inspect, stage, verify
from filmkit.farm.schedule import split
from filmkit.farm.transport import remote
from filmkit.media import probe, verify_video
from filmkit.plates import ingest

from filmkit.delivery import finish


class FarmTest(unittest.TestCase):
    def test_split(self):
        rng = random.Random(17)
        for _ in range(50):
            end = rng.randint(8, 400)
            rates = [rng.uniform(0.1, 20) for _ in range(rng.randint(1, 12))]
            jobs = split(7, end, rates)
            self.assertEqual([f for j in jobs for f in range(j["first"], j["stop"])], list(range(7, end)))
        self.assertEqual(split(0, 30, [1, 2])[0]["stop"], 20)
        with self.assertRaises(ValueError):
            split(0, 1, [0])
        with self.assertRaises(ValueError):
            remote(None, "-oProxyCommand", 0, 1)

    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_isolated_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            root = home / "example"
            subprocess.run([sys.executable, "-m", "filmkit", "new", "--study", root], check=True)
            from filmkit.plan import read

            spec = read(root)
            spec.update(width=128, height=192, audio="private.wav")
            spec["shots"][0]["render"] = {"samples": 1, "threshold": 0.04}
            (root / "film.json").write_text(json.dumps(spec))
            (root / ".env").write_text("test")
            subprocess.run(
                [
                    "blender",
                    "-b",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "-P",
                    ".filmkit/modules/blender/tools/courtyard.py",
                    "--",
                    "platform",
                    "demo.blend",
                ],
                check=True,
                cwd=root,
                stdout=subprocess.DEVNULL,
            )
            package = home / "platform"
            key = stage(root, "platform", root / "demo.blend", package)
            settings = json.loads((package / "film.json").read_text())["render"]
            self.assertEqual((settings["samples"], settings["threshold"]), (1, 0.04))
            self.assertNotIn("private.wav", (package / "film.json").read_text())
            self.assertFalse((package / ".env").exists())
            worker = home / "isolated"
            shutil.copytree(package, worker)
            cmd = [sys.executable, "-m", "filmkit.farm.worker", "0", "1", key]
            subprocess.run(cmd, check=True, cwd=worker, stdout=subprocess.DEVNULL)
            results = worker / "results" / key
            original = verify(results, 0, 1)
            frame = results / "000000.png"
            tags = probe(frame, "-show_frames")["frames"][0]
            self.assertEqual(tags["color_transfer"], "iec61966-2-1")
            self.assertIn("Frame", tags["tags"])
            self.assertNotIn(str(home), json.dumps(tags))
            self.assertFalse(set(tags["tags"]) & {"File", "Date", "RenderTime", "Hostname", "Memory"})
            self.assertFalse(any(k.startswith("cycles.") and k.endswith("_time") for k in tags["tags"]))
            (results / "000000.png").write_bytes(b"x")
            with self.assertRaises(ValueError):
                verify(results, 0, 1)
            subprocess.run(cmd, check=True, cwd=worker, stdout=subprocess.DEVNULL)
            self.assertEqual(verify(results, 0, 1), original)
            (worker / "shot.blend").write_bytes(b"damaged")
            with self.assertRaises(ValueError):
                inspect(worker)

            if shutil.which("rsync"):
                # Exercise real rsync and the worker without network or an SSH daemon.
                node = home / "node"
                node.mkdir()
                ssh = home / "ssh"
                ssh.write_text("""#!/bin/sh
set -eu
cd "$TEST_NODE"
while [ "$1" != render-test ]; do shift; done
shift
if [ "$1" = rsync ]; then exec "$@"; fi
exec sh -c "$1"
""")
                ssh.chmod(0o700)
                with patch.dict(os.environ, PATH=str(home) + ":" + os.environ["PATH"], TEST_NODE=str(node)):
                    remote(package, "render-test", 0, 1)
                self.assertEqual(verify(package / "results" / key, 0, 1), original)
            from filmkit.farm.colab import run as colab_run

            fake = home / "colab"
            fake.write_text("""#!/usr/bin/env python3
import sys, os, shutil
from pathlib import Path
node=Path(os.environ["TEST_NODE"])
cmd=sys.argv[1]
if cmd=="exec":
    text=Path(sys.argv[sys.argv.index("-f")+1]).read_text()
    exec(text.replace("Path('/content')","Path("+repr(str(node))+")"))
elif cmd=="upload":
    shutil.copyfile(sys.argv[-2],node/Path(sys.argv[-1]).name)
elif cmd=="download":
    shutil.copyfile(node/Path(sys.argv[-2]).name,sys.argv[-1])
else:
    raise ValueError(cmd)
""")
            fake.chmod(0o700)
            instance = home / "colab-node"
            instance.mkdir()
            with patch.dict(os.environ, PATH=str(home) + ":" + os.environ["PATH"], TEST_NODE=str(instance)):
                colab_run(package, "local-fixture", 0, 1)
            self.assertEqual(verify(package / "results" / key, 0, 1), original)

            spec["shots"] = spec["shots"][:1]
            spec["shots"][0]["out"] = 1
            spec["audio"] = None
            finish(root, spec, home, None, home / "test.mp4")
            self.assertGreater((home / "test.mp4").stat().st_size, 0)
            ingest(package / "results" / key / "000000.png", root / "plates/replay", 1, spec["fps"])
            spec["shots"].append(
                {"id": "replay", "plate": "plates/replay", "in": 0, "out": 1, "beat": "Replay"}
            )
            finish(root, spec, home, None, home / "mixed.mp4")
            verify_video(home / "mixed.mp4", spec, True)
            (root / "shots/platform/brief.md").write_text("revised")
            with self.assertRaisesRegex(ValueError, "Visual inputs changed"):
                finish(root, spec, home, None, home / "stale.mp4")
