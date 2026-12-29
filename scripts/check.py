"""Run one local, offline test group or compare discovery across directory changes."""

import argparse
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("unit", "regression", "integration", "visual", "e2e")


def names(suite):
    for case in suite:
        if isinstance(case, unittest.TestSuite):
            yield from names(case)
        else:
            yield ".".join(case.id().split(".")[-3:])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("suite", nargs="?", choices=("fast", "all", *GROUPS), default="fast")
    cli.add_argument("--list", action="store_true", help="Print case IDs independent of directory grouping")
    cli.add_argument("--strict", action="store_true", help="Fail on skipped tests")
    cli.add_argument("-v", "--verbose", action="store_true")
    args = cli.parse_args()
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    groups = {"fast": GROUPS[:2], "all": GROUPS}.get(args.suite, (args.suite,))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite(
        loader.discover(str(ROOT / "tests" / g), top_level_dir=str(ROOT)) for g in groups
    )
    if loader.errors:
        cli.error("\n".join(loader.errors))
    cases = list(names(suite))
    if not cases or len(cases) != len(set(cases)):
        cli.error("Empty or ambiguous discovery")
    if args.suite == "all":
        observed = unittest.TestLoader().discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
        if sorted(cases) != sorted(names(observed)):
            cli.error("A discovered test is outside the registered groups")
    if args.list:
        print(*sorted(cases), sep="\n")
        return
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    if not result.wasSuccessful() or args.strict and result.skipped:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
