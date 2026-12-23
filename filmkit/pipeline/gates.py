"""Record accountable human reviews without making creative decisions for the reviewers."""

import argparse
import json
from pathlib import Path

from .pipeline.creator import CHECKPOINTS
from .pipeline.ledger import inspect, progress, record, setup
from .pipeline.submission import submit as prepare
from .plan import read


def main():
    cli = argparse.ArgumentParser(prog="python -m filmkit.gates", description=__doc__)
    actions = cli.add_subparsers(dest="command", required=True)
    team = actions.add_parser("setup")
    for name in ("director", "technical", "qc", "producer", "creator"):
        team.add_argument("--" + name)
    group = actions.add_parser("submit", help="Prepare a Creator checkpoint and a blank decision form")
    group.add_argument("scope", choices=CHECKPOINTS)
    group.add_argument("movie", nargs="?")
    group.add_argument("--scenes", default="shots")
    group.add_argument("--jobs", default="renders/frames")
    group.add_argument("--mix")
    group.add_argument("--impact")
    status = actions.add_parser("status")
    status.add_argument("scope", nargs="?")
    changes = actions.add_parser("impact")
    submit = actions.add_parser("record")
    submit.add_argument("file", type=Path)
    submit.add_argument(
        "--human-reviewed",
        action="store_true",
        help="Use only for an actual decision from the named human reviewer",
    )
    for parser in (status, submit, changes, group):
        parser.add_argument("--cut")
    root = Path.cwd()
    args = cli.parse_args()
    try:
        spec = read(root, getattr(args, "cut", None))
        if args.command == "setup":
            print(setup(root, **{k: v for k, v in vars(args).items() if k != "command" and v is not None}))
        elif args.command == "submit":
            options = {k: v for k, v in vars(args).items() if k != "command"}
            print(json.dumps(prepare(root, spec, **options), ensure_ascii=False, indent=2))
        elif args.command == "record":
            print(
                record(
                    root,
                    spec,
                    json.loads(args.file.read_text(encoding="utf-8")),
                    human=args.human_reviewed,
                    cut=args.cut,
                )
            )
        else:
            current = inspect(root, spec, cut=args.cut)
            if args.command == "impact":
                result = {k: current[k] for k in ("head", "impact", "invalidated", "removed")}
            elif args.scope:
                result = current["details"][args.scope]
            else:
                result = progress(current)
            result["mode"] = current["mode"]
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
