"""Native Colab CLI adapter. Only existing, explicitly named sessions."""

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from filmkit.farm.bundle import FILES, inspect, verify

CHUNK = 6 * 1024 * 1024


def execute(session, work, code):
    script = work / "task.py"
    script.write_text(code)
    result = subprocess.run(
        ["colab", "exec", "-s", session, "-f", script, "--timeout", "900"],
        text=True,
        check=True,
        stdout=subprocess.PIPE,
    )
    for line in reversed(result.stdout.splitlines()):
        if line.startswith("FILMKIT "):
            return json.loads(line[8:])
    raise RuntimeError("No Colab completion receipt. Check the named session before retrying.")


def run(folder, session, first, stop):
    key, version, shot = inspect(folder)
    if not shot["in"] <= first < stop <= shot["out"]:
        raise ValueError("Range outside shot")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prefix = f"fk-{key}"
        common = f"""from pathlib import Path
import subprocess, sys, hashlib, json
base = Path('/content')
job = base / '{prefix}'
job.mkdir(exist_ok=True)
"""
        ready = execute(
            session,
            work,
            common
            + f"""
v = subprocess.check_output(['blender','--version'], text=True).splitlines()[0].split()[1]
if v != '{version}' or sys.version_info < (3,11):
    raise RuntimeError('Need Blender {version} and Python 3.11+')
print('FILMKIT '+json.dumps((job/'ready').exists()))
""",
        )
        setup = ""
        if not ready:
            pieces = []
            for rel in (*FILES, "job.json"):
                with (folder / rel).open("rb") as src:
                    while chunk := src.read(CHUNK):
                        name = f"{prefix}-{len(pieces)}"
                        part = work / name
                        part.write_bytes(chunk)
                        subprocess.run(
                            ["colab", "upload", "-s", session, part, "content/" + name], check=True
                        )
                        part.unlink()
                        pieces.append((rel, name, hashlib.sha256(chunk).hexdigest()))
            setup = f"""
for rel in {FILES + ("job.json",)!r}:
    path = job / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'')
for rel, name, sha in {pieces!r}:
    chunk = (base/name).read_bytes()
    if hashlib.sha256(chunk).hexdigest() != sha:
        raise RuntimeError('Damaged upload')
    with (job/rel).open('ab') as dest:
        dest.write(chunk)
    (base/name).unlink()
(job/'ready').touch()
"""
        tag = f"{prefix}-{first}-{stop}"
        parts = execute(
            session,
            work,
            common
            + setup
            + f"""
subprocess.run([sys.executable,'-m','filmkit.farm.worker','{first}','{stop}','{key}'],cwd=job,check=True)
results = job/'results'/'{key}'
import zipfile
archive = job/'{tag}.zip'
with zipfile.ZipFile(archive,'w') as z:
    for i in range({first},{stop}):
        for ext in ('png','sha256'):
            name = f'{{i:06}}.{{ext}}'
            z.write(results/name, name)
parts = []
with archive.open('rb') as src:
    while chunk := src.read({CHUNK}):
        (base/('{tag}-'+str(len(parts)))).write_bytes(chunk)
        parts.append(hashlib.sha256(chunk).hexdigest())
archive.unlink()
print('FILMKIT '+json.dumps(parts))
""",
        )
        import zipfile

        archive = work / "frames.zip"
        with archive.open("wb") as out:
            for i, sha in enumerate(parts):
                part = work / f"chunk-{i}"
                subprocess.run(["colab", "download", "-s", session, f"content/{tag}-{i}", part], check=True)
                chunk = part.read_bytes()
                if hashlib.sha256(chunk).hexdigest() != sha:
                    raise ValueError("Damaged Colab download")
                out.write(chunk)
                part.unlink()
        dest = folder / "results" / key
        dest.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest) as scratch, zipfile.ZipFile(archive) as z:
            for n in range(first, stop):
                for ext in ("png", "sha256"):
                    name = f"{n:06}.{ext}"
                    with z.open(name) as src, (Path(scratch) / name).open("xb") as out:
                        shutil.copyfileobj(src, out)
            verify(Path(scratch), first, stop)
            for path in Path(scratch).iterdir():
                path.replace(dest / path.name)
        execute(
            session,
            work,
            common
            + f"""
for i in range({len(parts)}):
    (base/('{tag}-'+str(i))).unlink(missing_ok=True)
print('FILMKIT true')
""",
        )
    return dict(job=key, first=first, stop=stop, session=session)
