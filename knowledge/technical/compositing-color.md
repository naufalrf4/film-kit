# Compositing, color and image handoff

Find out what the pixel values mean before combining images. Decide where to adjust light, extract mattes and add type. Then check that the receiving application reads highlights, transparent edges and timing as intended.

## Choose a path for the deliverable

| Requirement | Workflow | Limits |
|---|---|---|
| Crop, adjust contrast, add titles and deliver SDR video | **Film Kit** starts with display-ready PNGs. Crop first, apply color correction and glow, then add straight-alpha graphics and encode. | An explicit device profile defaults to AgX unless a color profile overrides it. When following scene settings, inspect the saved view. A 16-bit PNG may already be tone mapped. Clipped highlights are gone. |
| Change a light's contribution, preserve bright highlights or combine 3D effects | **External compositing** starts with linear OpenEXR files from the render and an agreed channel list. Keep viewing copies separate from the source. | Standard jobs and `finish` use PNGs. Retain the EXRs as separate sources. To return to the kit, export an SDR PNG sequence with the agreed view transform applied. |
| HDR master, ACES delivery or broadcast specification | **Color-managed finishing** requires an application that supports the requested format. Confirm the review display, color space, transfer curve, reference luminance and codec. | Review HDR separately from SDR. If a suitable screen and measurements are unavailable, mark that part of the review as outstanding. |

## Linear light, displays and transforms

In *scene-linear* data, doubling the light energy under otherwise identical conditions doubles the represented value. Two red contributions of 0.6 can add to 1.2. Store the result in floating point. Clipping it to 1 too early discards highlight differences. *Display-referred* data describes an image intended for particular viewing conditions. A display curve can compress highlights and change saturation. Adding pixels after this curve generally produces a different result.

*Linear* describes the relationship between values and light. Primaries and white point determine what colors the RGB values represent. Two linear files can still describe different colors. See Blender's guides to [color spaces](https://docs.blender.org/manual/en/5.0/render/color_management/color_spaces.html) and [views](https://docs.blender.org/manual/en/5.0/render/color_management/displays_views.html). The available names depend on the application version and loaded configuration.

1. **Identify the source.** Ask for the input color space, camera curve, signal range and any transforms already applied. Use the appropriate camera-specific decoding for log footage. Interpret texture base color according to its source. Read normals, roughness, depth, masks, alpha and vectors as data, without color transforms.
2. **Match working spaces.** Convert color sources once to the agreed linear space before adding light contributions. Assigning a new label changes how values are interpreted. A conversion changes the values to preserve the represented colors. Keep negative values and values over one until you understand their origin.
3. **Record the review view.** Save application, version, configuration, display, view, look, exposure, white balance and any intentional LUT. A lookup table (LUT) maps input values to output values. Confirm the expected spaces on both sides of the table. Work through the review view while keeping the linear source free of that baked-in transform.
4. **Prepare the output.** Apply the agreed output transform once per viewing path. Review a sample on the target device. An AgX-processed PNG will get a second tone mapping if you treat it as a linear render and apply AgX again.

### When to use ACES

