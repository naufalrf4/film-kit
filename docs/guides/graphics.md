# Create standalone 2D graphics and titles over 3D footage

Set `design.mode` to `base` to fill a shot with graphics. Choose `overlay` to place transparent graphics over a Blender image or a PNG sequence (plate). Both follow the edit in `film.json`. For movement and reading time, see [Motion design](../../knowledge/disciplines/motion-design.md).

## Try the compass exercise without Blender

Put Python 3.11 or later, `rsvg-convert` with PNG and SVG output, `fc-match`, FFmpeg with `qtrle`, `libx264` and `drawtext`, and FFprobe on `PATH`. The Python module uses the standard library. The examples need Liberation Sans and Liberation Serif, including Serif Bold. On Windows, use `py -3` if `python` is unavailable. With WSL, run every step inside WSL with the tools and fonts installed there.

Start in the Film Kit source directory. Choose unused directory and output names.

```sh
python -m filmkit doctor --graphics
python -m filmkit new --motion --study ../compass-study
cd ../compass-study
python -m filmkit brief --human
python -m filmkit.graphics
```

The exercise contains a 60-frame shot, `utara`, and a 72-frame shot, `indeks`. Together they run 5.5 seconds at 24 fps and 540 × 960. Inspect `findings` for both shots before continuing.

```sh
python -m filmkit.graphics --shot utara --render
python -m filmkit preview renders/previews/compass-v1.mp4
```

`--render` saves a silent graphics clip and prints the path in `clip`. `preview` creates any missing clips, assembles the edit with audio if present and marks the 540-pixel-wide video ANIMATIC. Watch the entire video. The 360° counter should stop before all four bars reach their final lengths.

| Exercise file | What to edit |
|---|---|
| `film.json` | Running order, `in`, `out`, `beat`, `story.reveal` and the `design` choice for each shot |
| `config/visual.json` | `fps`, `width` and `height`. Avoid duplicating these keys in `film.json`. |
| `config/design.json` | Shared color, gradient and font family tokens |
| `graphics/kinetic.json` and `graphics/chart.json` | Components, positions, animation and aspect-ratio adjustments |
| `graphics/steps.json` | Values, labels and units for the angle comparison |

To read `edits/short.json`, run `python -m filmkit.graphics --cut short --shot utara`. Older versions in `cuts/` still work if their names are unique. All relative paths start at the film project root.

## Create a standalone title

In a copy of the exercise, use the following object as one entry in `shots`. Keep the rest of the film configuration.

```json
{
  "id": "opening", "in": 0, "out": 48,
  "beat": "The question appears before the compass.",
  "story": {"reveal": 5},
  "design": {"mode": "base", "file": "graphics/title.json"}
}
```

Save the following design in `graphics/title.json`. A `base` design requires an opaque `background`. Leave `plate`, `inputs`, `render`, `crop`, `camera`, `speech`, `expressions`, `simulation` and `proxy` off **this shot**.

```json
{
  "version": 1, "background": "#102E2F", "safe": ["6%", "6%", "6%", "12%"],
  "nodes": [
    {"id":"question", "type":"kinetic", "x":"50%", "y":"50%", "anchor":"middle",
     "text":"Where is north?", "font":"Liberation Sans", "size":98, "fill":"#F3EBD5",
     "unit":"word", "in":{"mark":"reveal"}, "duration":7, "stagger":3, "rise":36},
    {"id":"line", "type":"path", "x":"50%", "y":"55%", "stroke":"#E9BA80",
     "points":[[-240,0],[240,0]], "width":6, "trim":{"keys":[[5,0],[18,1,"out"]]}}
  ]
}
```

Run `python -m filmkit.graphics --shot opening`. All three words should be fully visible by frame 18. The last frame is 47.

## Add a title over a Blender shot or plate

1. Keep the Blender `inputs` or `plate` on the shot. Add `"design":{"mode":"overlay","file":"graphics/label.json"}`. This example fits a 72-frame 4:5 compass shot with room above the object.
2. Save `graphics/label.json` without a `background`. Set `against` to a representative color from directly behind the text. Only the contrast audit uses this value.

