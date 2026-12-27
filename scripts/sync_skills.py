"""Copy only the reviewed public files from an explicitly selected skill collection."""

import argparse
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "skills"
SKILLS = {
    "film-director": ("references/LICENSE", "references/edit.md", "references/workflow.md"),
    "film-lookdev": ("references/LICENSE", "references/checks.md", "references/layers.md"),
    "film-audio": ("references/spotting.md",),
    "film-motion": ("references/legibility.md",),
}


def files(base):
    base = base.resolve()
    for name, references in SKILLS.items():
        for rel in ("SKILL.md", "agents/openai.yaml", *references):
            path = base / name / rel
            if path.resolve() != path or not path.is_file() or not path.stat().st_size:
                raise ValueError(f"Missing or linked skill file: {name}/{rel}")
            yield path.relative_to(base), path.read_bytes()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", required=True, type=Path)
    cli.add_argument("--check", action="store_true", help="Compare without writing")
    args = cli.parse_args()
    expected = dict(files(args.source))
    extras = {
        p.relative_to(TARGET) for p in TARGET.rglob("*") if p.is_file() or p.is_symlink()
    } - expected.keys()
    if extras:
        cli.error(f"Review unexpected files before syncing: {sorted(map(str, extras))}")
    changed = []
    for rel, data in expected.items():
        path = TARGET / rel
        if path.resolve() != path:
            cli.error(f"Linked destination: {path}")
        if not path.exists() or path.read_bytes() != data:
            changed.append(rel)
    if changed and args.check:
        cli.error(f"Skill copies differ: {', '.join(map(str, changed))}")
    for rel in changed:
        path = TARGET / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(expected[rel])
    print(f"{len(SKILLS)} skills · {len(expected)} public files · {len(changed)} updated")


if __name__ == "__main__":
    main()
