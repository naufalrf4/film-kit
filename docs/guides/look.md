# Review the look of a Blender shot

Check that the action reads through the shot camera, materials respond convincingly to light and the scene reopens consistently. When comparing a single change, lock the lens, sensor, timing, focus, exposure, color profile and light positions. Check [asset sources and scale](assets.md) before adding detail.

Run the commands from the **film project root**. Blender scripts live under `.filmkit/modules/blender/tools/`. Choose fresh output names. On Windows, use `blender.exe` and `py -3` if needed. Use the same Blender version for comparisons.

## Start with the camera and silhouette

For practice, follow the [small CPU setup](budget.md) through the point where you save the dimensions and profile. Run this command to create a stone courtyard for the sample `platform` shot, local frames 0 through 74. For your own film, substitute a trusted scene, the correct shot ID and your object names. Keep the original intact.

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P .filmkit/modules/blender/tools/courtyard.py -- platform shots/platform/source.blend
```

Use one perspective or orthographic [camera](camera.md) per shot, the project dimensions and frame rate, and square pixels. `coverage` seals a standard camera move. For `move=custom`, finish the active camera's animation before calling `seal_camera`. Recheck any later changes to lens, motion or focus before production. Use the full frame without a render border. Check the main subject and its children through the entire move, including center crops. In this courtyard, the subject is named `Portal`.

```sh
blender -b --factory-startup --disable-autoexec -t 2 shots/platform/source.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/framing.py -- reviews/platform-framing-v1.json --subject Portal --crop 3:4 --crop 1:1 --margin .03 --frames 0 75
```

- `framing.py --frames FIRST STOP` excludes `STOP`. Omit the option to inspect the full Blender range. Repeat `--subject` for other objects. A margin of 0.03 reserves 3 percent at each edge for each ratio.
- `bounds` combines projected boxes in normalized coordinates from the top left. In `issues`, `depth` indicates a clipping plane problem, `missing` means geometry was unavailable and a ratio name identifies a safe-margin violation. Read `first`, `last` and `count`. With `--strict`, findings cause a failure after the report is written.
- The box includes supported geometry on the object and its descendants. Test collection instances separately. Inspect the composite for occlusion, transparency, render-only modifiers, lettering and areas obscured by the player's interface. Check that you can still recognize the subject at delivery size.

## Audit everything that could appear on camera

`inspect_scene.py` reads evaluated objects on the active View Layer. Start with selected samples for diagnosis. Here `--frames` takes **a list of individual frame numbers** in increasing order without duplicates. `--hero` gives a principal object higher priority. `--pair` checks for intersections between two named meshes.

```sh
blender -b --factory-startup --disable-autoexec -t 2 shots/platform/source.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/inspect_scene.py -- reviews/platform-probe-v1.json --hero Portal --pair Portal Pier --frames 0 37 74
```

Check each camera and layer combination you plan to use. For an alternate angle, make a copy with the target camera and layer active and write a separate report. The tool checks candidates whose bounds intersect the frame, including instances and objects without material slots. Occluded objects may still appear in the report. Inspect off-screen objects yourself when they contribute reflections, shadows or indirect light.

| Report section | What to inspect |
|---|---|
| `objects` | Follow `source`, instance name, `first`, `last` and `samples`. Compare `bounds_m` at first appearance with reference dimensions and `metres_per_unit`. `max_coverage` uses the projected box. `priority` combines area, frequency of appearance and the hero flag. Check small objects that matter to the story, too. |
| Meshes and slots | Inspect polygons after deformation and masking. Investigate empty slots assigned to faces, bad normals, degenerate faces, singular transforms and meshes missing from a layer. Visually check mirrored transforms, face orientation, seams, viewport/render differences and non-mesh shapes. |
| `materials` | Trace the active Cycles outputs, including node groups, World and layer material overrides. Disconnected textures do not affect the surface. Check shaders, patterns, image lists, dimensions and unpacked paths. Inspect World separately when a transparent background still provides reflections or light. |
| UVs and images | `missing_uv`, `collapsed_uv` and `nonfinite_uv` point to UVs used by polygons. Check seams with a checkerboard. `check_texel_density` only compares the image pixel count with estimated subject area. Inspect tiling, stretching and detail as the camera approaches. |
| `response` | Available Roughness, Metallic, IOR, Coat, Subsurface, Transmission and Normal values come from Principled. `linked` means a socket receives an input. Move a broad light from the front to the side. Watch highlight width, reflection color, glass thickness and fabric fibers. |

`issues` distinguishes `technical` from `visual` findings. Fix technical failures before submitting a Creator preview or Studio FX review. Inspect each visual finding on the reported frame. `check_world_mapping_in_motion` warns that world-space mapping on a moving object can make stains slide. Track a pattern against a seam or edge throughout the clip. The tool checks the node graph once per material name per process. For animated material parameters, inspect important frames in separate runs and check the rendered result.

For a deliberately plain surface, document the reason and include an example image. The `filmkit_texture_exception` text property on a material or World records the reason for a texture exception. The reviewer still decides whether the result works on screen.

### Check wardrobe openings

If a character uses a Mask modifier on a local body mesh, inspect openings such as collars or cuffs. This example requires a **separate character scene** with a matching mesh name and a region inside the full-resolution frame. The numbers after the mesh name give x, y, width and height in pixels from the top left.

```sh
blender -b --factory-startup --disable-autoexec -t 2 shots/platform/character-v1.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/inspect_scene.py -- reviews/platform-collar-v1.json --frames 18 19 20 --opening "Actor • Body" 334 440 100 188 --step 3
```

Make sure the body is visible and Mask is active in both the viewport and render. In `openings`, every ray that hits the body with Mask disabled is checked again with Mask active. `possible_wardrobe_gap` flags a view of the background or a surface farther back by more than `depth_m`, which defaults to 1 cm.

1. **Check coverage.** `--step 3` can miss a one-pixel gap. Run again with `--step 1` over the collar throughout the move, including frames on both sides of a finding. Choose a new report name. `unmasked_skin_hits` totals all frames. Inspect each entry in `frames_without_skin`. If the collar moves out of the test region, expand it on the same scene and document why. Keep the original problem area covered.
2. **Locate the source.** In `findings`, `pixel` represents the deepest gap or a view of the background. `source_polygon` and `hidden_vertices` identify the skin polygon and candidate vertices hidden by Mask at that pixel. `source_faces` lists every mapped polygon, its candidate vertices and sample count. The zero-based indices apply only to the original mesh version you inspected.
3. **Check mapping limits.** Mapping requires vertex group masks with *Smooth* disabled, an optional Armature modifier and unchanged polygon and vertex order. When mapping is uncertain, the pixel's source indices are `null`. Read `source_issue` and `unmapped_samples`. Inspect a crop and the modifier stack manually.
4. **Review before editing.** On a working copy, select the candidates in Edit Mode. Check group weights, the Mask threshold, *Invert* and the garment edge from the front and in profile. Avoid unmasking every candidate at once. Retest the whole move and inspect rendered frames for narrow gaps, hair, transparency and optical effects. To protect body vertices, set the object property `filmkit_protect` to the name of the vertex group that must stay visible. `protected_skin_masked` flags members removed by a group mask.

`--strict` writes the report and then fails if the subject or frame list is inconsistent, `frames_without_skin` contains any frames, total hits are zero, a possible gap appears or a technical error is present. If the actor intentionally enters or leaves the frame, run a supplementary probe limited to the visible range. Keep evidence of that limitation and state which frames were sampled. For a Creator preview or Studio FX submission, use a `.materials.json` report covering every frame of the shot with shaders matched to object names. Separate opening checks can accompany the visual review.

## Compare passes through the same camera

Use a lit scene. The first checkpoint records a clay baseline. Later checkpoints must match it. The `filmkit.qa` command requires FFmpeg and FFprobe.

```sh
blender -b --factory-startup --disable-autoexec -t 2 shots/platform/source.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/checkpoint.py -- platform clay reviews/platform-clay-v1 --save-copy
blender -b --factory-startup --disable-autoexec -t 2 shots/platform/source.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/checkpoint.py -- platform wire reviews/platform-wire-v1 --match reviews/platform-clay-v1
python -m filmkit.qa reviews/platform-wire-v1 --match reviews/platform-clay-v1 --frame 37 --sheet reviews/platform-grid-v1.png
```

1. `clay` temporarily replaces materials with gray. Check proportions, negative space and contacts. `wire` shows Cycles triangulation. Inspect the original edge flow in Edit Mode. A [material override](https://docs.blender.org/manual/en/5.0/render/layers/override.html) can hide transparency or displacement. Recheck the silhouette with the original materials.
2. For `material`, `wear`, `surfaces`, `scatter`, `sky` and `lighting`, prepare the change in a scene copy before taking the checkpoint. The stage name only records the purpose of the check. Test color and roughness, wear, surroundings, vegetation distribution, sky and lighting in stages.
3. `--match` compares camera transforms, projection, lens, sensor, clipping planes and focus on every whole frame, along with target dimensions, frame rate and range. With depth of field enabled, it also checks aperture and either manual distance or focus object or bone position. Make a new clay baseline for an intentional camera change. This match leaves exposure, subframe motion and subject sharpness to the reviewer.
4. Each stage writes PNGs at the start, middle and end at 25 percent of each dimension with up to eight samples. The compositor, sequencer and render border are disabled. `review.json` is written last. Without it, treat the result as incomplete. `--save-copy` saves `source.blend` before material replacement. Retain external assets separately.
5. `--sheet` compares clay with one to seven distinct stages. Select a sampled frame from `review.json`. Add `--moving` if you expect motion. The tool checks all sampled PNGs. Exit code 1 calls for review of warnings such as an excessively dark image or repeated thumbnails. Watch the [actual clip](review.md) at playback speed.

## Choose texture mapping and detail

In your Blender script, add the project root to the import path so `filmkit` can find modules in `.filmkit`. Run this example in Blender from the project root. Replace `folder` with the path to a verified texture package in the [catalog](assets.md).

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from filmkit.catalog import pbr_maps
from modules.blender.materials.surface import pbr

folder = Path("../asset-catalog/asset-ID")
concrete = pbr("Concrete", pbr_maps(folder), scale=0.25)
```

