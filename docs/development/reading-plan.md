# Learn Film Kit in three weeks

The first 21 public commits reconstruct the kit in dependency order from an existing local project. The commit dates follow the three-week study schedule below. The public history was assembled on December 31, 2026. Use the complete checkout for the exercises. Early commits introduce individual pieces before the full CLI is available.

Start with [a four-second cut or a complete graphic](../getting-started/start.md). Keep the first result. At the end of each week, compare the same cut after changing one decision.

## Week 1 · Build an edit

| Day | Read | Try |
|---:|---|---|
| 1 | [Project plan](../../filmkit/project/plan.py) | Trace the two shot ranges. Explain why 75 and 45 frames make four seconds at 30 fps. |
| 2 | [Asset registry](../../filmkit/assets/registry.py) | Choose a proxy and identify its owner, permitted use and file version. |
| 3 | [Media and receipts](../../filmkit/pipeline/artifacts.py) | Identify which values connect a reusable file to the recipe that made it. |
| 4 | [Sound timeline](../../filmkit/audio/timeline.py) | Find the 48 kHz sample at the ticket cut. Move one effect 80 ms earlier on paper. |
| 5 | [Story and acting](../../filmkit/story) | Mark the first frame the audience should know the answer. Check what happens if the line arrives early. |
| 6 | [Motion design](../../modules/motion2d) | Compare one title at portrait and landscape sizes. Check the final chart against its data. |
| 7 | [Preview and layers](../../filmkit/delivery/preview.py) | Make a second preview. Compare the held image, cut length and first readable frame. |

## Week 2 · Build and inspect the picture

| Day | Read | Try |
|---:|---|---|
| 8 | [Blender set and lighting tools](../../modules/blender) | Open the courtyard. Change one light while holding the lens and exposure fixed. |
| 9 | [Character controls](../../modules/blender/characters) | Separate a blink, a jaw closure and a weight shift. Identify the control that owns each movement. |
| 10 | [Street and rail geometry](../../examples/transit/README.md) | Compare wheel contact on the approach and after the stop. Mark which dimensions are invented. |
| 11 | [Simulation](../../benchmarks/simulation/README.md) and [precision geometry](../../benchmarks/precision/README.md) | Check a baked pose in a new process or measure a ring after import. |
| 12 | [Render workers](../../filmkit/rendering/farm) | Run the three-frame [CPU test](../guides/budget.md) twice. Compare rendered and reused counts. |
| 13 | [Quality checks](../../filmkit/qa) | Compare a localized flash with an intentional wipe. Record a frame and a reason. |
| 14 | [Review and delivery](../../filmkit/pipeline) | Trace a reviewed picture and WAV to the delivery candidate. Identify which decisions depend on the mix. |

## Week 3 · Make the project portable

| Day | Read | Try |
|---:|---|---|
| 15 | [Project creation](../../filmkit/project/template.py) | Create two projects in different modes. Compare the configuration and hidden runtime directories. |
| 16 | [Field guides](../../knowledge/README.md) | Search for “eye trace” and test the suggestion on the first cut. |
| 17 | [Filmmaking skills](../getting-started/skills.md) | Give one reviewer a single question, two frames and a constraint. Ask what the evidence cannot establish. |
| 18 | [Examples](../../examples/README.md) and [benchmarks](../../benchmarks/README.md) | Pick a study with inputs you already have. Compare its first and last frame. |
| 19 | [Test groups](../../tests) | Choose a failing case you can reproduce with a small synthetic input. Verify the behavior at both sides of the boundary. |
| 20 | [Development checks](testing.md) and [recovery](../workflow/archive.md) | Run the applicable tests. Restore an edit to another directory and compare picture and sound. |
| 21 | [Gallery](../../assets/README.md) | Reproduce one still. Screen your own cut and record the one decision you would change next. |

Finish with the original cut, the revision, the evidence for the change and a playback copy another person can inspect. Keep private inputs and unlicensed footage out of any public handoff.