```json
{
  "version": 1, "against": "#0E262B",
  "nodes": [
    {"id":"brand", "type":"kinetic", "text":"MERIDIAN", "x":"50%", "y":"18%",
     "anchor":"middle", "font":"Liberation Serif", "size":136, "tracking":10,
     "fill":"#F3EBD5", "unit":"letter", "in":3, "duration":10, "stagger":1, "rise":27}
  ]
}
```

3. In a project with a shot named `compass`, run `python -m filmkit.graphics --shot compass --render` followed by `python -m filmkit preview renders/previews/label-v1.mp4`. Replace the ID with your shot's ID. Use a `proxy` that matches the Blender camera or a verified plate to judge contrast. Without either one, the preview uses a text card.
4. Check the result after cropping, grading and `layers`. The compositor places the overlay on top under the reserved ID `filmkit-design`. Leave that ID for the engine. All shots need identical output dimensions. If the title passes behind an object, prepare a matte or a separate composite. The overlay has no access to camera depth.

The complete `examples/motion/meridian.json` lives in the kit source. Copy that design and `examples/motion/tokens.json` to fresh names in your film's `graphics/` folder. Update `tokens` in the design copy, for example `"tokens":"graphics/meridian-tokens.json"`. Check the dimension labels against the [actual model](forma.md). The `--motion` exercise copies only the standalone examples.

## Design format v1

- With `"tokens":"config/design.json"`, reference `{"paper":"#F3EBD5"}` as `"$paper"`. With `"data":"graphics/content.json"`, reference `{"title":"North"}` as `"@title"`. Each reference replaces a complete value. For literal prefixes, use `$$` or `@@`.
- `nodes` are ordered back to front. Give each component a unique `id` starting with a lowercase letter and continuing with lowercase letters, digits or hyphens. The origin is at the top left. For text, `y` marks the baseline.
- The short side after cropping measures 1,000 design units. `x,y,w,h` also accept percentages of screen width or height, including inside groups. `safe` sets the left, top, right and bottom inspection margins, each defaulting to 5%. Position and wrap text yourself.
- `"layouts":{"16:9":{"question":{"x":"28%","size":84}}}` overrides properties by ID for an exact output ratio. Use the ratio in lowest terms. Preserve `id`, `type` and `children`. Check the layout again after cropping.
- Use `scale`, `rotate` in degrees, `opacity` from 0 to 1, `blur`, `"clip":[0,0,300,200]` or `"matte":{"d":"M0 0H300V200H0Z","feather":6,"opacity":1}`. Masks use local coordinates. For parallax, animate the **design's** `camera` as a pair of numbers. Each node's position is offset by subtracting camera displacement times `depth`, which defaults to zero.
- `fill` and `stroke` accept `#rrggbb` or a gradient such as `{"colors":["#BA733F","#F8D49C"],"angle":12}`. Specify an installed `font`, `weight` from 100 to 900 in steps of 100, `size`, `tracking` and an `anchor` of `start`, `middle` or `end`.

### Time motion to picture and sound

Shot duration is `N = out − in`. Nodes and keyframes use zero-based shot frames, including children inside groups. A node is active from `in` up to but excluding `out`. A key at frame `N` can guide interpolation, but the last visible frame is `N − 1`.

| Timing expression | Meaning |
|---|---|
| `{"mark":"reveal"}` | The shot's `story.reveal` frame |
| `{"mark":"end","offset":-1}` | The last frame |
| `{"cue":"tap","edge":"start","offset":2}` | Two frames after the start of the cue named `tap` in the [mix](audio.md). Choose `end` for the end of the sound. |

Give IDs to the narration, effects or beats you use. The engine rounds sample time to the nearest frame, then subtracts the total duration of preceding shots. A cue at 3 seconds and 24 fps lands on film frame 72, which is local frame 12 in `indeks`. With an `offset` of 2, motion starts on local frame 14. Beat detection is manual. Recheck offsets after trimming audio.