- `pbr` packs Base Color, Roughness, Metallic and either Height or Normal maps. A [tangent-space normal map](https://docs.blender.org/manual/en/5.2/render/shader_nodes/displacement/normal_map.html) needs matching render UVs. Use OpenGL normals. All inputs except Base Color use Non-Color data. Without a normal map, choose `uv=True` for UV mapping or use object-space box projection on a rigid mesh with scale applied.
- If one UV unit represents one meter and a map covers 4 × 4 meters, `scale=0.25` gives one repeat every four meters. `height_m` controls bump. Use geometry for details that affect the silhouette. Check [material response](../../knowledge/disciplines/shading.md) under grazing light and in the target viewing conditions.
- In `modules.blender.materials.surface`, apply `wet(road, amount=0.6)` once to a static [Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html) material. A value of zero keeps the dry state. Compare puddles and reflections from a low angle. In close-up, make puddles follow the surface contours.
- Try `stone("Kerb", (0.18, 0.15, 0.12))`, `bronze("Statue", patina=0.28)`, `wood("Timber", axis="Z")` and `painted("Trim", (0.23, 0.34, 0.28))` with linear colors. Apply scale to rigid meshes. For deforming fabric, `modules.blender.materials.fabric.cloth` follows the UVs. Watch the weave in folds as the character moves.

### Blend eyelashes, brows and hair roots

On a local copy, temporarily hide the strands and compare skin, textured hair cards and strands separately. A dark line that remains without strands usually warrants a closer look at the texture or card boundary. If it returns with the strands, check the distance between roots and skin and the grouping of guides before adding density.

For a mesh with one Principled material already receiving alpha, use `feather_alpha(card, weights)` from `modules.blender.materials.surface`. Supply one weight per base mesh vertex. A value of 1 preserves the original alpha and 0 removes the card's contribution. For example, select the eyelash card on your working copy and paint the `Lashes` vertex group. Lower weights can reduce contrast along the lower lid.

```python
import bpy
from modules.blender.materials.surface import feather_alpha

card = bpy.context.active_object
group = card.vertex_groups["Lashes"].index
weights = [
    next((g.weight for g in v.groups if g.group == group), 1.0)
    for v in card.data.vertices
]
feather_alpha(card, weights)
```

The helper stores a point-domain [geometry attribute](https://docs.blender.org/manual/en/latest/render/shader_nodes/input/attribute.html) and multiplies it by the [original alpha](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html). Start in Object Mode with a mesh and material unique to the object. The helper rejects shared data, library links, duplicate applications and out-of-range weights. Confirm that modifiers preserve the attribute. Compare a full blink, a sideways glance and a head turn under backlighting. Look for transparent gaps, detached strands and flicker from denoising. Evaluate shape detail separately from albedo.

### Instances and distant objects

`modules.blender.crowds.cast.place_lod(detail, proxy, route, radius=1.8, threshold_px=64, first=0, stop=75)` chooses one collection for the entire shot. The route contains `(frame, x, y, z, yaw)` rows, with forward along +Y and angles in degrees. One point suffices for a static object. The local radius before scaling should enclose every pose. Match the pivot, silhouette and shadows of both versions.

Read `lod_tier`, `lod_reason` and `lod_max_px`. The helper chooses the proxy when the maximum projected size across all whole frames stays below the threshold. Unsupported projections or bounds near the camera retain full detail without a maximum size. Measure again after changes to camera, resolution, pose or route. Use `place` with full detail when reflections dominate or the subject moves rapidly between frames. This collection proxy serves a different purpose from the edit preview `proxy` in `film.json`.

### Environment and atmosphere

| Module under `modules.blender` | Use and checks |
|---|---|
| `architecture.facade` | `windows(buildings, 17, observer=(x, y, 1.7), night=False)` simplifies rear faces and facades from 225 m onward. It skips footprints with no points inside the default 360 m radius. Keep the observer fixed per shot. `skyline((x, y))` adds two rows of towers to the south. Distinguish artistic estimates from [location data](city.md). |
| `architecture.roof` | Use a roof with scale applied and no old materials. Add `materials.surface.roof_tiles("Roof")`, then run `tile_uv(roof)` and `seam_caps(roof, mat, radius=0.09)`. Check render UVs, the default 26.7 cm rib spacing, 34 cm rows, seams, columns piercing the roof and moiré. |
| `environment.grove` | `grove([(x, y, height)], seed=17, detail=True, wind=0.012)` places tree variants at ground level Z = 0. Instances of a variant share motion. Check repetition and intersections. Use `hedge(start, end, flowers=True)` or `grass_patch(center, size, density=25)` only where visible. |
| `vfx.water` | Set the scene range before `ripples("Water", fps=24)` or `fountain((x, y), radius=16, z=0.4, count=96, fps=24)`. Match the frame rate. Animated normals drive the surface. Point-cloud droplets follow parabolic paths. Point motion blur is disabled to avoid streaks as the cycle resets. `light=0` turns off the water light. For close interactions, test a baked simulation. |
| `environment.environment` | Choose `exterior` for daylight, `dusk(hdri=path, rotation=2.5)` for dusk with rotation in radians, or `golden_hour(elevation=14, azimuth=34, softness=1.05)` with angles in degrees and azimuth clockwise from +Y. Keep one sun and sky rig and rebuild it when the direction changes. Limit the extent of `haze(center, size, density=0.00038)` and `cloud_bank(center, size, cover=0.48)`. Measure noise and render time over a short move. |

## Prepare scene evidence and test recovery

Bake simulations and record solver settings, version, seed, range including pre-roll, collider inputs and result files. `filmkit.simulation.seal` records an existing solution. It neither runs the solver nor bundles external caches. Link the report through the shot's `simulation` field. In a fresh process, inspect the start, middle and end in random order. Changes to the [simulation cache or inputs](../../knowledge/technical/simulation.md) require another check. Match the timing to the latest animation and dialogue.

Make libraries local, pack textures and save a versioned source. `portable.py` creates a new copy and removes some original path information. `preflight.py` checks the camera, sequencer strips, sounds, text blocks, File Output nodes, linked textures, libraries and external paths. Production packaging also checks applicable camera, face, simulation and color records. Check drivers, add-ons and caches for portability yourself. Reopen the copy without relying on the source directory.

The example puts the portable version in `reviews/v1/platform/` to keep working files out of the submission. The [render guide](farm.md) uses the same procedure. Create the copy only once per version.

```sh
blender -b --factory-startup --disable-autoexec -t 2 shots/platform/source.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/portable.py -- reviews/v1/platform/portable.blend
blender -b --factory-startup --disable-autoexec -t 2 reviews/v1/platform/portable.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/preflight.py
blender -b --factory-startup --disable-autoexec -t 2 reviews/v1/platform/portable.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/inspect_scene.py -- reviews/v1/platform/platform.materials.json --hero Portal --strict
blender -b --factory-startup --disable-autoexec -t 2 reviews/v1/platform/portable.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/still.py -- platform 37 renders/previews/platform-037-v1.png
```

`still.py` uses the project profile and shot settings. Check the cost before running it. If Blender stops unexpectedly, inspect active processes and preserve copies of any remaining files. Try [Recover Auto Save or a numbered backup](https://docs.blender.org/manual/en/latest/troubleshooting/recover.html). Recover Last Session uses the copy written on a normal exit. Save recovered work under a fresh name, match dependencies and camera, and repeat the checks. Also look for the checkpoint's `source.blend` and [archived copies](../workflow/archive.md).

- [ ] Keep one portable Blend file and one `.materials.json` from that file. Include a [face report](face.md) for each speaking role. Without `--frames`, the audit covers every Blender frame. For this example, confirm the hash, `first=0`, `last=74`, `frames=75`, dimensions, frame rate, square pixels and a populated object list. Resolve all technical failures.
- [ ] Review visual findings with delivery-resolution crops and moving clips. Check contacts, wardrobe openings, flicker, reflections of off-screen objects and cuts between shots. Watch motion in playback even if a still looks clean.
- [ ] Log findings in `story/notes.md` and follow the [workflow for your mode](../workflow/modes.md). In Creator, submit the preview with `--scenes reviews/v1` and one subfolder per Blender shot ID. In Studio, submit shot evidence at `fx/platform`. Quick is for practice. Keep previous versions for comparison.
