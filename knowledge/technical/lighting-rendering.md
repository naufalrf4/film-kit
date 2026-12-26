# Lighting, render quality and scheduling

Direct attention to the action, preserve the direction of light across camera angles and spend render time on defects people can actually see. Bring a pair of frames with one controlled change, a moving excerpt and timings from newly rendered frames.

## Shape the face and the space

Choose a source that makes sense in the location. Set the camera, then place a gray reference and a glossy surface at the actor's mark. Lock the lens, pose, exposure, viewing transform and time of day. Switch on one source at a time. The [ARRI Lighting Handbook](https://www.arri.com/resource/blob/83996/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf#page=13) introduces the roles lights can play.

| Lighting choice | How to set it and what to check |
|---|---|
| Key | Choose a direction that reveals texture and form. Watch the shadows of the nose, chin and hands. A source that looks larger from the subject's position usually gives softer shadow edges. |
| Fill | Add broad light until you can read the shadow side. Stop before the cheek loses its shape. Watch for a second shadow with no plausible source. |
| Bounce | Use a wall, cloth or the ground to return light and environmental color to the dark side. Disable the reflecting surface in a test version to trace an odd cast under the chin. |
| [Negative fill](https://theasc.com/post/shot-craft/remote-location-lighting-with-jon-joffin-asc/) | Place an absorbent surface outside the frame to reduce ambient light. Move it until the shadow side separates from the background. Look for the black flag reflected in glass and eyes. |
| Practical | Show a light source in frame, such as a carriage lamp. Match any supporting light to its direction, size and color. Check for double reflections and watch a hand pass through the light. |
| Separation and background | Try a difference in brightness or color before adding a rim light. Check the silhouette at delivery size. Avoid drawing a glowing line around the entire hairline. |

**Measure contrast consistently.** Place two identical gray patches at the angles of the cheeks. Record their linear luminance with all sources on. For positive values, the difference in stops is `log2(lit side / shadow side)`. Values of 0.36 and 0.09 differ by two stops. This compares the final illumination on both sides, including bounce. Neither the ratio of lamp power settings nor PNG pixel values after AgX can give you that measurement.

**Preserve continuity.** Save the lighting plan with source positions and sizes, sun elevation and azimuth, north, HDR panorama rotation, exposure, white balance and a skin reference. When moving to the reverse angle, follow the sources in physical space. A single light can change sides on screen. Compare the last and first frames across a cut with the actors in comparable poses.

- **Day.** Match the sun disk, shadow direction, sky brightness and reflections. If the panorama already contains a strong sun, test without an additional Sun light. Cloud cover broadens the part of the sky illuminating the subject.
- **Dusk and night.** Separate residual skylight from pools of artificial light. Retain important shadow detail. Test skin under warm lamps and the reflection of the sky in a wet road. Darkening an entire daytime image often leaves implausible shadows and sky.
- **Fog.** Light attenuates along the path, while scattering redirects some light toward the camera. In a homogeneous medium, direct transmittance follows `T = exp(−σₜ × d)`. Use compatible units for extinction coefficient and distance. Limit the volume to the area you need. Compare near, middle and distant silhouettes, then check the volume boundaries during a push-in. See [light transport in media](https://www.pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer).

## Choose the right Cycles control

[Light linking](https://docs.blender.org/manual/en/5.3/render/lights/light_linking.html) determines which objects receive a light's contribution. *Shadow linking* controls which objects block it. Use dedicated collections. Check shadows, reflections and indirect bounce for consistency. A special treatment for a face can look wrong when a hand passes in front of it. Shadow restrictions can also require extra rays.

[Light groups and render passes](https://docs.blender.org/manual/en/latest/render/layers/passes.html) save separate contributions from a render. Group sources according to likely revisions, such as sky, canopy lights and carriage lamps. To check reconstruction, include every source, including the environment, and sum the RGB contributions in linear space. Compare with Combined before denoising and effects. Adding the groups on top of Combined would count the light twice.

| Likely revision | Channels to prepare | Test before a long render |
|---|---|---|
| Lamp color | Combined and light groups | Change one group and inspect reflections and transparent objects. Moving the source or changing shadow softness requires a rerender. |
| Jacket or carriage mask | Object or material Cryptomatte | Select by name in the receiving application. Test overlap, hair, glass, motion blur and shallow focus. |
| Distance-based haze or fast motion | Depth, Mist or Vector as appropriate | Depth gives distance to visible surfaces. Mist gives a distance gradient. Vector stores screen motion toward neighboring frames and is disabled when render motion blur is on. |
| Wet areas on a surface | A shader AOV, an additional output variable | Store a single value for wetness. Check it against the puddles before changing color. The AOV cannot recompute reflections. |

**Film Kit limits.** The packaged Cycles workflow saves 16-bit PNGs. Use the [single-frame OpenEXR test](../../docs/guides/budget.md) to give the compositor a sample. `filmkit.passes` uses the CPU, writes 32-bit floats with [lossless ZIP compression](https://openexr.com/en/latest/TechnicalIntroduction.html) and preserves the scene's motion blur setting. Check Combined with alpha, Depth, Normal, both Cryptomatte sets and Vector when render blur is off. Match the SHA-256 and color settings in `receipt.json`. A `verified` result establishes that the channels and data were readable. Run [selection, edge and color tests](compositing-color.md) in the receiving application. Agree on a separate export and verification process for a full EXR sequence before approving production.

## Separate render noise from scene defects

*Path tracing* estimates the light reaching a pixel by sampling paths from the camera. Light bouncing off a wall, passing through glass or interacting with smoke contributes to global illumination (GI). Ambient occlusion (AO) estimates occlusion from nearby surfaces. Adding AO over GI can darken a joint twice. See [the path tracing model](https://www.pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/Path_Tracing).

For `N` independent random samples with fixed, finite variance, standard error falls in proportion to `1/√N`. Halving that error takes roughly four times as many samples. The [chapter on Monte Carlo integration](https://www.pbr-book.org/4ed/Monte_Carlo_Integration/Monte_Carlo_Basics) explains the assumptions. The time Cycles actually takes also depends on its sample pattern and adaptive stopping.

**Samples and bounces solve different problems.** More sampled paths can reduce random speckles. A low limit on interactions per path can leave interiors dark or hide a second layer of glass even at high sample counts. Test a crop near a window. Hold sampling steady, increase the transmission and total bounce limits as needed and compare the brightness behind two panes. Revert the change if the image holds steady while time increases.

[Multiple importance sampling](https://www.pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/A_Better_Path_Tracer) weights different ways of finding light contributions. Sampling a small light directly can help on diffuse surfaces. Sampling the material's reflection direction can help on very glossy ones. [Russian roulette](https://www.pbr-book.org/4ed/Monte_Carlo_Integration/Improving_Efficiency) randomly terminates low-contribution paths and reweights the survivors. Correct weighting preserves the expected result, though variance per sample can rise. Compare quality at equal time budgets.

1. Choose a short sequence with hair, small lights, glass or moving fog. Keep the raw and denoised images at output pixel scale. Compare several frames with the same settings.
2. For bright outliers, isolate reflections, emitters and paths through glass. Check for overlapping surfaces, bad normals, incorrect texture scale or tiny sources. Clamping can cut legitimate highlights. Compare against a reference before using it.
3. Change one [adaptive sampling](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/sampling.html) setting. Among positive thresholds, a lower value requests a cleaner result. Zero asks Cycles to choose automatically. If difficult pixels already hit the sample cap, raise the cap on the next test. If speckles stay in place when the seed changes, inspect materials and geometric patterns.
4. Compare denoising with and without albedo and normal inputs where available. Watch lettering, rain glints and hair at playback speed. [Open Image Denoise](https://www.openimagedenoise.org/documentation.html) documents limits on temporal stability. Detail that disappears and returns can distract more than fine noise.

## Measure work on each machine

A [bounding volume hierarchy (BVH)](https://www.pbr-book.org/4ed/Primitives_and_Intersection_Acceleration/Bounding_Volume_Hierarchies) groups geometry in nested bounds so a ray that misses a box can skip the entire branch. Deforming geometry can increase update costs. [Persistent Data](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/performance.html) retains data in memory between renders. Compare the first frame with later frames and log peak memory.

**Film Kit settings.** Test CPU, CUDA or OptiX on available hardware. CUDA and OptiX are two Cycles backends for NVIDIA GPUs. The kit's `OPTIX` profile filters device names for RTX. When a device is selected explicitly, Open Image Denoise defaults to on and can be disabled with `denoise`. The `color` profile sets the view. The AgX fallback for an explicit device applies only when that profile is absent. Production requires an approved profile. Set device, seed and `persistent` in `config/render.json`. If no device is specified, inspect the scene settings. Only `samples` and `threshold` can vary by shot. The [Cycles GPU documentation](https://docs.blender.org/manual/en/5.3/render/cycles/gpu_rendering.html) explains how spilling into system RAM when VRAM fills up can slow a render.

- Benchmark one process per GPU with matching Blender version, frames, settings and inputs. Include light, typical and heavy sections. Log load time, active seconds per new frame, wall time, bytes per frame and peak VRAM and RAM. If memory is tight, test smaller textures on distant assets or instances for repeated objects. Compare reflections and detail before accepting the savings.
- Estimate remaining work by difficulty. Multiply the number of unverified frames in each class by that class's seconds per frame. Add preparation, transfer, startup for each batch and final checks. For parallel jobs, completion time follows the longest path plus shared stages. Count each rented machine's billable time separately.
- Split the render only once every [baked simulation frame](simulation.md) can load independently. Assign one writer per range. Match Blender versions on the packaging machine and workers. Confirm owner authorization, transfer rights, quota and cost limits before sending anything. Keep quality settings fixed unless a change is approved.

**Scheduling example.** Suppose two machines take 2 and 4 seconds per frame. For 72 comparable frames, ranges `[0,48)` and `[48,72)` take 96 active seconds each. The first machine alone would take 144 seconds. If adding a worker puts another 50 seconds on the longest path, the total reaches 146 seconds. Local rendering wins in this example.

**Channel storage.** Estimate raw pixel data as width × height × channel count × bytes per value. At 1920 × 1080 × 28 × 4, that's about 221.5 MiB per frame before compression. The calculation excludes metadata and cannot predict ZIP size or peak VRAM. Measure actual files on light and heavy frames. Leave room for temporary files, downloads and composites.

**After an interruption.** Confirm the previous process has stopped. Match the package ID, Creator preview or Studio FX approval, version and profile. Check the PNG and SHA-256 pairs. Rerun the same range to fill missing or corrupt frames. A run made entirely of reused frames gives no fresh rendering speed measurement. A checksum confirms a byte match with the record. Inspect the picture and joins between workers separately. Follow the [production, transfer permission and frame verification procedure](../../docs/guides/farm.md) before assembly.

## A platform after the rain

We want to see the passenger's eyes first, then a train shadow sweeping across the face. Test skylight alone, add the canopy lights and place an absorbent flag on the outer side of the platform. Add fog last. If a road highlight steals attention, try changing the reflection angle and roughness before darkening the image. Inspect the frames before, during and after the shadow crosses the eyes.

- [ ] The gaze, planes of the face and moving shadow read at delivery size. Source positions, skin and reflections match across the cut.
- [ ] Full-resolution crops and motion clips show no distracting flicker, denoising smears or visible fog boundaries. The receiving application can read each additional pass.
- [ ] Record peak memory, storage, time budget and the reason for the shot's chosen profile. Inspect the joins between machines.
- [ ] Verify every frame in range. Keep measured results, estimates and untested assumptions distinct in the report.

For a studio example of directing light in a volume, see [the industry reading list](../references/industry.md).
