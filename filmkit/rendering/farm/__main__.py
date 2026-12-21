import argparse
import json
import subprocess
from pathlib import Path

from .bundle import rendered, stage
from .schedule import split
from .transport import remote
from .worker import work


def main():
    parser = argparse.ArgumentParser(prog="python -m filmkit.farm")
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("pack")
    pack.add_argument("shot")
    pack.add_argument("blend", type=Path)
    pack.add_argument("folder", type=Path)
    evidence = commands.add_parser("evidence")
    evidence.add_argument("folder", type=Path)
    evidence.add_argument("output")
    plan = commands.add_parser("split")
    run = commands.add_parser("run")
    run.add_argument("folder", type=Path)
    transport = run.add_mutually_exclusive_group()
    transport.add_argument(
        "--colab",
        metavar="SESSION",
        help="Existing, authorised runtime eligible for distributed workers only",
    )
    transport.add_argument("--host", help="explicit SSH transfer and execution")
    for cmd in (pack, run):
        cmd.add_argument("--cut", help="Select the same edit for packing and dispatch")
    for cmd in (plan, run):
        cmd.add_argument("first", type=int)
        cmd.add_argument("stop", type=int)
    plan.add_argument("seconds", nargs="+", type=float)
    args = parser.parse_args()
    if args.command == "pack":
        return stage(Path.cwd(), args.shot, args.blend, args.folder.resolve(), cut=args.cut)
    if args.command == "evidence":
        from filmkit.records import put

        if not args.output.endswith(".frames.json"):
            parser.error("Choose an unused .frames.json evidence path")
        return str(put(Path.cwd(), args.output, rendered(args.folder)))
    if args.command == "split":
        return split(args.first, args.stop, args.seconds)
    from filmkit.pipeline.requirements import before_run

    before_run(Path.cwd(), args.folder.resolve(), cut=args.cut)
    if args.colab:
        from .colab import run as colab_run

        return colab_run(args.folder.resolve(), args.colab, args.first, args.stop)
    if args.host:
        return remote(args.folder.resolve(), args.host, args.first, args.stop)
    return work(args.folder.resolve(), args.first, args.stop)


if __name__ == "__main__":
    try:
        print(json.dumps(main(), indent=2))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))
