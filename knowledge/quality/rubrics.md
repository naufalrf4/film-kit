# Reviewing a shot, a cut and the finished film

**Goal.** Turn an observation into a decision someone else can test. Keep file integrity separate from judgments about a performance. Before you start, choose the display size, viewing distance, audio output, creative question and reference for comparison.

## Three kinds of review

*Evidence* identifies the exact file version, frames and playback conditions you inspected. *Continuity* describes how details and actions carry through time and across cuts. In Studio, the technical director (TD) checks technical integrity, independent QC judges continuity and the director assesses the artistic effect. In Creator, the filmmaker considers all three before each decision. Quick uses the rubric for practice. A single average score can hide a fatal flaw.

| Review | What to look for | Traps |
|---|---|---|
| Technical | Valid inputs, licenses, rig and cache identity, scene hashes, active materials, frames, cadence, format, levels and sync | A file can open with dependencies missing. A matching hash tells you nothing about usage rights. |
| Visual | Silhouettes, crop, eye consistency, contact, intersections, facial deformation, stable color and light, repeating patterns, grain, effects and alpha edges | A reflection moving with a light source can look like flicker. A selection of stills can miss a one-frame flash. |
| Artistic | Cause and effect, changes in attitude, composition, eyelines, weight and appeal of poses, mood, purpose of effects and the rhythm of sound and silence | Fine detail can distract from an unclear story. Leading questions can give away the answer before viewers see the film. |

## Review sequence

1. Watch the entire cut once. Record what happened, where your attention drifted, the player and the playback speed. Watch again muted, then listen with the picture off. Ask fresh viewers what they saw without giving away the punchline.
2. Use at most eight panels per question on a contact sheet. Prioritize the moments before, during and after a change, plus both sides of a cut. Crop the eyes, feet, texture or numbers before loading large images. Use native-resolution clips to inspect single-pixel details and movement within a frame.
3. Check range boundaries and step one frame at a time where needed. Track soles, wheels and grips relative to their contact surfaces, including moving ones. A camera move can shift a stationary object across the screen.
4. Test color on the target display. Match faces and neutral surfaces from shot to shot. Compare the original plate, the image after the view transform, the composite and the encode. For a halo, isolate alpha, blur, color encoding and fog density in turn.
5. Listen on headphones, then on small speakers and in mono. Check lip closures, consonants, the attack of each effect, changes in room sound and cuts. If sync slips, measure individual sources before shifting the mix.
6. For a persistent issue, isolate one suspected cause. Keep all other factors fixed across A and B, including inputs, seed, camera, resolution and hardware. Document any uncontrolled difference that limits what you can conclude.

## Interpret the tools

- `filmkit.qc` checks the media and compares hashes of full decoded frames. Brightness, color-change and flash statistics use small RGB images and reset at known cuts. They flag moments to inspect. A jump of 18 levels in mean luma is an internal screening threshold without photometric calibration. A repeated frame can be intentional. Heavy compression can introduce small differences during a hold.
- `filmkit.sheet`, `filmkit.sync`, `filmkit.crops` and `filmkit.compare` assemble evidence. Also check [material coverage](../../docs/guides/look.md) and [facial performance](../../docs/guides/face.md). Automated frame selection can skip brief defects.
- Reopen a baked simulation, jump to random frames and compare poses, shapes, contacts, fog and particle lifetimes with sequential playback. A sidecar cannot detect a bad solver setup if both the recorded inputs and results reflect the same mistake.
- Computer vision and signal measurements can flag possible problems. Assessing emotional impact, cultural fit, pronunciation and musical quality takes someone who understands the intent.

## Record and follow up

Use one entry per finding. Include the shot ID, version or hash, review type, local frame or timecode, severity, evidence, observation, likely cause and confidence, impact, recommendation, owner and retest procedure.

Frame numbers in a video report refer to positions in the edit. Use those numbers for all three Creator decisions and Studio stages that cover the whole cut. For a Studio decision on one shot, convert to local frames with `edit frame − shot offset + in`. See [review procedures by mode](../../docs/workflow/modes.md).

| Severity | Production example | Action |
|---|---|---|
| CRITICAL | Master uses the wrong job, evidence changed, rights unclear or media corrupt | Stop delivery. Restore the verified source and test again. |
| HIGH | Hole in the neck at frame 21, fingers through the steering wheel or an inaudible line | Request a revision from the person who made the version. Rerun affected tests before approval. |
| MEDIUM | Abrupt light movement, an obvious sound edit or a background material that looks too uniform | Watch in context and decide whether the shot needs a fix or a documented artistic rationale. |
| LOW | A detail outside the focal plane could use refinement | Add it to the polish list if it will improve the viewing experience. |
| OK | A specific criterion was checked and passed | Name the scope, limits and reference used. |

**Technical or artistic?** In a profile exercise, the edge of a light fixture meets the nose in silhouette and makes the gaze hard to read. Measurements show that the face shape is unchanged. Compare local frame 23 before and after moving the light. Watch the head turn in motion and judge the clarity of the gaze at the intended display size.

## Acceptance checklist

- [ ] Close every critical and high-severity finding.
- [ ] Have the person responsible decide any change in intent.
- [ ] Compare the original evidence and the fix on the affected shot and both sides of the cut.
- [ ] Verify credits, accessibility, archive copies and recovery before closing production.
- [ ] Keep human review open until someone has actually examined the work.

**Sources.** See FFmpeg's [framehash documentation](https://ffmpeg.org/ffmpeg-formats.html#framehash) and [analysis filters](https://ffmpeg.org/ffmpeg-filters.html), plus [playback and accessibility](../disciplines/delivery-access.md) and [visual attention](../fundamentals/perception.md). The thresholds and severity levels are Film Kit practices, reviewed December 30, 2026.