`{"keys":[[0,0],[12,1,"out"],[20,1],[28,0,"in"]]}` raises a value, holds it and then lowers it. Use at least two strictly increasing times from 0 through `N`. Values can be numbers, percentages, hex colors or fixed-shape arrays. Set the curve at the destination of each segment. Choose `linear`, `smooth`, `in`, `out`, `hold`, `spring`, `anticipate` or `overshoot`. The last three can exceed the range between the start and end values.

### Components

| `type` | Properties and limits |
|---|---|
| `group` | `children` inherit transforms and opacity. Place the pivot at the group origin. |
| `title`, `kinetic` | Use a single line of `text`. For `kinetic`, choose `word` or `letter` as the `unit`. Set `duration`, `stagger`, `rise` and `ease`. Test connected scripts a word at a time. |
| `number` | Animate `value`. Set `decimals` from 0 to 6. The renderer uses a decimal comma. Add a `prefix` or `suffix`. |
| `lower-third`, `credits` | Use `text`, `detail` and `accent` to identify a speaker. Set `lines` and `leading` for credits. Animate `y` to scroll. |
| `shape`, `path` | Draw a box with `w,h` and `radius` or use `ellipse:true`. Lines take `points`, `stroke` and `width`. Animate matching point pairs to change shape. `trim` from 0 to 1 reveals the stroke. Include `length` when using `trim` on an SVG `d` path. |
| `image`, `sprite`, `logo` | Use `file,w,h` for PNG, JPEG or a standalone SVG with text converted to outlines. Avoid scripts, style tags, embedded images and external references. A sprite uses `grid:[columns,rows]` and a zero-based `index` rounded down. A logo adds `text` beside the image. |
| `chart` | Use `w,h,rows,accent` and at least two `["label",number]` rows with nonnegative values. `max` must be positive and at least as large as the highest value. Choose `bars` or `line` for `style`. Line points are evenly spaced on X. Set `unit`, `thickness` and `progress`. |
| `diagram` | Use `items:[["A",100,90],["B",350,90]]`, `links:[[0,1]]`, `width` and `accent` for nodes and connecting lines. |
| `route` | Set `origin:[lon,lat]` and `lonlat` to WGS84 points within 5 km of the center. Use `w,h,accent,width,progress` and `labels:[[0,"Start"]]`. North is up. Check the [GIS source](city.md). |
| `transition` | Set `fill`, `direction` to `right`, `up` or `iris`, and `progress` from 0 to 1. Match the closing field color to the opening of the next shot. |

## Python API and cache

```python
from pathlib import Path
from filmkit import graphics
from filmkit.plan import read

root = Path.cwd()
spec = read(root)
shot = next(s for s in spec["shots"] if s["id"] == "utara")
report = graphics.audit(root, spec, shot)
print(report["findings"])
```

Use `read(root, "short")` for the alternate cut. All five functions are available from `filmkit.graphics`.

