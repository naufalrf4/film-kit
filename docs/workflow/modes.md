# Choose a review workflow

Start in the **Film Kit source folder**. Pick one command, then change into the new film folder. For an existing film, open `film.json` and run `python -m filmkit brief --human` from that folder.

| Mode | Create a project | Who reviews it |
|---|---|---|
| Quick | `python -m filmkit new --mode quick --motion ../compass-study` | A local practice checklist. `--study` also selects Quick. |
| Creator | `python -m filmkit new ../my-film` | One filmmaker reviews the story, preview and delivery candidate. This is the default. |
| Studio | `python -m filmkit new --mode studio ../crew-film` | Three reviewers assess technical quality, continuity and creative intent at [13 stages](stages.md). |

`--motion` starts with graphics in any mode. The [film configuration](../getting-started/configuration.md) controls render quality. A named cut keeps the project's mode. To change workflows, start a fresh project and move only the sources you have permission to use. Keep the project marker, review history and evidence with the original film.

## Quick

In `compass-study`, check the [graphics tools and fonts](../guides/graphics.md). Make the preview and watch it at the intended size before exporting.

```sh
python -m filmkit status
python -m filmkit preview renders/previews/compass-01.mp4
```

When the timing reads clearly, encode and inspect the exercise.

```sh
python -m filmkit finish renders/frames exports/master/compass-01.mp4
python -m filmkit.qc exports/master/compass-01.mp4 reviews/compass-01.qc.json
```

Full-frame designs and imported plates need no Blender jobs. For a 3D exercise, [prepare and measure a local scene](../guides/budget.md) and complete every required frame before `finish`. Quick records practice progress only. It cannot issue production approvals.

## Creator

### 1. Submit the story

Register the actual reviewer once. Replace `Ayu` with their name. Write the brief, budget and rights limits in `story/brief.md`, dialogue in `story/script.md` and shot beats in `film.json`.

```sh
python -m filmkit.gates setup --creator "Ayu"
python -m filmkit.gates status
python -m filmkit.gates submit story
```

The last command saves the story evidence in `reviews/story/`. Each successful `submit` records a submission and prints a **blank decision form** as JSON. Save the printed JSON in a new UTF-8 file, such as `reviews/01.json`. Keep `scope`, `key`, `axis`, `by` and `evidence` unchanged.

The named reviewer opens the listed files and completes the form.

- Set `status` to `APPROVED` or `NEEDS_REVISION`. In `reason`, explain what the evidence shows.
- Fill in `review.frame` using a zero-based edit frame. For a written script, identify the passage in the reason and choose its intended moment on the timeline.
- Set `review.severity` to `OK`, `LOW`, `MEDIUM`, `HIGH` or `CRITICAL`. The last two require revision. Describe the cause, its effect on the audience and what to do in `cause`, `impact` and `recommendation`.

Only the named person who examined the evidence should run `python -m filmkit.gates record reviews/01.json --human-reviewed`. Use a new decision file for each review. If the decision is `NEEDS_REVISION`, address the finding and resubmit. Run `python -m filmkit.gates status preview` and inspect `blocked_by` and any `requirements` before moving on.

### 2. Review the preview

Once the story is approved, match [asset permissions](../guides/assets.md) to the sources in every shot. Include the actual production font files. Prepare all three parts of the review.

