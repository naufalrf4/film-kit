# Work with the filmmaking skills

You can read these guides as a filmmaker or ask an agent to follow one. Each skill has an entry point, a specific job and a small set of exercises. All four travel with a new film. The CLI works independently of an agent.

## Start with one question

Open the film folder and run `python -m filmkit brief --human`. Read the current mode, the next decision and the missing inputs. Pick a single question and give the reviewer the shot ID, the cut, the permitted files and what must stay fixed.

| If the question is about | Start here | Useful evidence |
|---|---|---|
| Story, performance direction or the cut | [Film Director](../../skills/film-director/SKILL.md) | [A comparison around the reveal](../../skills/film-director/references/edit.md) and [a review handoff](../../skills/film-director/references/workflow.md) |
| Camera, anatomy, surfaces, lighting or render cost | [Film Lookdev](../../skills/film-lookdev/SKILL.md) | [Layer comparisons](../../skills/film-lookdev/references/layers.md) and [symptom checks](../../skills/film-lookdev/references/checks.md) |
| Type, charts, titles and overlays | [Film Motion](../../skills/film-motion/SKILL.md) | [Reading time, pixel bounds and chart values](../../skills/film-motion/references/legibility.md) |
| Dialogue, effects, listening or sync | [Film Audio](../../skills/film-audio/SKILL.md) | [Spotting notes and sample positions](../../skills/film-audio/references/spotting.md) |

To work without installing anything, point an agent at the relevant `skills/NAME/SKILL.md` in this project. Ask it to read only the references needed for the task. Keep the whole skill directory together so its examples and license notices stay available.

## Optional Codex discovery

[Codex discovers project skills](https://developers.openai.com/codex/skills/) under `.agents/skills/`. The plain `skills/` folder lets you choose which guides to expose. From a trusted film folder or the checkout, create a project-local link to one selected skill. Review the instructions first. The following command stops if the destination already exists.

```sh
python -c "from pathlib import Path; d = Path('.agents/skills'); d.mkdir(parents=True, exist_ok=True); (d / 'film-director').symlink_to('../../skills/film-director', target_is_directory=True)"
```

If symlinks are unavailable, copy the complete folder instead. Use this alternative only if the destination is absent.

```sh
python -c "from shutil import copytree; copytree('skills/film-director', '.agents/skills/film-director')"
```

Use the same name at both ends for another skill. Start a fresh session in the project and select the skill by name. A link follows the version in that film. A copy stays fixed until you update it. If an existing installation has the same name, check which version the agent has opened. Do not overwrite another project's instructions.

## Direct a single revision

Try these prompts in a [Quick exercise](start.md). When a prompt calls for moving footage or sound that you have not yet made, the appropriate first result is a test plan with the missing input named.

**Film Director**

> Use $film-director on the platform cut. Keep the 120-frame duration and the cut at 75. Compare what a viewer could know at 74, 75 and 79. Give me one silent version and one that uses a sound bridge. Keep the original edit intact.

Look for a distinction between what the timing cards disclose and what a moving insert could hide. If a viewer learns the answer too early, test a thumb covering the date before adding another cut.

**Film Lookdev**

> Use $film-lookdev on my station shot. The train looks small. Hold the timing and light fixed. Check camera height, track gauge and the overlap between the cab and platform edge. Suggest one comparison that would separate a scale error from a lens choice.

Ask for measured units and the nearest reference object. A new camera angle should preserve the wheel contact and the direction of travel. Require a short moving sample before accepting changes to reflections or depth of field.

**Film Motion**

> Use $film-motion on the compass. Check the title at phone width and the four chart values at program frame 94. Mark the first readable frame and the first frame the wipe covers a letter. Keep the underlying values unchanged.

Check that the result names the aspect ratio, actual font and decoded frame numbers. Compare the bars against a common baseline. Ask a new viewer to read the question at playback speed.

**Film Audio**

> Use $film-audio to spot the station scene at 30 fps and 48 kHz. Compare paper arriving 80 ms before the cut with paper arriving on it. Give me a cue sheet only. Use no synthesis or uploads.

A cut at frame 75 is sample 120,000. An 80 ms lead puts the first audible attack at sample 116,160. A recording with silence before that attack needs a different file start. Check the whistle tail, paper onset and breath against the same edit.

## Close the loop

1. Record one observation, the frame or sample, a possible cause and the smallest change that could test it in `story/notes.md`.
2. Save a [snapshot](configuration.md#plan-a-revision), change one variable and check the new render plan. Store the new evidence under a fresh name.
3. Ask the original question again at normal speed. Keep measured facts, viewing impressions and unresolved choices separate. [Review authority](../workflow/modes.md) stays with the named people.

For a deeper question, search the local [field guides](../../knowledge/README.md) with `python -m filmkit knowledge "eye trace" --limit 1 --read`. An agent can prepare a comparison and point to the evidence. Only a real reviewer can report a viewing decision.
