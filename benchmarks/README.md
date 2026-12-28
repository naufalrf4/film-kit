# Run a focused benchmark

Choose a test that can answer a specific production question. A one-second rehearsal checks the render and edit pipeline. The longer studies isolate geometry, contact, lighting, sound or compositing. Run the examples from the Film Kit source folder. Keep scenes, media, map extracts and results in a fresh working directory outside the repository.

The commands below use Bash. For a portable introduction without shell variables, see [Make a first cut](../docs/getting-started/start.md).

## Start with the courtyard

With Python, Blender, FFmpeg and FFprobe on `PATH`, run this exercise on the CPU. It needs no external media, GPU or network.

```bash
work=$(mktemp -d)
python benchmarks/rehearse.py "$work/courtyard-study"
```

The script creates a Quick project, builds a courtyard, generates seeded pink noise and renders 12 frames at 12 fps. It runs the same job again, changes the grade, assembles a preview and compares the two encodes.

| Check in `courtyard-study/` | Expected result |
|---|---|
| `report.json` | `reused` is 12 and `regrade_frames` is 0. The grade changes the composite without requesting new Blender frames. |
| `sample.png` and `difference.png` | The sampled frames show the intended subject. Inspect the grade change at frame 6. |
| `clean.mp4`, `animatic.mp4` and `final.mp4` | Compare the ungraded picture, labeled preview and graded result. Listen for clean fades at both ends of the one-second clip. |

The report records the next review step. A successful rehearsal leaves the creative judgment to the viewer.

## Choose a study

