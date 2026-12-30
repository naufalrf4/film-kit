# Test a change and contribute

Run these commands in the Film Kit source folder. Keep the failing input small, record the existing behavior and make a fresh output directory for each trial. When a change affects timing, color, framing or sound, include the frames or timecodes you actually reviewed.

## Start offline

```sh
python -S scripts/check.py fast --strict
python scripts/check.py all --list
python scripts/check_docs.py
```

The fast suite runs unit and regression tests with the standard library. It needs no account, network, media application or GPU. Use `--strict` to catch a skipped test. Use `--list` before and after moving tests to check that discovery still finds each case exactly once. Give randomized cases a fixed seed and save small failing examples in `tests/fixtures/`. Shared test utilities live in `tests/helpers/`.

The documentation check follows local links, compares headings, checks the knowledge index, parses Python and JSON examples, checks Blender script paths and compares long options with actual CLI help. It also builds fresh 3D and motion projects and checks their copies. Bash checks shell syntax when available. Run the commands that changed yourself. A syntax check cannot spot a mislabeled frame or hear a late cue.

## Choose a test group

Run a single group with `python scripts/check.py integration --strict -v`, substituting the name below. For an individual case, use its full unittest path, for example `python -m unittest tests.regression.test_portability -v`.

| Group | Additional tools | Evidence |
|---|---|---|
| `unit` | None | Input boundaries, timing, policies and calculations |
| `regression` | None | Archive checks, portable projects, cleanup and offline capabilities |
| `integration` | [Media and graphics tools](../getting-started/start.md#check-the-tools-you-need), optional Shapely for map processing | Decoded sound, color tags, plates, transparency, revisions and rejection of bad inputs |
| `visual` | Blender with Cycles, media tools and OpenImageIO for EXR inspection | Cameras, materials, rigs, scale, simulation caches, passes and actual scene state |
| `e2e` | The full local toolchain, Linux and rsync for worker transport tests | Render packages, restart, synthetic decisions, export, archive and source substitution |

Some tests depend on Linux CPU affinity or temporary executable files. Use at least two schedulable CPU cores. The [first-cut guide](../getting-started/start.md) lists the dependencies by task. Install Ruff 0.17.8 in a development environment for the style checks.

## Before merging

```sh
python -m filmkit doctor
python -m filmkit doctor --graphics
ruff check .
ruff format --check .
python scripts/check_docs.py
python scripts/check.py all --strict -v
git diff --check
git diff --cached --check
```

`make check` runs the same checks with a cached copy of Ruff through `uvx --offline`. If Ruff is on your path, use `make check RUFF=ruff`. Use `python -m filmkit doctor --audio` separately for a local Earshot click and listener check. The tests never need paid synthesis.

Open a pull request with the original symptom, the change in behavior, any compatibility implications, the commands run and what remains untested. Use synthetic fixtures. Keep recordings, personal data, cloud credentials, purchased assets and generated projects out of Git. Run the applicable CI checks before merging.

## Update the skills or field guides

Edit the maintained copy of a skill. Keep its scope and starting decisions in `SKILL.md` and put longer exercises in the linked references. Try the instructions on a fresh project. Check that each command works from the stated folder, that the examples lead to the right frames and that no step invents a review decision.

When maintaining a separate collection, point the [sync script](../../scripts/sync_skills.py) at a directory with all four skill folders. Run `python scripts/sync_skills.py --source ../skill-collection --check` for a read-only comparison. Inspect the public file list and notices before dropping `--check` to copy changes into the kit. New films receive the copies from `skills/`.

For a field guide, add one row to the [index](../../knowledge/README.md) and try a realistic query such as `python -m filmkit knowledge "eye trace" --limit 1 --read`. Explain the decision, the relevant terms, a concrete example, a common mistake and a way to test the result. Cite primary sources and distinguish your own observations from published findings.

## Run CI deliberately

- [Offline checks](../../.github/workflows/checks.yml) run the fast suite on Python 3.11, 3.12 and 3.14, with lint and docs on 3.14. Dispatch manually or enable the pull request job with `FILMKIT_AUTO_CHECKS=true`.
- [Media integration](../../.github/workflows/integration.yml) is a manual Ubuntu job. Installing the tools needs network access. The suite uses local fixtures.
- [Blender studies](../../.github/workflows/render-tests.yml) require manual dispatch from the default branch, `FILMKIT_RENDER_RUNNER=true` and an isolated Linux runner labeled `filmkit-render`. Keep it free of personal data, service credentials and access to production systems. Review all code before running it there.

Check runner permissions and cost limits before enabling jobs. See the [local verification report](report.md) for what has been tested and the [exercises](../../benchmarks/README.md) for ways to measure your own setup.
