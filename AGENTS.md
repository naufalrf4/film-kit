# Working on Film Kit

This is the starter kit. Keep film work in a separate directory. Run `python -m filmkit new ../my-film` once, then use the instructions in the new project's `AGENTS.md`. The [review modes](docs/workflow/modes.md) determine which decisions need a named reviewer. The [architecture guide](docs/development/architecture.md) explains how code travels into films and render jobs.

## Before changing code

1. State the acceptance check. Inspect the working tree, running jobs, partial outputs and existing results. Reuse valid evidence. Never replace another person's work or a reviewed file.
2. Trace one change from the source manifest to the shot, cache, receipt and review that depend on it. Reproduce the failure in the smallest project that shows it. Keep a regression test for the boundary.
3. Use one coordinator. Follow the [responsibility table](knowledge/agents/operating-model.md) and select a field guide with `python -m filmkit knowledge "camera continuity" --limit 1 --read`. Delegate only independent tasks with one writer per file. Record what you tried and which evidence changed the decision.

## Preserve the contract

- Keep `python -m filmkit` and the public imports stable across the source tree, generated projects, archives and minimal workers. Check existing manifests and alternate cuts when touching configuration or approvals.
- Keep planning offline. A graphics project can run without Blender. A 3D film without graphics can run without an SVG renderer. Avoid new dependencies when the standard library or a required host tool already owns the operation.
- Do not add a film directory, private references, original voice takes, credentials or render caches. Use small synthetic fixtures. Record rights for every public illustration and keep applicable notices with the code.
- When editing skills, keep each one usable from a film copy and on its own. Edit the maintained source, then compare the [public file list](scripts/sync_skills.py). Never import a whole personal skills directory.

## Verify and hand off

Run a focused test first. Follow the [test matrix](docs/development/testing.md) before merging. Inspect the actual video, crop or audio whenever perception matters. A passing script cannot judge acting or pacing. Report commands, environment, evidence and untested paths.

Do not change a release version, sign a human decision, spend credits, provision compute, upload media, render a production master or publish without the necessary authorization. Recover interrupted jobs by checking their status first. Keep previous outputs and give every revision a fresh name.
