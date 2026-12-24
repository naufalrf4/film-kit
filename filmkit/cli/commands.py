import argparse
import json
from pathlib import Path

from .cleanup import prune
from .delivery import finish
from .doctor import check
from .mix import render, save_review
from .pipeline.policy import MODES, resolve_mode
from .pipeline.stages import enabled
from .plan import changes, read, snapshot
from .preview import preview
from .production import STAGES, cache, review
from .template import create
from .timeline import resolve


def main():
    cli = argparse.ArgumentParser(prog="python -m filmkit")
    cmds = cli.add_subparsers(dest="command", required=True)
    new = cmds.add_parser("new")
    new.add_argument("path", type=Path)
    new.add_argument("--mode", choices=MODES, help="Review policy for the new film (default: creator)")
    new.add_argument("--study", action="store_true", help="Disposable rehearsal without production approvals")
    new.add_argument(
        "--motion", action="store_true", help="Start with a standalone, Blender-free graphic edit"
    )
    guide = cmds.add_parser("knowledge", help="Find one or two production decisions in the topic index")
    guide.add_argument("query", nargs="+")
    guide.add_argument("--read", action="store_true", help="Open the best matching section of each guide")
    guide.add_argument("--budget", type=int, default=3000, help="Total character limit")
    guide.add_argument("--limit", type=int, default=2)
    tools = cmds.add_parser("doctor").add_mutually_exclusive_group()
    tools.add_argument("--audio", action="store_true")
    tools.add_argument("--graphics", action="store_true")
    proxy = cmds.add_parser("preview")
    proxy.add_argument("output", type=Path)
    save = cmds.add_parser("snapshot")
    save.add_argument("file", type=Path)
    plan = cmds.add_parser("plan")
    plan.add_argument("--since", type=Path)
    plan.add_argument("--seconds-per-frame", type=float)
    mix = cmds.add_parser("mix")
    mix.add_argument("--review", metavar="NAME", help="Save a new permanent reviews/NAME.mix.wav")
    status = cmds.add_parser("status")
    handoff = cmds.add_parser("brief")
    handoff.add_argument(
        "--human", action="store_true", help="Read the project and shot decisions in Indonesian"
    )
    reviewed = cmds.add_parser("review")
    reviewed.add_argument("stage", choices=STAGES)
    reviewed.add_argument("evidence", type=Path)
    cleanup = cmds.add_parser("clean")
    cleanup.add_argument("--days", type=int, default=30)
    cleanup.add_argument("--apply", action="store_true")
    final = cmds.add_parser("finish")
    final.add_argument("jobs", type=Path)
    final.add_argument("output", type=Path)
    for action in (proxy, save, plan, mix, final, status, handoff, reviewed):
        action.add_argument(
            "--cut",
            help="Load edits/NAME.json (or legacy cuts/NAME.json) with paths relative to the project",
            metavar="NAME",
        )
    args = cli.parse_args()
    root = Path.cwd()
    if args.command == "new":
        create(
            Path(__file__).resolve().parents[2],
            args.path,
            study=args.study,
            motion=args.motion,
            mode=args.mode,
        )
        return
    if args.command == "knowledge":
        from .knowledge import library, select

        print(select(library(), " ".join(args.query), limit=args.limit, read=args.read, budget=args.budget))
        return
    if args.command == "doctor":
        check(args.audio, args.graphics)
        return
    spec = read(root, getattr(args, "cut", None))
    if args.command == "brief":
        from .brief import brief, describe

        result = brief(root, spec, cut=args.cut)
        if args.cut:
            result["cut"] = args.cut
        print(describe(result, spec) if args.human else json.dumps(result, ensure_ascii=False))
        return
    if args.command == "clean":
        print(json.dumps(prune(cache(root), args.days, args.apply)))
        return
    timeline = resolve(root, spec) if spec.get("mix") else None
    if args.command == "mix" and not timeline:
        cli.error("Set mix in the selected edit to a cue sheet")
    audio = spec.get("audio")
    if timeline and (
        args.command in ("mix", "preview") or (args.command == "finish" and not enabled(root, spec))
    ):
        retention = spec.get("auto_clean_days")
        if retention is not None and (type(retention) is not int or retention < 1):
            cli.error("auto_clean_days must be a positive integer")
        files = render(cache(root), timeline)
        if retention:
            prune(cache(root), retention, apply=True)
        if args.command == "mix":
            if args.review is not None:
                files["review"] = save_review(root, files["master"], args.review)
            print(json.dumps(files, default=str, indent=2))
            return
        audio = str(files["master"])
    if args.command == "finish":
        finish(root, spec, args.jobs.resolve(), audio, args.output.absolute(), cut=args.cut)
        return
    if args.command == "preview":
        key = None
        if resolve_mode(root, spec) == "creator":
            from .pipeline.ledger import inspect

            key = inspect(root, spec, cut=args.cut)["details"]["preview"]["key"]
        preview(root, dict(spec, audio=audio), args.output.absolute(), review_key=key)
        return
    state = snapshot(root, spec, timeline)
    if args.command in ("status", "review"):
        result = review(
            root, spec, state, getattr(args, "stage", None), getattr(args, "evidence", None), cut=args.cut
        )
        if args.cut:
            result["cut"] = args.cut
        print(json.dumps(result, indent=2))
        return
    if args.command == "snapshot":
        with args.file.open("x") as out:
            json.dump(state, out, indent=2)
        return
    old = json.loads(args.since.read_text()) if args.since else {}
    diff = changes(state, old)
    progress = review(root, spec, state, cut=args.cut)
    diff.update(
        {
            k: progress[k]
            for k in ("mode", "next", "human_review", "requirements", "configured", "impact")
            if k in progress
        }
    )
    if args.seconds_per_frame is not None:
        if not 0 < args.seconds_per_frame < float("inf"):
            cli.error("Enter measured seconds per frame")
        diff["render_minutes"] = round(diff["frames"] * args.seconds_per_frame / 60, 2)
    print(json.dumps(diff, indent=2))
