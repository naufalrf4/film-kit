# Production principles and decision rights

**Goal.** Recognize which director's notes merit an experiment and which technical failures block release. The same distinction applies to 3D, motion graphics, imported footage and work that combines them.

## Decide what to change

A *beat* changes what the audience knows, what they expect or how they understand a relationship. One shot can contain several beats. Identify the trigger, the action, the reaction and the detail the audience should remember after the cut.

The more work depends on an early decision, the more a revision costs. Test the biggest uncertainty with the cheapest evidence that can settle it. A clay render may tell you where the lines of a building lead the eye. You need a clip to judge how the eyelids and lips move together.

| Creative principle | How to test it |
|---|---|
| Put story before spectacle | Take away the effect. Does the character's choice still have consequences? |
| Favor clarity over complexity | Ask viewers what they understood after one viewing. |
| Settle the performance before polishing it | Play the poses and reactions against the selected take before sculpting skin detail. |
| Stage the action before adding detail | Check silhouettes and paths of motion. On a floor plan, trace who can see whom. |
| Give the camera a reason to move | Mark the point where the move reveals information or changes how the audience feels. |
| Use light to direct attention | Compare the luminance of the face, the story clue and the background in grayscale. |
| Keep silhouettes legible | Reduce the image to phone size and check the extreme poses. |
| Maintain spatial and emotional continuity | Match eyelines, weight shifts, props, time and what each character already knows. |
| Let sound support the image | Listen for changes in perspective. Can you hear the words when other sounds peak? |
| Give each effect a purpose | Compare the same cut with and without the effect at the same image size and playback level. |

## Protect technical integrity

These requirements hold across visual styles. Software can verify some directly. Others require someone to watch, listen or check the source records.

| Requirement | Evidence and limits |
|---|---|
| Unique shot, cue and asset IDs with versioned configuration | Open the plan, validate references and save changes as a new version. Never reuse an old ID for a different action. |
| Consistent timing and dimensions | Use an integer frame rate, local frame ranges `[in,out)`, zero-based edit offsets, even dimensions, square pixels and 48 kHz audio. Check again after any format conversion. |
| Cleared assets and dependencies | Verify hashes, versions, sources, authors, permitted uses and credits. Reconcile the inventory with the contents of the Blender files, sound recordings, fonts and performer releases. |
| Known color transforms | Record the display, view, look, exposure, gamma, OCIO configuration and input color space for each map. Compare the image on the receiving machine. |
| Valid simulations | Record solver, version, seed, colliders, warm-up time, frame range and checksums. Reopen the scene and compare a random sample of frames. |
| Recoverable renders | Preserve job identity, Blender version, a self-contained scene, range boundaries, metadata and per-frame checksums. Withdraw corrupt frames from review and keep their sources. |
| Traceable master | Match the export report to the media, sound sync, QC evidence and decisions required by the project mode. Test the archive in a new location. |
| Delivery to specification | Check codec, levels, color format, channels, crop, accessibility and rights against the recipient's requirements. An MP4 that passes for one outlet can fail for another. |

## Document an artistic exception

In Studio, the director can propose an exception with a testable rationale. The **reason** describes the problem in the scene. The **intent** describes what the audience should feel. Describe the impact on continuity and the risks, then attach picture or sound evidence. Technical and continuity reviews remain independent. Only a Studio creative decision can use `WAIVED`.

In Creator, one filmmaker reviews the story, preview and delivery candidate. Record why the style works, then approve a version that meets the requirements or request a revision. In Quick, use the comparison as a study. Quick carries no production approval. See [project modes](../../docs/workflow/modes.md).

**Film Kit exercise.** A character realizes she's on the wrong platform. The camera crosses the axis of action. The reason for crossing is that the geography feels too comfortable. The intent is to let the audience share her disorientation for a moment. A wide shot showing the platform number restores their bearings. The risk is that two people appear to have traded places. Prepare A/B clips with the preceding and following cuts. Ask viewers to locate both people without prompting. The decision stays open until a human reviewer records it.

**Further tests.** For exaggerated gravity, a light with no visible source, a deliberately awkward pause or extreme negative space, make a controlled comparison. A staging change may produce the desired effect for less than a second simulation. Record which choice held up and which assumptions failed.

## Acceptance checklist

- [ ] Describe the shot's purpose in terms of what the character or viewer does. Name the owner, evidence and remaining risk.
- [ ] Resolve all critical and high-severity findings on the submitted version.
- [ ] Document the reason, intent, continuity impact, risk and human-reviewed test evidence for each Studio exception. Style cannot excuse a licensing, media or sync failure.
- [ ] Record the impact of changes to accepted work and preserve a way back to the previous version.

**Sources.** Film Kit sets these creative guidelines and review procedures. Compare [Blender Studio's design principles](https://studio.blender.org/tools/overview/design-principles), [its production workflow](https://studio.blender.org/tools/pipeline/workflow) and [the perception studies](../fundamentals/perception.md), reviewed December 30, 2026. See [Studio stages](../../docs/workflow/stages.md) for recording exceptions.
