# Studio production from brief to archive

Use this guide for **Studio** and older production projects without a mode. Quick uses a practice checklist. Creator groups the work into three decisions for one filmmaker. See [review workflows](modes.md) for both.

Create a Studio project from the Film Kit source folder. If the film already exists, run only the brief command from its root. Give each shot a stable ID. In the shot notes, record the version, the person responsible and the question the reviewer needs to answer.

```sh
python -m filmkit new --mode studio ../crew-film
cd ../crew-film
python -m filmkit brief --human
```

## Register the crew

The project owner registers the team once, before the first submission. Substitute the real names of the authorized people. The technical reviewer, continuity reviewer (QC) and director must be three different people. QC must also be independent of the producer and the person submitting the work. If the team is still forming, use a separate Quick project for experiments.

```sh
python -m filmkit.gates setup --director "Director Name" --technical "Technical Director Name" --qc "QC Reviewer Name" --producer "Producer Name"
python -m filmkit.gates status
python -m filmkit.gates status development
python -m filmkit.gates impact
```

Use the scope-specific status to find the current `key`, dependencies, `blocked_by` reasons and evidence. The owner of a stage prepares the work. The three reviewers assess the same submitted version on separate axes. See [review and revision](#review-and-revision) for the record format.

## What each stage needs

Replace `ID` with a shot ID, such as `platform`. Stages 3–10 repeat for every shot. The middle column names the approvals needed to submit. Storyboards, look tests and temporary sound can start earlier. Wait for FX acceptance before dispatching production frames, even when the shot needs no simulated effect. For a stage with no additional work, provide a short piece of evidence explaining that decision.

| Stage and owner | Required approvals | Evidence and acceptance check |
|---|---|---|
| 1. `development` · director | None | Show the premise, character change, ending and tone. Explain what the intended audience should remember and how the ending earns it. |
| 2. `preproduction` · producer | Development | Provide the script, floor plan, cast, permissions, budget, risk list, frame rate, size and color plan. Agree on IDs and sources. |
| 3. `animatic/ID` · editor | Preproduction | Time the storyboard, beats and temporary cues. Show why the cut happens here and whether the audience can follow the movement and reaction. |
| 4. `assets/ID` · art director | Preproduction | Present references, designs, models, scale, licenses and dependencies. Compare silhouette and local details with the references. This can proceed alongside the animatic. |
| 5. `layout/ID` · cinematographer | Animatic and assets | Supply a locked camera, plan view and clay render from the intended angle. Check lens, line of action, blocking and crop at the extreme poses. |
| 6. `animation/ID` · animation supervisor | Layout | Show motion with the chosen takes. Check emphasis, gaze, weight, contacts and any visible speech. Include the face reports when required. |
| 7. `lookdev/ID` · lighting lead | Layout | Compare shaders and lighting against references under the hardest conditions. Check texture scale, eyes and skin in motion. |
| 8. `fx/ID` · VFX supervisor | Animation and look development | Supply the portable scene, material coverage, applicable face reports and declared simulation evidence. Check random playback and priority frames before packing. |
| 9. `render/ID` · technical director | FX | Verify the complete job and frame hashes, or check the design or imported plate. Inspect worker boundaries and compare with the approved reference. |
| 10. `compositing/ID` · compositor | Render | Review the layered clip. Check mattes, alpha edges, grade, crop, titles, movement and attribution over the actual picture. |
| 11. `editorial` · editor | All composites | Play the full cut with credits. Check rhythm, screen direction, eyelines and continuity of light across every cut. |
| 12. `sound` · sound supervisor | Preproduction | Provide cleared takes, stems, the listening copy and measurements. Sound can develop alongside picture. Check synchronization against the current cut before accepting it. |
| 13. `delivery` · producer | Editorial and sound | Submit the encoded MP4, its provenance and QC evidence. Review the delivery specification, credits, captions and accessibility. Test recovery after acceptance. |

### Files checked at submission

- **Visible dialogue.** At animation, include one [face report](../guides/face.md) ending in `.face.json` per active speaker. At FX, reopen the submitted portable scene and create the reports from that version.
- **Blender FX.** Submit exactly one portable `.blend` and one [material report](../guides/look.md) ending in `.materials.json`. It must cover the same scene, size, frame rate and full source interval. Check wardrobe openings and unresolved material issues.
- **Rendered pictures.** A Blender shot needs its `job.json` and a matching `.frames.json`. Film Kit checks a full-frame design at render and an overlay at compositing. For imported images, preserve the verified plate and its source records.
- **Sound.** For a cue sheet, run `python -m filmkit mix --review cut-01`, listen to `reviews/cut-01.mix.wav` and include it in the evidence. For a direct audio track, attach the configured file. A changed listening copy reopens sound and delivery. See [attaching reviewed audio](../guides/audio.md#attach-the-reviewed-audio).
- **Delivery.** Submit exactly one MP4 from `finish`, its `.master.json` receipt and a matching full `.qc.json` report. An [OpenEXR pass test](../guides/review.md) is a separate check. The internal delivery workflow cannot certify a master exported by an external editor.

## Review and revision

Read `key` from `python -m filmkit.gates status development`. Replace the placeholders below with the active key, the submitter's name and a concrete reason. Save a new file such as `reviews/proposal-01.json`. Evidence paths must be relative to the film folder. Use durable, versioned copies outside the cache. For instance, freeze the brief and script under the names in this example before submitting them.

```json
{
  "scope": "development",
  "key": "copy-the-current-key-here",
  "axis": "submission",
  "status": "READY_FOR_REVIEW",
  "by": "Writer Name",
  "reason": "The ticket reveal now explains why Rani lets the last train leave.",
  "evidence": ["reviews/brief-01.md", "reviews/script-01.md"]
}
```

The author runs `python -m filmkit.gates record reviews/proposal-01.json`. Each reviewer inspects those files, saves a separate decision JSON and retains the same `scope`, `key` and all submitted `evidence`. Enter the registered name in `by`, give the actual `reason`, select the correct `axis` and set `status`. The technical director uses `technical`, independent QC uses `continuity` and the director uses `creative`.

Add a `review` object. This example is a finding on a picture review. It requires `NEEDS_REVISION`.

```json
{
  "review": {
    "frame": 18,
    "severity": "HIGH",
    "cause": "The word TOMORROW is legible in the window reflection.",
    "impact": "The audience learns the date before Rani smiles.",
    "recommendation": "Turn the ticket toward her body and check the reflection again."
  }
}
```

For a shot scope, use a **source frame** in `[in,out)`. For a film-wide scope, use a zero-based **edit frame**. For a written plan, choose the intended moment and name the relevant passage in `reason`. The severities are `OK`, `LOW`, `MEDIUM`, `HIGH` and `CRITICAL`. Resolve high and critical findings before acceptance.

Only the person who performed the review should run `python -m filmkit.gates record reviews/decision-01.json --human-reviewed` with their completed file. This records a local attestation. It provides no identity verification or digital signature.

| Status | What to do |
|---|---|
| `NOT_STARTED` | Dependencies are ready. Prepare the first submission. |
| `IN_PROGRESS` | The owner has recorded work in progress. Complete the evidence. |
| `READY_FOR_REVIEW` | Collect the outstanding independent reviews on this submission. |
| `NEEDS_REVISION` | Address the cause and submit a new version. |
| `APPROVED` | All three axes have accepted the work. Check the next scope. |
| `BLOCKED` | Inspect `blocked_by`, missing permissions, requirements and inputs. |
| `INVALIDATED` | Inputs, upstream decisions or evidence hashes changed. Review the impact. |
| `WAIVED` | The director accepted a documented creative exception. The other axes must still pass. |

For a creative exception, the director includes an `exception` object with `rationale`, `intent`, `continuity` and `risk`, plus evidence of the test. Technical failures cannot be waived. See [production principles](../../knowledge/production/doctrine.md).

## From approved FX to an encoded candidate

Once `fx/ID` is accepted and the owner has authorized the render, [pack and run the job](../guides/farm.md). This example uses the approved `platform` scene and its source range `[0,75)`. Adjust the paths and range for each Blender shot.

```sh
python -m filmkit.farm pack platform shots/platform/portable.blend renders/frames/platform
python -m filmkit.farm run renders/frames/platform 0 75
python -m filmkit.farm evidence renders/frames/platform reviews/platform.frames.json
```

Submit `renders/frames/platform/job.json` and `reviews/platform.frames.json` for `render/platform`. Plates and standalone designs use their checked sources without a Blender job. When all composites, editorial and sound have been accepted, encode the candidate and run full QC.

```sh
python -m filmkit finish renders/frames exports/master/studio-01.mp4
python -m filmkit.qc exports/master/studio-01.mp4 reviews/studio-01.qc.json
```

Submit `exports/master/studio-01.mp4`, `exports/master/studio-01.master.json` and `reviews/studio-01.qc.json` to `delivery`. Watch the whole encode and check the [picture and sound together](../guides/review.md#check-sound-and-motion-together). After acceptance, [archive and rehearse recovery](archive.md). Obtain separate permission to publish.

## Trace the impact of a change

Save a new `snapshot` before revising. Test the change in a working copy and compare `python -m filmkit plan --since reviews/baseline-01.json` with `python -m filmkit.gates impact`. Check the cost, rights and review implications with the owner. Keep each version of the evidence under a separate name.

After applying the change, read the impact again. An `INVALIDATED` scope needs the current digest in the submission's top-level `impact` field. A new decision can change that digest. Keep this field separate from the reviewer's description in `review.impact`. Leave `reviews/decisions/` untouched.

- **Move a cut or a line.** Check the edit, cue placement and every shot where mouth timing changes.
- **Change a roof height.** Trace shots using that model, including reflected views, shadows and collision geometry.
- **Revise a title.** Recheck the overlay, composite, edit and delivery. A title painted on a 3D wall also affects materials and rendering.
- **Remove a shot.** Old scopes appear in `removed`. Include the current digest and the reason in the next `editorial` submission. When it is ready for review, retired scopes leave the active list. The history remains available.
- **Rename or reassign a cue.** The sound review may change even when the samples are identical. Correct missing or misplaced `story.vo` references before submitting a mix. Let the editor judge intentional silence and overlaps.

## Alternate cuts

Save a complete manifest as `edits/short.json`. Paths remain relative to the film folder. Select `--cut short` on brief, status, impact, record, mix, pack, run, preview, finish, QC and archive planning or creation. For a shot trimmed to `[7,10)`, a review can refer to source frame 7, 8 or 9. Combined reports still use the edit clock starting at zero.

```sh
python -m filmkit brief --human --cut short
python -m filmkit.gates status layout/platform --cut short
python -m filmkit.gates impact --cut short
```

Cuts share one team and a consecutive decision history. At the first submission for a named cut, it inherits completed main-edit decisions up to that point. The kit rechecks every key, dependency and file hash. A stale approval reads `INVALIDATED`. Partial reviews stay with the main edit.

After that first submission, each cut develops its own decisions. Shared files can still invalidate both. Records without a cut name belong to the main edit. If an older project used a single record for several versions, compare the evidence with its original edit before continuing. To change review mode, [start a new project](modes.md).
