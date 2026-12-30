# How a film moves through the kit

Start with a change you can see or hear. Suppose the voice take is right but the actor enters two frames late. Which files need to change? Which images can you safely reuse? The answer depends on where the timing comes from and which version the editor reviewed.

## Three places the code runs

1. **Source checkout.** Run `python -m filmkit new` here. [The template builder](../../filmkit/project/template.py) selects the starter files and the briefs for the shot IDs in the manifest. A motion project gets its edit and designs from [the compass example](../../examples/motion/README.md). The builder validates a temporary directory before moving it to a new destination.
2. **Film folder.** The film carries its own engine in `.filmkit/engine/` and tools in `.filmkit/modules/`. The file list lives in `.filmkit/project.json`. The public [import path](../../filmkit/__init__.py) keeps commands such as `python -m filmkit.lips` independent of the folder layout. Use one public name per module. Loading the same file under two names can split module state.
3. **Render job.** [The packer](../../filmkit/rendering/farm/bundle.py) copies one scene, its render settings and the small runtime needed to process the shot. A worker can inspect and resume that job without access to the rest of the film. A successful job still needs to match the production decision when the editor selects its frames.

The [main CLI](../../filmkit/cli/commands.py) dispatches common commands. Specialist modules such as `python -m filmkit.farm` and `python -m filmkit.gates` own their options. Blender runs the scripts in `modules/blender/tools/` in a separate process. Preserve the checks for external dependencies and start with automatic script execution disabled.

Updating this checkout leaves existing film folders unchanged. To test a migration, copy one film and its runtime into a separate rehearsal directory. Compare the brief, input fingerprints, selected frames, credits, decisions and restored edit before adopting the change. Keep the original recoverable.

## Where to make a change

| Area | Responsibility |
|---|---|
| [Project](../../filmkit/project) | `plan.read` combines the manifest and configuration groups, then checks formats and ranges. `snapshot` and `changes` identify affected work. `brief` explains the next decision. |
| [Story](../../filmkit/story) | Beats, reveals, screen direction, continuity and sound annotations. Acting notes select the rig controls that carry a performance. |
| [Audio](../../filmkit/audio) | `timeline.resolve` maps edit cues to 48 kHz samples. The mixer produces stems and listening copies. Alignment and articulation turn source timing into shot-local poses. Casting, requests and accepted takes have separate records. |
| [Assets](../../filmkit/assets) and [GIS](../../filmkit/gis) | Catalog search, versions, rights, dependencies and projected geographic features. Keep projection separate from building scenery. |
| [Blender](../../modules/blender) | Set construction, materials, light, cameras, crowds, traffic, vehicles, simulations and effects. Character tools cover rigs, gestures, hair, wardrobe and the face. |
| [Forma](../../modules/forma) and [2D motion](../../modules/motion2d) | Dimension checks for precision geometry. The graphics engine separates timing, layout, components and SVG output. A graphics-only edit runs without Blender. |
| [Providers](../../modules/providers) | Requests for local or external tools. The calling feature decides which inputs, rights, costs and approvals apply. Keep planning usable offline. |
| [Rendering](../../filmkit/rendering) | Simulation inputs, job assembly, scheduling, frame verification, EXR channels and cost estimates based on measured frames. |
| [Compositing](../../filmkit/compositing) | PNG plates, generated designs, grading, crops and alpha. Keep a title revision independent of unchanged scene geometry. |
| [Delivery](../../filmkit/delivery) and [QA](../../filmkit/qa) | Previews, encoding, stream checks, contact sheets, temporal checks, sync and recovery archives for one edit. |
| [Pipeline](../../filmkit/pipeline) | Mode, stage dependencies, reviewer authority, evidence and decisions. `artifacts` binds each derived file to its type, recipe and bytes. `cleanup` identifies work that can be regenerated. |

## Follow a revision

Use [a named cut](../guides/review.md#create-an-alternate-cut) to compare two choices. Keep the original source, the computed output and the decision about it separate. An actor's new intention can require another review even if the old pixels still match.

| Change | Recheck | Reuse when the inputs still match |
|---|---|---|
| Trim a line spoken on camera | Sample-to-frame mapping, closures, reaction timing, sound and affected shots | Unrelated shots, camera and set |
| Change gain or pan | Stems, mix, intelligibility and encoded sound | Phoneme timing and picture |
| Change an overlay font or number | Rights, layout, alpha edges, composite and cut | Verified Blender frames |
| Move a camera or a light | Continuity, visibility, shading, effects and samples at the new angle | Unchanged recordings |
| Change a loudness target | Listening review and delivery checks | Frames and picture composites |

## What the evidence establishes

- A decision records inputs, dependencies and evidence for a specific revision. [Studio](../workflow/stages.md) separates technical, continuity and creative decisions. Creator combines them into three filmmaker reviews. Quick records practice progress.
- Reviewers and machines must be trusted. Someone who can rewrite the whole workspace can also rewrite the history. Keep protected backups and assign write access separately when independent verification matters.
- A job contains executable code. Inspect the source, Blender build and bundle before running it. Check returned frames against the selected job. Matching bytes alone cannot identify who operated a remote machine.
- Keep inputs, `reviews/` and accepted outputs outside disposable caches. [Recover a copy](../workflow/archive.md) without relying on the original workspace. Coordinate concurrent writers before changing shared storage.

For a new integration, document the production problem, license, maintenance cost, round-trip test and behavior when the tool is absent. Start with the [interchange guide](../../knowledge/technical/interchange.md) and run the [tests for the affected path](testing.md).
