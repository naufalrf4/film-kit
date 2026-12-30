"""Exercise published commands and links offline in the kit and both project layouts."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from filmkit.knowledge import ROW
from filmkit.template import create

BLOCK = re.compile(r"^`{3}([a-z]*) *\n(.*?)^`{3} *$", re.M | re.S)
LINK = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")
HTML_LINK = re.compile(r"""<(?:img|a)\b[^>]*?\b(?:src|href)=["']([^"']+)["']""", re.I)
COMMAND = re.compile(r"\bpython -m (filmkit(?:\.[a-z_0-9]+)*)(?: +([a-z][a-z-]*))?")
LOCAL = re.compile(r"(?<![/:])/(?:home|Users|tmp|opt)/|(?:~|\$HOME)/|[A-Za-z]:\\Users\\")
GROUPS = {"filmkit", "filmkit.farm", "filmkit.gates", "filmkit.archive", "filmkit.catalog", "filmkit.lips"}


def check_link(root, page, url):
    ref = urlsplit(url)
    if ref.scheme in {"http", "https", "mailto"}:
        return
    if ref.scheme or ref.netloc:
        raise ValueError(f"Unsupported link {url}")
    child = (page.parent / unquote(ref.path)).resolve() if ref.path else page
    if not child.is_relative_to(root) or not child.exists():
        raise ValueError(f"Missing local target {url}")
    if ref.fragment:
        titles = re.findall(r"^#+ +(.+)$", child.read_text(encoding="utf-8"), re.M)
        anchors = {re.sub(r"[^\w -]", "", s.lower()).replace(" ", "-") for s in titles}
        if unquote(ref.fragment) not in anchors:
            raise ValueError(f"Missing heading {url}")


def check_page(root, page, commands):
    src = page.read_text(encoding="utf-8")
    if LOCAL.search(src) or re.search(r"^[a-z-]+ (?:proxy )?python -m filmkit\b", src, re.M):
        raise ValueError("Use a portable CLI example")
    if re.search(r"\bscene\.(?:surface|rig|human)\.", src):
        raise ValueError("Use the current Blender module path")
    prose = BLOCK.sub("", src)
    for url in LINK.findall(prose) + HTML_LINK.findall(prose):
        check_link(root, page, url)
    if len(re.findall(r"^`{3}", src, re.M)) != 2 * len(BLOCK.findall(src)):
        raise ValueError("Unpaired or unsupported code fence")
    for lang, code in BLOCK.findall(src):
        if lang == "json":
            json.loads(code)
        elif lang == "python":
            ast.parse(code)
        elif lang in ("sh", "bash") and shutil.which("bash"):
            run = subprocess.run(["bash", "-n"], input=code, capture_output=True, text=True)
            if run.returncode:
                raise ValueError(run.stderr)
    for match in COMMAND.finditer(src):
        module, action = match.groups()
        command = (module, action if module in GROUPS and action else "")
        tail = re.split(r"[\n`|;&]", src[match.end() :], maxsplit=1)[0]
        flags = set(re.findall(r"(?<!\S)--[a-z][a-z0-9-]*", tail))
        commands[command][page].update(flags)
    for script in re.findall(r"(?:\.filmkit/)?(modules/[a-z0-9_/]+\.py)\b", src):
        base = root / ".filmkit" if (root / ".filmkit/project.json").is_file() else root
        if not (base / script).is_file():
            raise ValueError(f"Missing script {script}")


def check_tree(root, paths):
    errors = []
    commands = defaultdict(lambda: defaultdict(set))
    for page in paths:
        try:
            check_page(root, page, commands)
        except (ValueError, OSError, SyntaxError) as e:
            errors.append(f"{page.relative_to(root)} — {e}")
    kb = root / "knowledge"
    listed = [p for _, p, _, _ in ROW.findall((kb / "README.md").read_text(encoding="utf-8"))]
    if sorted(listed) != sorted(
        p.relative_to(kb).as_posix() for p in kb.rglob("*.md") if p != kb / "README.md"
    ):
        errors.append("Knowledge index and topic files differ")
    for module, action in sorted(commands):
        args = ["-m", module, *([action] if action else []), "--help"]
        run = subprocess.run(
            [sys.executable, "-B", "-S", *args],
            cwd=root,
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONPATH": "", "PYTHONUTF8": "1"},
            timeout=15,
        )
        if run.returncode or "usage:" not in run.stdout.lower() or LOCAL.search(run.stdout):
            errors.append(f"{' '.join(args)} — {run.stderr[-200:] or 'check portable help'}")
            continue
        supported = set(re.findall(r"--[a-z][a-z0-9-]*", run.stdout))
        for page, flags in commands[module, action].items():
            if flags - supported:
                errors.append(
                    f"{page.relative_to(root)} — {module} {action} lacks {sorted(flags - supported)}"
                )
    print(f"{root.name}: {len(paths)} guides, {len(listed)} topics, {len(commands)} commands")
    return errors


def main():
    pages = [ROOT / "README.md", ROOT / "AGENTS.md"]
    for name in ("docs", "knowledge", "skills", "examples", "benchmarks", "assets"):
        pages.extend(p for p in (ROOT / name).rglob("*.md") if "development/sources" not in p.as_posix())
    errors = check_tree(ROOT, pages)
    with tempfile.TemporaryDirectory() as folder:
        for motion in (False, True):
            project = Path(folder) / ("graphics" if motion else "cinema")
            create(ROOT, project, motion=motion, study=motion)
            errors.extend(check_tree(project, sorted(project.rglob("*.md"))))
    if errors:
        raise SystemExit("\n".join(dict.fromkeys(errors)))


if __name__ == "__main__":
    main()