[OpenColorIO](https://opencolorio.readthedocs.io/en/latest/) executes the transforms in a configuration. [ACEScg](https://docs.acescentral.com/encodings/acescg/) uses linear AP1 primaries for CG and compositing. [ACES2065-1](https://docs.acescentral.com/encodings/aces2065-1/) uses linear AP0 as the reference interchange representation. Match the requested delivery format. An [ACES output transform](https://docs.acescentral.com/system-components/output-transforms/) accounts for the display and viewing conditions. Keep AgX off that same path.

**Compatibility test.** The [official CG configs](https://opencolorio.readthedocs.io/en/latest/configurations/aces_cg.html) have minimum OCIO versions. `cg-config-v4.0.0_aces-v2.0_ocio-v2.5` needs 2.5 or newer. `cg-config-v5.0.0_aces-v2.1_ocio-v2.6` needs 2.6 or newer. Match the full identifier in both applications. Prepare neutral gray at 0.18, saturated red, skin, sky and a lamp with linear values above one. Check values before the view transform and compare the final images on the same display. Gray alone can stay neutral even with the wrong primaries. See the [library test results](interchange.md).

## Alpha and image edges

Straight alpha stores unweighted RGB and coverage `a` separately. Premultiplied alpha stores weighted color `P = a × RGB`. To place foreground over background, work in the same linear space and weight each color by its own alpha. The [source-over rule](https://www.w3.org/TR/compositing-1/) gives the output color and alpha.

- `P_out = P_front + (1 − a_front) × P_back`
- `a_out = a_front + (1 − a_front) × a_back`

A red edge with straight RGB `(1, 0, 0)` and alpha 0.25 has a premultiplied red value of 0.25. Over opaque white, the linear result is red 1, green 0.75, blue 0.75 and alpha 1. Multiplying the red by alpha twice darkens the edge.

The [Blender compositor](https://docs.blender.org/manual/en/5.3/compositing/types/color/alpha_convert.html) works with premultiplied alpha. If a nonlinear color correction expects straight RGB, unpremultiply where alpha is safe, correct RGB and premultiply again before compositing. Avoid division by zero. [OpenEXR](https://openexr.com/en/latest/TechnicalIntroduction.html) can store additive light at pixels with zero alpha. Separate that emission if the next operation would discard it.

Filter and resize edges in premultiplied form to prevent color bleeding from transparent pixels. Export graphics for Film Kit's `layers` with straight alpha. An alpha channel alone does not identify the convention. Test over black, white and a contrasting color. Watch the edges as the graphic moves and fades.

## OpenEXR channels worth handing off

[OpenEXR](https://openexr.com/en/latest/TechnicalIntroduction.html) can indicate layers through channel names. A *multipart* file stores parts with separate headers. Verify that the reader understands the layout you send. Match the `displayWindow` for the image frame and the `dataWindow` for the stored pixel region. Different origins can offset a crop even at the same display resolution.

| Contents | What to preserve and what can go wrong |
|---|---|
| Combined and [light groups](lighting-rendering.md) | Test 16-bit HALF for color where its range is sufficient. Use 32-bit FLOAT when needed. Compare the group sum with Combined at the same processing stage. Check bright outliers, infinities and NaNs. |
| Cryptomatte and AOVs | Preserve channel names, IDs, coverage and [Cryptomatte metadata](https://github.com/Psyop/Cryptomatte). Keep float IDs at 32 bits with lossless compression such as ZIP. Extract mattes before scaling, filtering or grading. Test the apparently random ID colors with an object picker. |
| Depth and Mist | For physical distance, retain units and adequate precision, usually FLOAT. Check the meaning of an empty background and near or far limits. First-surface depth struggles with hair, glass and blurred edges. Use Mist for a distance gradient where appropriate. |
| Vector | The [Blender pass](https://docs.blender.org/manual/en/latest/render/layers/passes.html) holds two 2D vectors relative to neighboring frames. Test an object moving right to determine order, sign, units and time direction in the reader. Scale vector magnitudes when resolution changes. Apply motion blur only once. |

**Estimate the data.** One 1920 × 1080 frame with HALF RGBA and FLOAT Depth needs `1920 × 1080 × (4 × 2 + 4)` bytes of pixel data, about 23.7 MiB before compression. Allow separately for other channels, working copies and compositor memory. Measure real files on both light and heavy frames.

[Vector Blur](https://docs.blender.org/manual/en/5.3/compositing/types/filter/blur/vector_blur.html) has no information about hidden pixels or objects beyond the frame. For a hand moving quickly across a lamp, try separating layers or rendering with the correct camera exposure interval. If you need [multiple depth samples at one pixel](https://openexr.com/en/latest/InterpretingDeepPixels.html), consider *deep compositing* only after testing support in both applications and measuring memory use. An ordinary multilayer EXR does not automatically contain deep samples.

## Combining live action and 3D

1. Match frame numbers, dimensions, pixel aspect ratio and shutter. For a calibrated lens, use [Movie Distortion](https://docs.blender.org/manual/en/5.3/compositing/types/transform/movie_distortion.html) to undistort the plate or distort the 3D element according to your working space. Allow overscan to protect the corners.
2. Match camera motion, occlusion, focus, reflections and contact shadows. Composite elements in the same space. Inspect hair, glass and newly exposed areas as objects move.
3. For a light-based glow, derive it from linear highlights before tone mapping. Compare with and without glow and preserve the shape of the lamp core. Film Kit's PNG grade creates glow from display-ready highlights.
4. If you undistorted the plate, restore the distortion once. Match sharpness, chromatic aberration, vignette and grain to the reference footage at final resolution. Keep screen titles outside the lens effects unless the lettering belongs to an object in the scene.
5. On an SDR master, inspect fine colored detail after encoding. Film Kit uses H.264 with `yuv420p` pixel format and a BT.709 matrix. The [FFmpeg matrix setting](https://ffmpeg.org/ffmpeg-filters.html) is distinct from primaries, transfer curve and signal range. Check each field, including any missing tags.

### Inspect files without rewriting them

Substitute your own filenames. [`oiiotool`](https://openimageio.readthedocs.io/en/v3.2.1.1/oiiotool.html) is optional. Reading statistics requires pixel access. [`ffprobe`](https://ffmpeg.org/ffprobe-all.html) reads video metadata.

```sh
oiiotool -a --info -v --stats platform-0018.exr
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,pix_fmt,r_frame_rate,color_range,color_space,color_transfer,color_primaries \
  -of json platform.mp4
```

## Platform test and handoff

The platform lamp must change from yellow to white while the skylit side of a face stays the same. Try adjusting the light group, then try a material matte. Choose the light group if the road reflections and light falling on the face should also change. Choose the matte if only the paint on the housing changes. Check the moment the head occludes the lamp and compare the next shot.

- [ ] Deliver the shot ID, version, interval and handles, fps, resolution, pixel aspect ratio, channel list, alpha convention, color space and configuration. Include a viewing reference, checksum manifest and a list of effects already applied.
- [ ] The recipient can open the start, contact frame, end and adjoining shots in the right order. Edges hold against several backgrounds, skin stays consistent and lamp detail survives. Explain unusual values by channel.
- [ ] Play the encode on the target device. Check color shifts, raised blacks, banding, flicker, text sharpness, contact sounds and sync at both ends. Record the device and any checks still outstanding.