**Picture.** Each shot needs a full-frame design, a [verified plate](../guides/review.md#plates-crops-and-layers) or, for Blender, a real image or clip such as `"proxy": "shots/platform/blocking.mp4"`. Register the proxy in `assets/manifest.json` and the shot's `assets` list, including footage you made. Give it a separate asset entry from the model. Beat cards are useful for timing drafts. A preview containing one cannot be submitted.

**Blender scenes.** In each `shots/ID/` folder, put exactly one portable `.blend`, its full-range [material report](../guides/look.md) ending in `.materials.json` and a [face report](../guides/face.md) ending in `.face.json` for each visible speaker. Generate the reports from the scene you submit. Keep working versions in `shots/ID/source/`. If you store review copies in `reviews/v1/ID/`, pass `--scenes reviews/v1` instead.

**Sound.** A direct `audio` track is included automatically. For `mix`, run `python -m filmkit mix --review a` and listen to `reviews/a.mix.wav`. For an intentionally silent film, set `"silent": true` at the top level of `film.json` with no active `audio`, `mix` or shot `speech`.

Make a fresh preview and keep its adjacent `a.preview.json` receipt. Watch the full edit at normal speed. Check the cut points, readable text, the action that motivates each sound and the first and last frame of every shot.

```sh
python -m filmkit preview renders/previews/a.mp4
```

Choose **one** submission command for this version.

| Sound source | Command with scenes in the default `shots/` folder |
|---|---|
| Direct track or silence | `python -m filmkit.gates submit preview renders/previews/a.mp4 --scenes shots` |
| Cue sheet | `python -m filmkit.gates submit preview renders/previews/a.mp4 --mix reviews/a.mix.wav` |

Save the new form as `reviews/02.json`. Read `checks` in `python -m filmkit.gates status preview` and inspect the flagged frames and sounds. The reviewer completes the form after watching and listening, then runs `python -m filmkit.gates record reviews/02.json --human-reviewed`. Wait for `APPROVED` before packing or running production jobs.

### 3. Check the delivery candidate

For Blender, follow the [job guide](../guides/farm.md). The example uses the approved `platform` scene and its source range `[0,75)`. Run the full range only with the owner's permission. Substitute the correct ID and range for each shot. Skip this block when every shot is a plate or a full-frame design.

```sh
python -m filmkit.farm pack platform shots/platform/portable.blend renders/frames/platform
python -m filmkit.farm run renders/frames/platform 0 75
```

`finish` checks the jobs and assembles a candidate. `submit delivery` checks its provenance and runs QC. Use the same jobs folder for both. `--jobs` defaults to `renders/frames`.

```sh
python -m filmkit finish renders/frames exports/master/a.mp4
python -m filmkit.gates submit delivery exports/master/a.mp4 --jobs renders/frames
```

Keep `a.master.json` and `a.qc.json` beside the MP4. Save the form as `reviews/03.json`. Read `python -m filmkit.gates status delivery`. With a mix, look under `checks` for the [comparison with the reviewed WAV](../guides/review.md#compare-the-candidate-audio-with-the-reviewed-wav). Repeating tones can make a timing match ambiguous. Listen at each flagged point.

Watch the entire encoded candidate. Check sync, framing, color, captions, credit legibility and accessibility. After completing the form, the reviewer runs `python -m filmkit.gates record reviews/03.json --human-reviewed`. Confirm that all three stages read `APPROVED`, then [archive and test recovery](archive.md). Obtain separate permission for publication, file transfers and paid services.

## Studio

[Register the crew and follow the stage guide](stages.md). Studio uses `gates record` for submissions and for each independent decision. Once `fx/ID` is accepted, pack and render that Blender shot with the required permission. Collect frame evidence and inspect each composite. Wait for editorial and sound approval before running `finish` and a full `filmkit.qc` check. Submit the MP4, `.master.json` and `.qc.json` for delivery review, then archive the accepted version.

## Revisions and alternate cuts

In production, run `python -m filmkit.gates impact`. If a stage reads `INVALIDATED`, inspect the changed dependencies, regenerate the affected evidence under new names and read the current `impact` digest. In Creator, add `--impact DIGEST` to the new `submit` command. In Studio, put the digest in the submission JSON. An impact digest acknowledges the change. The new evidence still has to match the current edit.

A typography change may preserve the story approval while requiring a new preview. A soundtrack-only change may allow reuse of 3D frames once the new preview is approved. Dialogue that drives mouth motion can change the picture as well.

For `edits/short.json`, use `--cut short` consistently for status, impact, mix, preview, submission, decisions, rendering, export, QC and archive creation. Reviewer registration applies to the entire project. Read [how a cut inherits approvals](stages.md#alternate-cuts).
