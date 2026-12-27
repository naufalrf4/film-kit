# From a brief to a reviewable cut

## Get oriented

From a Film Kit source checkout, run `python -m filmkit new ../my-film` only when a new project is needed. Creator is the default. Choose `--mode quick` for practice, `--mode studio` for a crew, and `--motion` for a graphics starting point. Keep the workflow of an existing film. For legacy projects, trust the resolved mode in the brief.

Inside the film folder, read the latest notes and run these local checks.

```sh
python -m filmkit brief --human
python -m filmkit plan
python -m filmkit.story
```

A missing input is the first problem to solve. Recover the correct revision before planning a reshoot. If something changed, save the current state with `python -m filmkit snapshot reviews/cut-01.json` **before** making another edit. Compare the result with `python -m filmkit plan --since reviews/cut-01.json`. Keep `--cut NAME` consistent on commands that support alternate edits.

## Put each choice in one place

- In `film.json`, keep the premise, audience, language and mood together. Check the referenced format and mixing files in `config/`. See `docs/getting-started/configuration.md` for the exact fields.
- Write actions, subtext and pauses in `story/script.md`. Store panel references in `story/storyboard.md`. In `shots/ID/brief.md` name the visible change and the constraints. Keep frame ranges in the edit.
- Assign a stable cue ID before recording. Keep intent and pronunciation notes with the role. Use a single selected take to drive reaction time, lip movement and timed graphics.
- Use `python -m filmkit knowledge "screenplay payoff" --limit 1 --read` for a specific question. Open `docs/guides/camera.md` for coverage or `docs/guides/graphics.md` for typography. Do not send the whole library with each shot.

## Make the smallest useful screening

Run `python -m filmkit.story --strict` after the timing pass. For the station exercise, use a new filename each time.

```sh
python -m filmkit preview renders/previews/story-01.mp4
python -m filmkit.sheet renders/previews/story-01.mp4 reviews/story-01.png --edit --mark 74 --mark 75 --mark 79
python -m filmkit.qc renders/previews/story-01.mp4 reviews/story-01.qc.json --preview
```

Beat cards can expose a timing problem. Replace them with actual moving proxies to judge acting, camera movement and the cut. Inspect the contact sheet first, play the suspect interval, then watch the complete sequence. A still cannot establish a pause or a convincing impact.

## Hand off to a reviewer

Read `docs/workflow/modes.md`. Quick only records practice progress. For Creator, the named filmmaker reviews the story, a fresh timed preview and the delivery candidate. `python -m filmkit.gates submit story` prepares a form for the first decision. Wait for preview approval before production rendering. For Studio, use `docs/workflow/stages.md` for the 13 stages and separate technical, continuity and creative reviews.

Check `python -m filmkit.gates impact` before changing approved work. Record the proposed change, affected dependencies, reusable evidence and risks. One coordinator owns the edit. Give a specialist a single question, the actual evidence and a clear boundary. Escalate unresolved creative choices to the director, technical conflicts to the technical director and scope changes to the producer.
