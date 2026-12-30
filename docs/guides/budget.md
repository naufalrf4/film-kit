# Measure a local render and estimate one shot

Time a small batch before choosing hardware or splitting the work. Record active render time, wall time, PNG sizes, peak RAM and VRAM, and a motion sample. Keep the results of a pipeline smoke test separate from timings at production quality.

## Run a CPU smoke test without paid services

From the kit source root, create a separate practice project with Python 3.11 or later and Blender on `PATH`. This shell example uses the bundled scene, 108 × 192 pixels, two samples and three frames. It needs no account, extra assets or GPU. `--study` creates a Quick project, just like `--mode quick`. For production, follow the [approval and packaging steps](farm.md) in your film project.

```sh
set -eu
work=$(mktemp -d)
python -m filmkit new --study "$work/study"
cd "$work/study"
python - <<'PY'
import json
from pathlib import Path

visual = Path("config/visual.json")
size = json.loads(visual.read_text())
size.update(width=108, height=192)
visual.write_text(json.dumps(size, indent=2) + "\n")

profile = Path("config/render.json")
settings = json.loads(profile.read_text())
settings["render"].update(device="CPU", samples=2)
profile.write_text(json.dumps(settings, indent=2) + "\n")
PY
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P .filmkit/modules/blender/tools/courtyard.py -- platform shots/platform/demo.blend
job=renders/frames/platform
python -m filmkit.farm pack platform shots/platform/demo.blend "$job"
python -m filmkit.farm run "$job" 36 39 > reviews/bench.json 2> reviews/bench.log
python -m filmkit.budget "$job" reviews/bench.json
python -m filmkit.farm run "$job" 36 39 > reviews/resume.json
```

The range `[36,39)` contains source frames 36, 37 and 38. Inspect the PNGs in `renders/frames/platform/results/ID/` and each matching `.sha256` file. On a fresh package, `bench.json` should report `rendered=3`. Running again without changes should report `rendered=0` and `reused=3`. Keep the practice directory path and use fresh log names for subsequent runs.

To try scheduling without launching Blender, run `python -m filmkit.farm split 0 75 1.5 3` from the kit or film project. These rates are hypothetical. Splitting a range does not check the scene or hardware.

## Choose a profile to measure

In a new project, `config/visual.json` holds the dimensions and frame rate. The `render` object in `config/render.json` sets Cycles, device, `seed`, `persistent`, `denoise`, color, `samples` and `threshold`. A shot in `film.json` can override only the two sampling settings, for example `"render":{"samples":40,"threshold":0.019}`. Stills and packages use the merged settings. Checkpoints have their own preview profile.

- `CPU`, `CUDA` and `OPTIX` explicitly select a device backend. Film Kit filters for RTX names with `OPTIX`. If it cannot find the requested GPU, it stops. If `device` is absent, check the device saved in the scene.
- With an explicit device, Film Kit enables adaptive sampling and normally Open Image Denoise. Set `denoise=false` to disable denoising. A `color` profile controls display, view, look, exposure and gamma. Without that profile, an explicit device selection uses AgX. Production requires a complete profile.
- Measure one process per GPU and record the `Selected` device list from the log. One process can select several matching GPUs. Monitor peak memory during loading, rendering and denoising. [Persistent Data](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/performance.html) can speed up later frames while retaining memory. When VRAM fills up, [using system RAM](https://docs.blender.org/manual/en/5.3/render/cycles/gpu_rendering.html) can slow the render. Stop extending the range if memory gets tight. Test instancing, texture changes on distant objects or `persistent=false` separately before proposing a revision.
- Measure light, typical and heavy sections again at the target settings. Compare [hair detail, highlights, glass and flicker](../../knowledge/technical/lighting-rendering.md) at delivery resolution and playback speed. Avoid extrapolating a full film from the tiny exercise.

## Read the estimate

Use the worker's original JSON from standard output for the same package, machine and profile. Capture standard error separately. If you have several measurements, list their files after `"$job"`. Remote host and session summaries omit some worker metrics. The following read-only command uses example limits and transfer rates.

```sh
python -m filmkit.budget "$job" reviews/bench.json \
  --batch-frames 12 --setup-seconds 30 --upload-mbps 20 --download-mbps 80 \
  --limit wall_seconds 90 14400 --limit disk_mib 500 8192 \
  --limit tokens 9000 20000 --limit elevenlabs_credits 150 500 \
  --limit revisions 2 4 --limit vram_mib 6000 8192 --limit ram_mib 8400 16384
```

| Result | Interpretation |
|---|---|
| `frames` | Only nonempty PNGs with matching checksums count as ready. Missing and damaged frames count toward the remaining work. |
| `sample` | Active seconds and PNG bytes are divided by the number of newly rendered frames. `batch_rate_range` gives the range of batch averages in seconds per frame. An entirely cached run adds no new rate measurement. |
| `forecast` | Assumes one worker processing batches serially. Each batch with remaining work adds the average difference between wall time and active time. Batch boundaries start at the shot's `in`. Without `--batch-frames`, the entire shot forms one batch. |
| Transfer | `--setup-seconds` counts once. Effective rates in megabits per second estimate one package upload and the download of new PNGs and checksums. Omit the upload rate if the package is already present. Omit both rates for a local estimate. |
| `limits` and `flags` | Each `--limit` takes a name, current usage and ceiling. Only time and disk include projected usage. Enter measured memory peaks and actual token, credit and revision counts. `local_disk` flags insufficient local space. |

With `--strict`, exit code 1 means a limit has been reached or exceeded, or available space is insufficient. Invalid input returns code 2. The estimator neither provisions nor stops machines. Allow time and space for queues, workload changes, temporary archives, retries, encoding and final checks. Stop before exceeding an authorized quota.

## Monitor a running local batch

Once the first frame finishes, run this command from a second terminal in the same project directory. Use a fresh log from a single process. Keep live logs and completed reports in separate estimates.

```sh
python -m filmkit.budget renders/frames/platform --live-log reviews/bench.log
```

`source=recent_verified_frames` uses up to eight of the most recent frames that match the package and checksum. It ignores a truncated final line. The estimate assumes batch startup has already finished and makes no deduction for time spent so far on the active frame. Measure again as the GPU heats up or the camera approaches a demanding detail. Retain the completed JSON as the final record.

## Supply separate passes to a compositor

Packaged jobs produce 16-bit PNGs. To try EXR output, choose one frame from a trusted copy of a small scene. `passes` uses the resolution and samples saved in the `.blend` independently of the project profile. The following example runs from the **kit source root** and uses a synthetic box at 64 × 48 pixels on CPU.

```sh
exr=$(mktemp -d)
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P tests/visual/test_passes_blender.py -- "$exr/scenes"
python -m filmkit.passes "$exr/scenes/sharp.blend" 2 "$exr/check" \
  --require-vector --require-verification
```

Inspect `frame.exr` and `receipt.json` in `"$exr/check"`. The OpenImageIO Python bindings check 32-bit float channels, ZIP compression, dimensions, readable data and the Cryptomatte manifest. If the module is missing, `--require-verification` stops the check. Without that option, an output with no reader is marked `unverified`. With [motion blur enabled](https://docs.blender.org/manual/en/latest/render/layers/passes.html), `--require-vector` rejects the conflict. Omit that option to keep blur and skip the Vector pass. Inspect [color, alpha and mattes](../../knowledge/technical/compositing-color.md) before handing off the image. A single frame provides no evidence of a complete shot render.