| Call | Result |
|---|---|
| `doctor()` | A dictionary of versions for four tools after checking the `qtrle` encoder. The `doctor --graphics` CLI also checks `libx264` and `drawtext`. |
| `dependencies(root, spec, shot)` | A list of paths for the design, tokens, data, images and selected fonts. It can include missing paths. |
| `signature(root, spec, shot)` | A JSON-serializable identity covering mode, dimensions, frame rate, duration, triggers in use, components, fonts, tools and source hashes. |
| `audit(root, spec, shot)` | A dictionary containing `shot, mode, size, frames, components, times, findings`. Each finding records `id, frame, issue, detail` for the first occurrence of a given issue on a node. |
| `render(root, spec, shot)` | A `Path` to a silent MOV encoded with [`qtrle`](https://ffmpeg.org/doxygen/trunk/qtrleenc_8c_source.html), 8-bit-per-channel ARGB and straight alpha. Call `audit` separately to check the design. |

[GNOME librsvg](https://gnome.pages.gitlab.gnome.org/librsvg/devel-docs/features.html) renders static SVG. Film Kit evaluates changes per frame and sends PNGs to FFmpeg. It uses [FFprobe](https://ffmpeg.org/ffprobe.html) to check codec, pixel format, dimensions, frame rate, frame count and timestamp order. New projects keep `video.mov` and SHA-256 evidence in `.cache/filmkit/graphics/<hash>/`. A changed signature or corrupt clip triggers a new render.

Before revising, run `python -m filmkit snapshot before-v1.json`. Afterward, run `python -m filmkit plan --since before-v1.json`. For a design-only change, check `composite_shots` and `graphics_changed`. The count of new Blender frames should be zero.

## Read the graphics audit

The CLI returns a list of reports. `--render` can still produce a clip with findings. Missing fonts or glyphs, invalid keyframe times and unknown components can stop the command.

| Finding | Action |
|---|---|
| `overflow` | Check the text's ink bounds after transforms and before masking. Adjust position or size. |
| `small_type` | Effective size is under 3.2% of the short side. Check on a phone, including the second line of a lower third. |
| `short_reveal` | Lengthen the hold, reduce the stagger or animate by word so the last unit has time to appear fully. |
| `contrast` | Check the declared foreground and background colors. The audit refers to [WCAG 1.4.3](https://www.w3.org/TR/WCAG22/#contrast-minimum), using 4.5:1 for normal text and 3:1 for large text. Film Kit estimates the size class from video pixels. |
| `check_background` | Test over the actual footage. Use a solid text color and set `against` to represent the most challenging background behind the text. |

Play the composite at delivery size. Inspect overlaps, alpha edges, shadows, contrast against moving backgrounds, both ends of transitions and sound sync. These checks require visual review. Record evidence in `story/notes.md` and follow the [review guide](review.md).

## Production and licensing

From the kit source, create a Creator project with `python -m filmkit new --motion ../compass-film`. Add `--mode studio` for a crew or `--study` for Quick practice. Register media and fonts with their versions, permissions, credits and SHA-256 hashes in `assets/manifest.json`. Include the relevant IDs in each shot's `assets` and document sources in `assets/SOURCES.md`. [Fontconfig](https://fontconfig.pages.freedesktop.org/fontconfig/fontconfig-user.html) selects the closest match. Inspect `signature` and compare the hash of the file actually used with the licensed project copy. See [Asset management](assets.md). Resolve findings before submitting the final version.

In Creator, `base` graphics supply the preview picture. Check `python -m filmkit.gates status preview`. Choose an audio source or set `"silent": true` for deliberate silence. In Studio, review the base design at `render/utara` and the overlay at `compositing/utara`. Follow the [workflow for your mode](../workflow/modes.md).

**Local renderer.** This module neither installs nor runs Remotion. Check the licenses for software you plan to distribute, including [librsvg, LGPL 2.1 or later](https://github.com/GNOME/librsvg/blob/main/Cargo.toml), [Fontconfig](https://github.com/Fontconfig/Fontconfig/blob/main/COPYING) and [FFmpeg](https://ffmpeg.org/legal.html). Optional FFmpeg components can change licensing terms from LGPL to GPL. The example fonts use the [Liberation SIL OFL 1.1 license](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE). Check rights to other illustrations, trademarks, data and fonts separately.

**Teams using Remotion outside Film Kit.** [Remotion](https://www.remotion.dev/docs/basics) creates video with React. Its [license text](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md) allows individuals and companies of up to three people to make commercial videos under the Free License. Count everyone in the company. Check the specific terms for noncommercial evaluation and nonprofit organizations. The [official FAQ](https://www.remotion.dev/docs/license/faq) lists organizations that need written permission to use the free license, including educational institutions and government bodies. If you fall outside the free terms, check the [Company License](https://www.remotion.dev/docs/license/pricing) for your use and version. To bring results into Film Kit, export a straight-alpha clip for `layers` matching the film's frame rate and the layer's frame count. Keep the React project out of `design.file`.
