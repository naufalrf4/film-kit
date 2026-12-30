# Configure a film

Open `film.json` in the film folder and run `python -m filmkit brief --human`. Decide who will watch, what should change for them, where the film will play, who speaks and who can approve the work. Write cost limits, rights and restrictions in `story/brief.md`. Recording those limits does not authorize spending, voice synthesis, transfer or publication.

## Choose a review mode when you create the film

The top-level `mode` and `purpose` in `film.json` must agree with `.filmkit/project.json`. Keep the hidden project file and its inventory when you move the film.

| Mode | Purpose | Creation option | Review |
|---|---|---|---|
| `quick` | `study` | `--mode quick` or `--study` | Local exercise with a checklist |
| `creator` | `production` | Default or `--mode creator` | One filmmaker reviews three checkpoints |
| `studio` | `production` | `--mode studio` | Three reviewers assess each stage |

A named cut follows the main film's mode. To change modes, create a new project and bring over only the sources you have permission to use. Leave the original authority, review history and supporting files together. See [review modes](../workflow/modes.md).

## Find the active file

`film.json` controls shot order and points to the configuration groups in use. A file in `config/` takes effect only when referenced. Keep these paths relative to the film folder, use forward slashes and UTF-8, and choose names that remain distinct on a case-insensitive filesystem.

| Decision | Where to edit | How to check |
|---|---|---|
| Intent and timing | `film.json` holds `version` (1), `mode`, `purpose`, `direction`, `config` and an ordered `shots` list. | Read the brief and check the total duration. |
| Story and performance | In `direction`, set `premise`, `audience`, `platform`, `language`, `tone`, `look` and `sound`. Write dialogue in `story/script.md` and panels in `story/storyboard.md`. | Check [beats, continuity and holds](../guides/story.md). |
| Picture and delivery | `config.visual` points to `config/visual.json`. Use a positive integer `fps`, positive even `width` and `height`, and the intended `delivery` profile. | Confirm the [SDR delivery profile](../guides/review.md#sdr-delivery-profile). |
| Blender | `config.render` points to `config/render.json`. It contains `render` and optionally `auto_clean_days`. Set the Cycles device, samples, threshold, seed, denoising and color settings before measuring. | [Benchmark representative frames](../guides/budget.md) and [compare materials](../guides/look.md). |
| Sound | `config.audio` points to `config/audio.json`. Set `audio` for a complete track or `mix` for a cue sheet. Link the cast through `voices` and register rights through `audio_assets`. | Check [takes, cues and levels](../guides/audio.md). |
| Graphics | A shot's `design.file` points to a composition. Its `tokens` field points to `config/design.json`. Use `design.mode` of `base` for full-frame graphics or `overlay` for a layer over a picture. | Check [fonts, alpha and text size](../guides/graphics.md). |
| Rights | `assets/manifest.json` records version, source, author, permitted uses, credit, dependencies and file hashes. Each shot declares its asset IDs in `assets`. | Trace [every source and its license](../guides/assets.md), including proxies and fonts. |
| Versions and evidence | Use `edits/` for alternate cuts, `reviews/` for reports and decisions, `renders/` for previews and jobs, and `exports/` for candidates. | Compare the [archive inventory](../workflow/archive.md) with the files needed for recovery. |

The platform exercise uses this `config/visual.json`. With `srgb-h264`, supply display-referred sRGB pictures.

```json
{
  "fps": 30,
  "width": 1080,
  "height": 1920,
  "delivery": {"profile": "srgb-h264"}
}
```

A new `--motion` project starts with only `config.visual`. To add sound, create `config/audio.json` and add `"audio": "config/audio.json"` **inside** the `config` object in `film.json`. To add a Blender shot, also link a `render` group. The composition itself links `design.json`. The three supported groups are `visual`, `audio` and `render`.

## Set the picture source and timebase

Give every shot a stable, unique ID such as `010-opening` or `ticket`. Reorder the shots without renaming them. The source range includes `in` and excludes `out`. A shot spanning `[0,75)` at 30 fps lasts 2.5 seconds. If the next shot also starts at source frame 0, it starts at **edit frame 75**. A cue at frame 4 relative to that shot plays at edit frame 79. See [three ways to count frames](../guides/story.md#three-ways-to-count-frames).

Choose one primary picture source per shot.

- **Blender.** List all scene inputs in `inputs`, including build scripts. Put common visual dependencies in the project's `shared` list. Within one shot, `render` may override only `samples` and `threshold`. Test larger profile changes in a separate study.
- **Imported image sequence.** Set `plate` to the folder containing the [verified PNG sequence](../guides/review.md#plates-crops-and-layers). Leave out Blender inputs and render settings.
- **Full-frame graphics.** Use `design.mode=base`. The composition is already in output coordinates. Leave out `inputs`, `plate`, `proxy` and `crop`.

For a Blender shot, `proxy` supplies preview imagery. Use a still or a clip covering the required source frames. Give each shot the same final width and height after cropping. Check transparent overlays against the actual background.

Describe an observable change in `beat`. Give the [camera](../guides/camera.md) a reason to move and each role in `acting` a playable intention. Use `expressions` for face direction and `speech` for visible speech. Read the [face and dialogue guide](../guides/face.md) before assigning values. The timing of a sound alone cannot tell you the character's intention.

## Choose sound or intentional silence

Creator preview review needs one of these choices.

- A complete `audio` track matching the edit duration.
- A reproducible `mix`. Save the listening copy with `python -m filmkit mix --review take-01`. Listen to `reviews/take-01.mix.wav`.
- Explicit silence. Add `"silent": true` at the top level of `film.json`, leave `audio` and `mix` unset or null, and remove `speech` from every shot. Use a JSON boolean. A direction such as “no dialogue” can still allow music and effects.

An alternate cut inherits `silent` if it omits that field and has no active audio or mix. If you copy a silent manifest to make a cut with sound, remove the copied `"silent": true`.

The files `config/voices.example.json` and `config/mix.example.json` are inactive examples. Connect each selected take to the correct line, cue ID, role and original recording. Check pronunciation and intent in context. Before export, watch for agreement between the voice, visible mouth shapes and the listener's reaction.

## Plan a revision

Before changing a source, save `python -m filmkit snapshot reviews/baseline-01.json`. After the revision, run these commands from the same film folder.

```sh
python -m filmkit plan --since reviews/baseline-01.json
python -m filmkit.story --strict
python -m filmkit status
```

`frames` counts new Blender frames. Read `composite_shots`, `graphics_changed`, `audio_changed` and `delivery_changed` separately. For production, run `python -m filmkit.gates impact` to see which approvals need attention. A zero-frame change may still alter what the audience sees or hears. Use an [alternate cut](../guides/review.md#create-an-alternate-cut) to compare arrangements.

## Open an older film

Legacy manifests may keep settings inline. Declare each field once, either inline or in its group file. Older productions without a mode use Studio when a production purpose, review authority or decision history identifies them. Older studies use Quick. Reading a legacy film leaves its manifest and any missing delivery profile untouched.

A named cut may still live in `cuts/`. A copy with the same name in `edits/` causes a conflict. Preserve the original runtime and evidence. Test any migration on a separate working copy, including frame timing, picture, sound, credits and recovery.
