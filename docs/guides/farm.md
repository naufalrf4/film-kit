# Package and distribute Blender renders

Start with the [CPU exercise and local estimate](budget.md). If the profile and inputs stay the same, use one package from the first test to the last frame. Each worker is a process that renders a range of frames. It can run locally, on an SSH host or in an eligible Colab session.

## Prepare a production package

Run these examples from your film project root. The Blender shot `platform` uses the local range `[0,75)`. The end of a range is always exclusive. Imported plates and base graphics use their own compositing workflow.

1. Set dimensions and frame rate in `config/visual.json`, then set the device, quality and color profile in `config/render.json`. Declare the shot's visual dependencies in `film.json`. Save one scene per shot with an active camera. For this example, set Blender's inclusive frame range to 0 through 74.
2. Make linked libraries local. Use [Pack Resources](https://docs.blender.org/manual/en/dev/files/blend/packed_data.html?highlight=packing) and save. Remove sequencer strips, sounds, text blocks, File Output nodes, broken textures, image sequences, movies and external dependencies. Bake any facial animation and simulations. Open a fresh process and check a middle frame to catch solvers that need playback from the beginning. External caches stay behind.
3. Prepare a portable copy before submitting a Creator preview or Studio FX review. If you already have [scene evidence](look.md) for this version, skip the next two Blender commands and point `scene` at that portable copy. This example assumes `shots/platform/source.blend` exists. The script removes some traces of asset locations. Inspect the contents and licenses manually, including hidden objects and metadata. Use only trusted sources.

```sh
tools=.filmkit/modules/blender/tools
scene=reviews/v1/platform/portable.blend
blender -b --factory-startup --disable-autoexec shots/platform/source.blend \
  --python-exit-code 1 -P "$tools/portable.py" -- "$scene"
blender -b --factory-startup --disable-autoexec "$scene" --python-exit-code 1 \
  -P "$tools/inspect_scene.py" -- reviews/v1/platform/platform.materials.json --strict
```

If a returned package differs in scene, frame coverage, color profile or settings, keep both versions for investigation. Production checks match the worker recipe and scene hash against the reviewed evidence. When the worker can rewrite all its own results, verify provenance and compare pixels on a trusted machine.

For each shot, supply one portable `.blend` and one `.materials.json` report generated from that file. The report must cover every frame, match the dimensions and frame rate, and contain no technical findings. If a face speaks, include [a fresh check](face.md) for every speaking role from the same Blender file. Review the visual findings and follow the [workflow for your mode](../workflow/modes.md) before `pack` and `run`.

- **Creator** requires a preview accepted by the filmmaker. Use actual proxy footage for every Blender shot. The example above stores evidence in `reviews/v1/ID/`. Submit the MP4 with `--scenes reviews/v1` and check `python -m filmkit.gates status preview`. Without that option, Film Kit searches `shots/ID/`.
- **Studio** requires technical, continuity and creative decisions at `fx/ID`. For this example, check `python -m filmkit.gates status fx/platform`.
- **Quick** is for practice. Check `python -m filmkit status` and the [local exercise](budget.md).

For production, wait for the Creator preview to show `APPROVED` or for Studio FX acceptance. Use the exact file you submitted.

```sh
job=renders/frames/platform
python -m filmkit.farm pack platform "$scene" "$job"
```

`pack` requires a new directory. In production, it matches the scene hash to the shot evidence, requires a full color profile and checks the camera, baked controls and color settings. A package contains `shot.blend`, a single-shot `film.json`, worker code and `job.json`. Record the printed ID. Let the worker write only to `results/`. Hashes detect byte changes. They cannot establish provenance or artistic completeness.

For an alternate cut, include `--cut short` on both `pack` and `run`. For example, run `python -m filmkit.farm pack platform reviews/v1/platform/portable.blend renders/short/platform --cut short`. Use a fresh directory if the scene or review changes. The worker needs no edit name, cast list or audio data. The `evidence` command gets the job identity from the package.

## Confirm permission and settings before a run

- Recheck the mode's approval status before starting or resuming a job. Run `farm run` from the project root so Film Kit can check decisions, the scene hash and visual inputs. In Studio, the job recipe's `approval` comes from the FX `accepted` record. In Creator, Film Kit derives it per shot from scene evidence and visual inputs. A music-only change may reuse an existing job after the new preview is accepted. If inputs change, inspect `python -m filmkit.gates impact` and repackage affected jobs in new locations after approval. A worker detached from the project has only the decision captured at packaging time.
- Confirm the owner has authorized the scope. **Full rendering, transferring data and using paid services each need appropriate permission.** For remote work, check that an authorized party controls the host or session, that asset transfer rights cover the destination and that cost, time, quota and storage limits are clear. Identify who will shut the worker down and confirm copy deletion requirements.
- Use the same Blender version on the authoring machine and worker. Check the build, drivers, device and color configuration. Try one frame, then light and heavy sections. Compare crops, highlights, moving edges and color across machines. Keep quality and device settings fixed inside the package.

With no destination option, `run` works locally. This command renders only frame 36 if it lacks a valid result. Save the JSON on standard output for [timing estimates](budget.md) and standard error as a separate log.

```sh
python -m filmkit.farm run "$job" 36 37 > reviews/platform-test.json 2> reviews/platform-test.log
python -m filmkit.budget "$job" reviews/platform-test.json
```

## Split a range

`python -m filmkit.farm split 0 75 1.5 3` plans the work without starting a worker. At 1.5 and 3 seconds per frame, the first machine gets `[0,50)` and the second gets `[50,75)`. Both should spend 75 seconds rendering. Use rates measured on fresh frames with the same shot and profile. Add setup, transfer and verification time to the slowest path and compare it with local rendering. Calculate each machine's cost from its billable duration.

Assign one writer per range. Send one package at a time to each host. If some frames are already complete locally, split only the remaining work. A destination skips valid frames present **on that machine**. Results stored only on your local machine can be rendered again remotely.

## Run over SSH after approval

Prepare a Linux worker with Python 3.11 or later, Blender and rsync. The sending machine needs an SSH client and rsync. Use a verified host alias, a known host key and an authorized identity. Confirm that `python3` and `blender` are available in a noninteractive shell. The adapter uses [strict host key checking](https://man.openbsd.org/ssh_config.5) and [rsync](https://download.samba.org/pub/rsync/rsync.1.html). Keep keys, repositories, tokens and audio account details out of the package.

The example assumes both ranges are still needed at their destinations. Run each command in a separate terminal for parallel execution. Substitute aliases for your authorized machines.

```sh
python -m filmkit.farm run renders/frames/platform 0 50 --host render-a
python -m filmkit.farm run renders/frames/platform 50 75 --host render-b
```

Only the listed package files and `job.json` go to `.cache/filmkit/jobs/ID` relative to the remote account's home directory. The adapter retrieves the requested PNG and SHA-256 pairs into `results/ID` in the local package and verifies them. Its final report gives the destination and range. For `filmkit.budget`, use the worker JSON containing `elapsed`, `seconds`, `rendered`, `reused` and `bytes`. Measure transfer time separately.

To run a worker manually, transfer a complete, clean package without old results using an approved method. Inside the package, run `python3 -m filmkit.farm.worker FIRST STOP ID` with the local frame bounds and ID from `pack`. Save the JSON from standard output separately. Retrieve and verify `results/ID` before releasing the machine.

## Run on Colab after approval

[Google's Colab FAQ](https://research.google.com/colaboratory/faq.html?hl=en) prohibits distributed computing workers on free managed runtimes without a positive compute unit balance. The Film Kit adapter runs such a worker. Use only an eligible runtime within an approved budget. T4 availability and session length can change. If the quota runs out, stop and record the remaining ranges.

1. Once you have permission to access the account, check `colab sessions` and `colab usage` with the [Google Colab CLI](https://github.com/googlecolab/google-colab-cli). Choose an active session the CLI can control. The example name `filmkit-check-t4` assumes a dedicated session. Create a new session with `colab new -s filmkit-check-t4 --gpu T4` only on request and with cost approval. Check the session list again if the response is interrupted.
2. The kernel needs Python 3.11 or later and the Blender version used by the package on `PATH`. If T4 setup is authorized and the package uses Blender 5.3.0, run `colab exec -s filmkit-check-t4 -f .filmkit/modules/providers/colab_t4.py --timeout 600` from the film project. The script checks for a T4, downloads the Linux x64 archive if absent, verifies its SHA-256, checks CUDA detection and sets the kernel's `PATH`. Compare the checksum against `blender-5.3.0.sha256` in the [Blender release directory](https://download.blender.org/release/Blender5.3/). Recheck after any kernel restart.
3. For a T4, choose `CUDA` before approval and packaging. After a local check, select a frame you need at the destination. For example, run `python -m filmkit.farm run renders/frames/platform 36 37 --colab filmkit-check-t4`. Open the retrieved PNG locally and check its checksum before extending the range.
4. The adapter checks versions and sends chunks of up to 6 MiB. It reuses packages while they remain in `/content`. A ZIP carries PNGs and checksums without re-encoding. The adapter verifies download chunks and then the frame pairs in a temporary directory before moving them into place. Keep ranges short enough to retrieve the results before the session ends. `run` neither creates nor stops sessions.
5. Once the local results are safe, use `colab stop -s filmkit-check-t4` only for a dedicated session you are authorized to close. Check `colab sessions` and the latest usage. Film Kit's local transport checks simulate the CLI. Verify live session availability separately.

## Check PNG metadata

The worker checks the CRC of each chunk in the temporary PNG. It removes labels for the source file, host, Cycles processing time, memory statistics, date and modification time. Pixel data, sample counts, frame numbers, color profiles and rights-holder notices remain intact. Production rejects stamps burned into the pixels. Use a separate layer for marked review copies. See [Blender metadata](https://docs.blender.org/manual/en/4.2/render/output/properties/metadata.html) and the [PNG specification](https://www.w3.org/TR/png-3/).

Inspect scene and camera names, free-text notes, Blender files, older working copies, EXRs, logs and imported results before transfer. Filtering PNG metadata cannot anonymize a project. Record duration, hardware and workload in a separate report. A matching hash verifies file integrity. Different GPUs, drivers or application versions can produce different pixels.

## Recover a job and collect final evidence

Check the previous process before retrying. A timeout or dropped connection can leave the worker running. At the destination, check the package ID, version and the pair `000036.png` and `000036.sha256`. Once you confirm that permission and budget still apply, repeat the range on the same worker. It skips valid frames and recalculates the rest. If you lose the session, inventory the verified results already retrieved locally. Avoid automatic replacement purchases or repeat transfers. Clean up remote packages as agreed.

Use `renders/frames/SHOT_ID` for each Blender shot. Once **all** frames for the shot are back, write evidence to a new project path.

```sh
python -m filmkit.farm evidence renders/frames/platform reviews/platform.frames.json
```

- [ ] Match the package ID, scene evidence and hashes for every frame. In Studio, run `python -m filmkit.gates status render/platform`, then submit `renders/frames/platform/job.json` and `reviews/platform.frames.json`. In Creator, `finish` checks job results directly against the accepted preview. Keep evidence outside the cache.
- [ ] Watch motion through the joins between machines' ranges. Check for missing or duplicate frames, color shifts, flicker and denoising artifacts. Review [each shot's composite and graphics](review.md).
- [ ] After Creator preview approval or Studio editorial and sound approval, and once master creation is authorized, run `python -m filmkit finish renders/frames exports/master/film-v1.mp4`. Choose a new name. This workflow combines display-ready PNGs, plates or supported designs and encodes H.264 at CRF 15 with 256 kbps AAC when audio is present. Preprocess external film-wide graphics or move them to shot layers.
- [ ] Review the encode, sync, credits and [delivery requirements](../../knowledge/disciplines/delivery-access.md). Record QC results and the delivery decision. Publishing requires separate permission.
