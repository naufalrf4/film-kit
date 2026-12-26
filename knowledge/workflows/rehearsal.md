# Rehearsing before you commit to a render budget

**Goal.** Test the graphics, timing, sound and render workers at low cost. From the kit source, create a Quick study with `--mode quick` or `--study`. After the experiment, start a [separate production project](../../docs/workflow/modes.md). One filmmaker decides story, preview and delivery in Creator. In Studio, the crew reviews each stage.

## One question per experiment

An *animatic* tests timing. A *playblast* tests movement. A *wedge* compares values of one variable, such as sample count or roughness. A *pilot* runs the hardest section with the target settings. Low resolution can hide subpixel details, temporal noise and gaps in skin. A pilot tells you what to expect only for the settings and hardware you recorded.

1. Set up one inexpensive shot and one high-risk shot. Save a snapshot of the edit and mark three key moments. Measure elapsed time without having to watch every frame.
2. Lock the timing and sound. Check the hook, action, reaction and legibility before shading. Use original designs or material with clear rights.
3. Test focus, alpha edges, occlusion, motion, reflections and sound where they're most likely to fail. Use consecutive frames for moving subjects. Compare identical crops across two versions.
4. Record the engine version, backend, resolution, sample count, denoising, color settings and competing workloads. Measure startup time, median and 95th-percentile frame times, and VRAM use. Measure again if the profile changes. CUDA core counts alone cannot predict performance on another machine.
5. Estimate the cost along the longest chain of dependent tasks, including transfer, assembly and review. Resume from a checkpoint on a working copy and verify checksums and chunk boundaries.

## A locally tested exercise

From the kit source, follow the [graphics exercise](../../docs/guides/graphics.md) to create the 132-frame compass project. Run the first command in the generated project directory to save a snapshot. Change one text element in the working copy before running the remaining commands. Use fresh output names on each repeat.

```sh
python -m filmkit snapshot reviews/before.json
python -m filmkit preview renders/previews/v1.mp4
python -m filmkit.qc renders/previews/v1.mp4 reviews/v1.qc.json --preview
python -m filmkit plan --since reviews/before.json
```

In a hybrid version, the precision compass has 72 marks around a 96 mm dial. Forma supplies the model, Blender handles materials and animation, and an overlay adds the labels. A title change affects only the graphics and edit. A diameter change calls for a new measurement after import and a review of the new render. See the [geometry contract](../../docs/guides/forma.md) and [measurement method](../../docs/guides/budget.md).

**Advanced test.** Compare one clip rendered in a single run with the same clip assembled from chunks rendered by different workers. Record lighting or denoising seams even if every file hash checks out. Verify physics caches separately. Jumping to a frame in a simulation can produce a different result from playing through to it.

## Accept or repeat

- [ ] Timing, aspect ratio, fonts, text and audio match the edit. Someone has inspected exposure warnings near moving graphics.
- [ ] Only the intended shots changed. Missing or corrupt frames block export. The test receipt corresponds to the pixels actually used.
- [ ] The estimate separates startup cost from time per frame. Peak memory figures include the test conditions. Recovery leaves other versions intact.
- [ ] Record one concrete decision with a frame number, cause, impact and action. Keep the study results as practice evidence. Record human decisions in the production project using current evidence.

**Sources.** This Film Kit procedure draws on the compass study and the [five-shot dialogue exercise](../case-studies/acting.md). See [lighting and rendering](../technical/lighting-rendering.md) and [simulation](../technical/simulation.md) for scheduling, file handling and GPU variability. A test on one machine cannot establish equivalence across backends.