| Question | Study | Additional inputs |
|---|---|---|
| Can the compositor read alpha, depth, normals and vectors? | [OpenEXR passes](passes/README.md) | OpenImageIO for channel verification |
| Does a baked motion survive a new process? | [Falling die](simulation/README.md) | None |
| Do the machined edges and title clearances survive a model change? | [Meridian](precision/README.md) | Optional Forma and [2D overlay](../examples/motion/README.md) |
| Do materials, size, shadows and packing survive import? | [Asset checks](../docs/guides/assets.md) | Local glTF, EXR and material files |
| Can the camera resolve a switch, needle and metal finish? | [Siar radio](#build-the-siar-radio) | Two Noto fonts |
| Does traffic fit the crossing and the drivers' grip? | [Pedestrian crossing](crossing/README.md) | External vehicle and character adapter and cleared assets |
| Do wheels track the rails while the train brakes? | [Blok M](../examples/transit/README.md) | Noto Sans and either the synthetic set or mapped tracks |
| Do the monument, traffic, walkers and reflections read together? | [Bundaran HI](../examples/jakarta/README.md) | A map extract, surface maps, models and an external adapter |
| What does each lighting and material pass contribute? | [Pendhapa Ageng](#build-pendhapa-ageng-in-solo) | Solo map extract, surface maps, optional grass and visitor |
| Does the pause between the printer and the reply work? | [Kedai dialogue](../examples/dialogue/README.md) | Cleared voice takes and sound effects |

## Prepare a shared workspace

For the radio, city and combined edit below, run this block once in the source folder. Keep the same shell open. Use absolute paths when setting the environment variables for the chosen studies. Each builder expects an unused output path.

```bash
kit="$PWD"
work=$(mktemp -d)
mkdir "$work/scenes"
```

## Build the Siar radio

Point `FILM_FONTS` at a directory containing `NotoSans-Medium.ttf` and `NotoSerifDisplay-Bold.ttf`. Check the license supplied with each font version before distributing it.

```bash
fonts="${FILM_FONTS:?set FILM_FONTS}"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/product/build.py -- "$kit" "$fonts" "$work/scenes/Siar.blend"
blender -b --factory-startup --disable-autoexec "$work/scenes/Siar.blend" \
  --python-exit-code 1 -P modules/blender/tools/preflight.py
```

Reopen the packed scene. Inspect the dial marks, switch movement, moving reflections and separation of the dark case from its background. A label that reads in a still may blur during the camera move.

## Prepare district models

Set `FILM_MAPS` to a directory containing local OpenStreetMap API map JSON extracts named `hi.json`, `blok.json` and `solo.json`. Use the bounds and reference names in [locations.json](locations.json). Each extract needs the nodes referenced by its ways. Keep its date, checksum and attribution to © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

The command uses an isolated environment with Shapely 2.1.2. Prepare the package cache before using `--offline`. If your active Python already has the dependency, run `python benchmarks/cities.py "$maps" "$work/city"` directly.

```bash
maps="${FILM_MAPS:?set FILM_MAPS}"
uv run --offline --no-project --with shapely==2.1.2 python benchmarks/cities.py "$maps" "$work/city"
```

For each location, inspect the projected `.map`, the Blender district and the rendered PNG. Check the named landmark, footprint scale, road layout and missing geometry. A new snapshot can change names, way IDs and building counts. The station build needs a separate conversion with `--tracks`. The older `label.py` assumes a specific three-segment study at 360 × 640.

For the detailed Jakarta scene, continue with [Bundaran HI](../examples/jakarta/README.md) using the same `work` directory. Its actor and vehicle adapter is a separate dependency.

## Build Pendhapa Ageng in Solo

Set `FILM_STUDY_ASSETS` to a collection containing `assets/streets/` with the 1K `diff` and `disp` JPG pairs for [Concrete Wall 005](https://polyhaven.com/a/concrete_wall_005) and [Asphalt 02](https://polyhaven.com/a/asphalt_02). The following version uses a procedural lawn and omits the visitor.

```bash
assets="${FILM_STUDY_ASSETS:?set FILM_STUDY_ASSETS}/assets"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/solo/architecture.py -- "$kit" "$assets" "$work/city/solo.map" \
  "$work/scenes/Pendhapa-Ageng.blend"
```

For a textured lawn, append the local catalog version folder for [Grass Ground](https://polyhaven.com/a/grass_ground) after the output path. It must contain `record.json` and the matching maps. The three surface assets come from [Poly Haven](https://polyhaven.com/license). To add the visitor, append the character adapter path after the grass folder. Choose the variant before building or give the new version a separate output path.

The [Surakarta city heritage document, page 5](https://pariwisatasolo.surakarta.go.id/wp-content/uploads/2025/06/BANGUNAN-INTI-PURA-MANGKUNEGARAN-BERUPA-PENDHAPA-AGENG-PRINGGITAN-DAN-DALEM-AGENG-SEBAGAI-CB-TINGKAT-KOTA.pdf#page=5) informs the dimensions and room layout. The colors, carving, roof details and planting are interpretations. Check multiple photographic angles if the production requires a close match to the site.

## Assemble the seven-second edit

The [showcase builder](../examples/showcase.py) needs `Siar.blend`, `Bundaran-HI.blend` and `Pendhapa-Ageng.blend` in `$work/scenes`. Keep that folder next to the generated project because the edit references the scenes there. Use the two Noto fonts from the radio study. Set `FILM_FX` to a folder with cleared `asphalt.mp3`, `pavement.mp3`, `crickets.mp3` and `tapak.mp3` recordings.

The [sound builder](../examples/sound.py) generates four effects with local Earshot. To reuse existing files, append `--earshot-files DIRECTORY` to its command. That directory must contain `dial-click.wav`, `switch-electronic.wav`, `wind-trees.wav` and `forest-morning.wav`.

```bash
fx="${FILM_FX:?set FILM_FX}"
python examples/sound.py "$fx" "$work/beds"
film="$work/siar-dua-kota"
python examples/showcase.py "$film" "$work/scenes" "$work/beds" --fonts "$fonts"
(
  cd "$film" || exit 1
  python -m filmkit.story --strict
  python -m filmkit mix
  python -m filmkit plan
)
```

For contact-timed footsteps, build the Solo scene with its visitor and add `--steps DIRECTORY` to the sound command before building the beds. The option expects all three [footstep cue fragments](../docs/guides/audio.md) and their referenced recordings relative to that folder. Use `east.json` for `Pedestrian` and `west.json` for `Pedestrian.001` in `hi`. Use `visitor.json` for `Visitor` in `solo`. Give each actor distinct IDs and prefixes. Check each impact against a planted foot.

Listen for radio Foley, traffic and the courtyard ambience. Both incoming locations begin sounding 330 ms before their picture cuts. The builder extracts only the used sections and retains the per-cue gains after calibration. Enter actual source and license details in `assets/SOURCES.md`.

The generated edit uses OptiX at 1080 × 1920 and 24 fps. Choose a compatible device before packaging. Check framing, a still and a short moving interval first. After render authorization, follow the [worker guide](../docs/guides/farm.md) for `renders/frames/product` over `[0,72)` and `renders/frames/hi` and `renders/frames/solo` over `[0,48)` each. From the film folder, run `python -m filmkit finish renders/frames exports/master/Siar-Dua-Kota.mp4` once all frames are verified. [Inspect the encode](../docs/guides/review.md). Obtain separate authorization for rental costs and file transfers.

## Compare eight passes on the Solo shot

Use the `solo` shot in the generated edit, or point `film` to another study with the same ID and source interval. Start from the kit folder and keep the shared workspace variables. This comparison renders three small CPU frames per pass.

```bash
scene="$work/scenes/Pendhapa-Ageng.blend"
out=$(mktemp -d)
(
  set -eu
  cd "$film"
  match=()
  for stage in clay wire material wear surfaces scatter sky lighting; do
    blender -b --factory-startup --disable-autoexec "$scene" --python-exit-code 1 \
      -P "$kit/examples/solo/pendhapa_stages.py" -P .filmkit/modules/blender/tools/checkpoint.py \
      -- solo "$stage" "$out/$stage" "${match[@]}"
    match=(--match "$out/clay")
  done
  python -m filmkit.qa "$out"/{wire,material,wear,surfaces,scatter,sky,lighting} \
    --match "$out/clay" --moving --sheet "$out/solo.png"
)
```

Each process reopens the finished scene and temporarily hides or changes selected components. Read the sheet as a comparison of contributions. Clay and wire use Cycles overrides. Material simplifies the base layer. Wear restores seams, roughness and bump. The remaining views add surroundings, vegetation, atmosphere and lighting.

Compare the same silhouette and camera position across the sheet. Review the reported motion warnings. The default sheet shows frame 23. Repeat the `filmkit.qa` command from the film folder with `--frame 0` or `--frame 47` and a fresh `--sheet` path to compare the ends. For a different scene, adapt the object and material selections in [pendhapa_stages.py](../examples/solo/pendhapa_stages.py).
