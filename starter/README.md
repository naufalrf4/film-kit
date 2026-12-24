# Your film

Run these commands from the folder containing `film.json`.

```sh
python -m filmkit brief --human
python -m filmkit plan
```

Read **Next** in the brief. Restore missing inputs or correct their paths before reviewing a cut. Set the premise and audience in `film.json`, then use the [configuration guide](docs/getting-started/configuration.md) to check the delivery format, picture, voices and sound. Media paths start at the project root.

## Pick up the edit

The generator set `mode` when it made this folder. See [review modes](docs/workflow/modes.md) for the full path through export.

- **Quick** is a rehearsal. Run `python -m filmkit status` for the local checklist.
- **Creator** uses one reviewer. Run `python -m filmkit.gates setup --creator "Ayu"` once with the filmmaker's actual name. Finish the script and boards, then run `python -m filmkit.gates submit story`. Review the story, the timed preview and finally the delivery candidate.
- **Studio** starts with [crew registration](docs/workflow/stages.md#register-the-crew). Check `python -m filmkit.gates status development` and follow the dependencies for each stage.

## Screen a first cut

A 3D shot without a proxy appears as a timing card. A graphics shot uses the actual design. For a Creator preview submission, first get story approval, supply real images for every shot and build a fresh preview. Choose a new filename for each revision.

```sh
python -m filmkit preview renders/previews/cut-01.mp4
python -m filmkit.qc renders/previews/cut-01.mp4 reviews/cut-01.qc.json --preview
python -m filmkit.sheet renders/previews/cut-01.mp4 reviews/cut-01.png --edit
```

Watch the cut at delivery speed. Read it once with the sound off. Listen with the picture hidden. If the audience needs to hear or see a cue twice, record the first missed frame and try one change. See the [first cut guide](docs/getting-started/start.md) or query one subject with `python -m filmkit knowledge "facial acting" --limit 1 --read`.

## Keep the project recoverable

| Path | What belongs here |
|---|---|
| `story/` and `shots/` | Use the same shot IDs in notes, boards, dialogue and review evidence. The brief includes the last 1,200 characters of `story/notes.md`. |
| `assets/` | Keep credits in `SOURCES.md` and register the files and permissions in `manifest.json`. |
| `audio/` and `graphics/` | Licensed takes, stems, original artwork and editable designs. |
| `reviews/` | Keep the actual evidence, receipts and decisions together. |
| `renders/` and `exports/` | Pictures, previews and delivery copies. Back these up separately from Git. |
| `filmkit/` and `.filmkit/` | Keep both runtime folders when copying the project, including hidden files. The engine license travels in `filmkit/__init__.py`. |

Check `python -m filmkit.gates status` for production approval before packaging a render or exporting. [Restore an archive](docs/workflow/archive.md) in a fresh folder before relying on it. Only reproducible work belongs in `.cache/`. Use `python -m filmkit clean` to inspect the cleanup plan. If something stops, [check partial outputs and active jobs](docs/guides/troubleshooting.md) before retrying.
