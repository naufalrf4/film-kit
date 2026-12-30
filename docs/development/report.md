# Verification report

Film Kit 1.0.0 is an animation starter kit. The checks below cover local editing, rendering, review and recovery. A production still needs a rights review, a screening and an appropriate delivery test on the intended hardware.

## Local results for 1.0.0

On December 31, 2026, a clean Linux checkout passed all **255 tests** in one run with no skips. The machine used Python 3.14.10, FFmpeg 9.1 and Blender 5.3.0. The 102 offline tests also passed on Python 3.11 and 3.12.

| Check | Result |
|---|---|
| `make check` | 94 unit, 8 regression, 109 integration, 28 visual and 16 end-to-end tests passed. Ruff and the documentation checks passed. |
| [Compass](../../examples/motion/README.md) | The exported file decoded to 132 frames at 24 fps and 540 × 960 pixels. |
| [Courtyard](../../benchmarks/README.md#start-with-the-courtyard) | The second run reused all 12 frames. Changing the grade required zero new Blender frames. |
| [Synthetic station](../../examples/transit/README.md) | The contact check tracked eight wheel treads across 48 frames. The train stopped at frame 41. |

Run `python scripts/check.py all --list` to compare your test inventory. The [two English layout checks](../../tests/integration/test_graphics.py) measure the title's safe area and the gap between the lines. Watch the encoded clip to judge reading time.

## What you can repeat

Run the [test matrix](testing.md) in a clean source checkout. For a visible result, make [the compass edit](../getting-started/start.md) and run [the CPU courtyard rehearsal](../../benchmarks/README.md). The first tests type, timing, graphics and encoding. The second tests a Blender job, a repeat run, frame reuse, a grade change and a second encode.

| Area | Evidence to inspect | What needs a person |
|---|---|---|
| [Story and review](../workflow/modes.md) | Try a Quick exercise, check the three Creator decisions and trace Studio dependencies through 13 stages. Revisit one decision after changing a named cut. | Does the reveal work? Who can accept this version? |
| [Character performance](../guides/face.md) | Compare supplied phonemes with estimated timings. Inspect closure, idle controls, gaze, contact surfaces and intermediate poses on the reopened rig. | Does the actor sound and move like the same person throughout the cut? |
| [Look development](../guides/look.md) | Trace visible objects, evaluated materials, used shader slots, missing maps, camera changes and wardrobe openings. | Do the hair, silhouette, scale, reflections and light hold up in motion? |
| [2D and hybrid work](../guides/graphics.md) | Check the four aspect ratios, full-frame designs, alpha layers and the [Meridian overlay](../../benchmarks/precision/README.md). | Can someone read each label before it moves away? |
| [Sound](../guides/listen.md) | Match selected takes, listening WAV, encoded channels and cue positions. Try a shifted signal of the same duration. | Can the audience follow the line and hear what changes? |
| [Recovery](../workflow/archive.md) | Restore an archive to a new directory. Verify decisions, image frames and decoded sound. | Does the complete restored film match the accepted cut on the target player? |

## Earlier local production studies

The development review on December 30, 2026 found [42 cases](risk-audit.md), including ten critical failures with local fixes and regression checks. These findings describe the paths exercised. The checks use trusted workspaces and synthetic reviewer identities. They cannot authorize a film.

An earlier run stopped after 232 of 253 tests. The remaining 21 passed in a second process. The cause of the interruption is unknown. The full run above includes those 253 tests and the two new layout checks.

Seven archives containing 2,937 files were restored from saved pictures on the same host. The rebuilt MP4s and all 964 decoded frames matched. The five studies with sound also matched at the decoded PCM level. The performances and source audio are private. [Measurements](benchmark.md) describe the settings and [the acting study](../../knowledge/case-studies/acting.md) explains what changed on screen.

The revised speech study still has an unusually brief /f/ contact at frame 35 and a flat tongue silhouette at 57. Blinks at 4 and 42 read clearly. Hair density and shoulder motion need another pass. These observations belong to one rig.

## Checks for a production team

1. **Director and performers.** Screen two interpretations of the same take without labels. Ask a fluent listener when the character's intention changes. Keep the take and camera fixed for the first revision.
2. **Art and technical direction.** Test a cleared hero asset and a complete shot at the target size. Measure the hardest frames before estimating memory and cost. Check hair, contact, reflections and motion against reference.
3. **Production.** Verify every asset's scope and credit. Test an authorized second machine, a real disconnect, a worker change and recovery away from the source host. Use separate access controls and backups when crews share write access.
4. **Finishing and accessibility.** Take one shot through the actual compositor, editor and player. Review alpha, color, isolation channels, captions, audio description where needed, loudness and credits. The local EXR probe does not establish an ACES round trip.

The local studies did not exercise a rented GPU, Colab T4, live paid synthesis, remote CI, Windows or macOS. Provider tests cover local request preparation, command behavior and representative responses. The [interchange guide](../../knowledge/technical/interchange.md) distinguishes available integrations from tools that require an evaluation.
