# Plan the camera for each shot

Use `shots[].camera.purpose` to describe what the audience should see at the start of the shot, the change the camera follows and what must stay hidden until the cut. For example, keep the ticket out of frame until Rani finishes turning. Watch at playback speed to see when attention shifts.

## Choose a position and lens

| Intent | Starting point | Check through the camera |
|---|---|---|
| Establish the location | Extreme wide or wide, 24–35 mm | Direction of travel, a scale reference and layers of depth |
| Show two gestures | Eye-level two-shot, 35–50 mm | Both silhouettes, hands and the door's position |
| Hear a reply | Over-the-shoulder medium close-up, 50–85 mm | The near shoulder frames the other actor without hiding their eyes |
| Catch a subtle reaction | Three-quarter close-up, 65–100 mm | Near eye, looking room, [expression and lips](face.md) |
| Follow a walk or show a point of view | Character eye height or a parallel tracking move | Height, eyeline, the object of attention and camera shake |
| Explain a route | Static high angle or overhead | Direction of travel when you cut back to ground level |
| Emphasize height | Low or ground-level angle with a scale reference | Ground clearance, facial proportions and silhouette |
| Reveal a clue | Insert or detail of a hand and object | Size on a phone, focus, the direction the hand enters and reflections |

Treat these lens ranges as creative starting points. Set perspective by choosing the camera position. With the same sensor and subject size on screen, a longer lens requires more distance. Measure the room behind the camera. For a small detail, check focus distance and its final size in pixels. Tilt the horizon with `roll` when the shift in balance serves the story.

## Build a camera from film.json

Work from the film project root. Set the `camera` object on the chosen Blender shot in `film.json`. This example replaces the camera plan for `platform`.

```json
{"size":"medium-close","angle":"eye","azimuth":28,"move":"push","lens_mm":65,"span_m":0.76,"purpose":"Push in on Rani once she recognizes the voice."}
```

Choose the shot size you need. The default opening frame heights in meters are `extreme-wide` 12, `wide` 4, `full` 2.1, `medium` 1.15, `medium-close` 0.72, `close` 0.43, `detail` 0.16 and `insert` 0.26. Set `span_m` to override the height on the plane perpendicular to the optical axis at the target distance.

- `angle` selects the elevation relative to the target. Choose `ground` −28°, `low` −13°, `eye` 0°, `high` 28° or `overhead` 90°. Check the actual camera height above the floor.
- At `azimuth` 0°, the camera sits on −Y looking toward +Y. For an actor facing −Y, try ±30° for a gentle three-quarter view, ±90° for profile and 180° for a rear view. Directly overhead, azimuth and roll together determine which way is up in the image.
- `move` accepts `static`, `push` (18% closer), `pull` (22% farther), `arc-left` or `arc-right` (24° around the target), `follow` or `custom`. Automatic moves other than `static` require at least two frames.

In the scene-building script, prepare animation and the focus object first. This snippet adds the active camera to the scene under construction. `read` loads the project's split configuration files. Shot ranges use local frame numbers and exclude the end frame.

```python
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path.cwd()))
import filmkit
from filmkit.plan import read
from modules.blender.cameras.camera import coverage

spec = read(Path.cwd())
shot = next(s for s in spec["shots"] if s["id"] == "platform")
scene = bpy.context.scene
render = scene.render
render.resolution_x, render.resolution_y = spec["width"], spec["height"]
render.pixel_aspect_x = render.pixel_aspect_y = 1
render.fps, render.fps_base = spec["fps"], 1
scene.frame_start, scene.frame_end = shot["in"], shot["out"] - 1
camera = coverage(shot, (0, 0, 1.49), focus=scene.objects.get("EyeTarget"), f_stop=4)
scene.frame_set(shot["in"])
```

Without `EyeTarget`, the focus distance follows the aim point. `f_stop` enables depth of field. To rack focus from Rani's eyes to the ticket, animate a separate focus object before building the camera. For `follow`, replace the fixed point with a function such as `lambda frame: targets[frame]` that returns world-space XYZ coordinates for every frame. Smooth the path first. Camera orientation follows the initial setup, so check the eyeline again as the character turns.

