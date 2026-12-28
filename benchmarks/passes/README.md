# Check a multilayer OpenEXR frame from Cycles

Can a compositor isolate a moving box against transparency, measure its depth and read the surface normals and motion? This exercise exports a single frame in a separate two-thread CPU process. It leaves the saved scene unchanged and bypasses the normal PNG workflow, sequencer and compositor.

## Make the test scenes and export frame 2

Start in the Film Kit source folder. You need Blender and, for the verified path below, [OpenImageIO's Python bindings](https://openimageio.readthedocs.io/en/stable/pythonbindings.html) in the interpreter running `filmkit.passes`. The optional `oiiotool` executable is useful for manual inspection.

```sh
work=$(mktemp -d)
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P tests/visual/test_passes_blender.py -- "$work/scenes"
python -m filmkit.passes "$work/scenes/sharp.blend" 2 "$work/sharp" \
  --require-vector --require-verification
python -m filmkit.passes "$work/scenes/blur.blend" 2 "$work/blur" \
  --require-verification
python -m filmkit.passes "$work/scenes/layer.blend" 2 "$work/layer" \
  --require-vector --require-verification
```

If installed, run `oiiotool -a --info -v "$work/sharp/frame.exr"` to list the parts and channels. The equivalent Python call for the first export is `filmkit.passes.export(blend, 2, output, require_vector=True, require_verification=True)`.

Use a trusted local `.blend` with a camera, one enabled [View Layer](https://docs.blender.org/api/5.3/bpy.types.ViewLayer.html), a single view and no render border. Use a CPU-compatible denoiser or switch denoising off. Choose a nonnegative integer frame inside the scene range and a new destination directory. Resolution and sample count come from the scene. The destination appears only after export and all requested checks succeed.

## Read the image and receipt

`frame.exr` is a [multilayer OpenEXR](https://docs.blender.org/api/current/bpy.types.ImageFormatSettings.html) with 32-bit floating-point channels and [lossless ZIP compression](https://openexr.com/en/latest/TechnicalIntroduction.html). Match channels by their full names, including the layer prefix. For example, the horizontal vector in the test is `Test.Layer.Vector.X`.

| Pass | Inspect |
|---|---|
| `Combined.RGBA` | Scene-linear picture and alpha coverage |
| `Depth.Z` | Distance to the visible surface |
| `Normal.XYZ` | Surface direction |
| `CryptoObject` and `CryptoMaterial` | Selection IDs and coverage, with a manifest for each |
| `Vector.XYZW` | Motion data when native blur is inactive |

[Blender omits the Vector pass when native motion blur is active](https://docs.blender.org/manual/en/latest/render/layers/passes.html). The exporter honors both scene and layer blur settings. For effective blur it records `settings.vector_omitted` as `native_motion_blur`. Requesting `--require-vector` in that case fails before rendering. Save a separate version with blur off if you need to apply motion blur in post.

`receipt.json` records SHA-256 hashes for the scene and EXR, render device, samples, resolution, OpenColorIO version, linear space, display, view, look, exposure and gamma. When available, `config_sha256` covers the color configuration file only. Preserve LUTs, linked assets and custom curves separately. Apply the [view transform](https://docs.blender.org/manual/en/5.0/render/color_management/color_spaces.html) to a preview of the color channels and keep the data channels raw.

OpenImageIO checks size, channel types, compression, channel names and both Cryptomatte manifests. It [decodes each part in scanline blocks](https://openimageio.readthedocs.io/en/v3.2.1.1/imageinput.html). If the module is missing, `--require-verification` stops before Blender starts. Without that flag or the module, the format check covers only the [four-byte EXR signature](https://openexr.com/en/latest/OpenEXRFileLayout.html) and reports `unverified`.

## Acceptance checks

The fixture uses a 64 × 48 output, two Cycles samples and Cryptomatte depth 4. These counts are specific to the three test scenes. Additional passes and different Cryptomatte depths change the totals.

| Scene | Scene blur | Layer blur | Vector | Parts | Channels |
|---|---|---|---|---:|---:|
| `sharp.blend` | Off | On | Present | 8 | 28 |
| `blur.blend` | On | On | Omitted | 7 | 24 |
| `layer.blend` | On | Off | Present | 8 | 28 |

- [ ] Match both file hashes. Check that `verification.status` reads `verified` and both manifests have entries.
- [ ] In `sharp`, check for zero alpha at a corner, full alpha at the center, positive box depth, a normal near unit length and nonzero horizontal motion.
- [ ] Repeat `blur` with `--require-vector` and a fresh output path. Expect failure with no published output directory.
- [ ] Run `python -m unittest discover -s tests -p test_passes_blender.py -v` for pixel checks, missing channels, truncation, blur conflicts and protection of existing outputs. Pixel checks require OpenImageIO.

A single frame establishes what the compositor can read. Judge edge quality and temporal stability on a moving sequence.