## Build a custom move

For a pan, tilt, crane move or lens change, set `"move":"custom"` in the manifest. Use your own camera, `dolly` for a straight path with a fixed aim point, or `rail` for a quadratic Bézier curve. `rail` takes `aim_end` and `lens_end` independently. Choose `ease=0` for linear time or `ease=1` for an ease-in and ease-out. Check speed along the curve and clearance from walls yourself.

This alternative replaces the `coverage` call above. Use `size="full"`, `angle="eye"`, `lens_mm=50`, `move="custom"` and a suitable shot purpose. Remove `azimuth`, `roll` and `span_m` from the previous example or set them to match the new camera. The middle point controls the curve.

```python
from modules.blender.cameras.camera import rail, seal_camera

aim = (0, 0, 1.45)
camera = rail(
    (0, -4, 1.45), (2, -5, 2.25), (3, -3, 1.65), aim,
    shot["in"], shot["out"], lens=50, lens_end=60, f_stop=4,
)
seal_camera(shot, camera, aim=aim)
```

Call `seal_camera` once from the camera-building script after finishing all keyframes. It checks the active camera, opening lens, overhead angle and any declared azimuth and roll. If you set `span_m`, pass the opening `aim` so the function can measure the frame height. Judge the subject's size and the effect of the viewpoint from the image.

`coverage` seals the camera automatically. Production packaging and the worker check camera settings and the evaluated path at every whole frame, including transform, sensor, lens, shift, clipping planes and active focus. They also check shot ID, range, frame rate and resolution. Use one perspective or orthographic camera per shot. If the settings or path change, rebuild the camera and repeat the checks. Older projects outside strict mode can still use a parameter-only stamp. Register the Blend file, script and target data in the shot's `inputs` or in `shared`.

## Check composition and continuity

Save the scene under a new name. Pack textures and make linked libraries local. If preflight still finds weak references such as Blender's default brush library, create a [self-contained copy](farm.md) with `.filmkit/modules/blender/tools/portable.py` and check again.

This example checks `Rani` and its geometric descendants on frames 0 through 74 without rendering. Substitute your shot's names, range and paths. Choose an unused JSON output path.

```sh
blender -b --factory-startup --disable-autoexec shots/platform/layout-v1.blend -t 2 --python-exit-code 1 -P .filmkit/modules/blender/tools/framing.py -- reviews/platform-framing-v1.json --subject Rani --crop 3:4 --crop 1:1 --margin 0.03 --frames 0 75 --strict
```

[Follow the review process for your mode](../workflow/modes.md). In Creator, show this angle in the proxy and check `python -m filmkit.gates status preview`. In Studio, submit camera evidence for each shot and check `python -m filmkit.gates status layout/platform`. In Quick, keep the report as a reference for the exercise.

- Repeat `--subject` for additional subjects. Choose actual geometry or its parent. A collection instance represented by an empty without mesh descendants provides no measurable bounds for this tool. With `--strict`, the tool writes the report before returning failure on findings.
- `bounds` combines projected bounding boxes using the top left as the origin. Read `first`, `last` and `count` under `issues`. A `native` or aspect-ratio label means the subject crossed the 3% margin used here at the edges. `depth` indicates clipping. `missing` means there was no measurable geometry.
- Aspect-ratio crops are always centered. Check the [final composite](review.md) for offset crops, graphics, transparency, occlusion and areas covered by the target app's interface. In a facial close-up, the body's full bounds may deliberately extend outside the frame. Record which features matter and inspect the image.
- Lock the camera path with the `clay` stage of `.filmkit/modules/blender/tools/checkpoint.py`. When comparing [materials and lighting](look.md), point `--match` to the clay directory. The tool renders up to three previews and records the camera at every whole frame. Review the extremes of the move and a moving clip as well.
- Compare the end of shot A with the beginning of B. Check the 180° line of action, screen direction, eyelines, hand position, focus and light direction. If the angles look too similar, change shot size or try moving around 30°. Show an axis crossing in motion or use a neutral shot. Log deliberate choices in `story/notes.md` and follow the [motion review](motion.md).
