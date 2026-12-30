# Artwork and credits

The [cover](banner.svg) follows the station exercise. Rani holds her ticket in the one pool of light left on the platform. The rails, canopy and overhead wires meet at the departing train. The title is drawn as paths, so the letterforms do not depend on installed fonts. The [monogram](logo.svg) uses the perforations of a film strip and the same sunset palette.

## Gallery frames

These are small WebP reproductions of three original example shots. Each is 960 × 1200 pixels. The two Blender frames use the same 4:5 crop as the graphic for comparison on the [project page](../README.md#gallery).

| Image | Source and frame | What changed for the gallery |
|---|---|---|
| [Siar](stills/siar.webp) | [Radio builder](../examples/product/build.py), frame 35 | A wider canvas reveals the sweep and knob reflections together. The face uses Noto Sans Medium and Noto Serif Display Bold. |
| [Platform](stills/platform.webp) | [Station builder](../examples/transit/build.py), frame 35 | The [synthetic set](../examples/transit/studio.json) supplies invented geometry. Signs use Noto Sans Medium. This is an interpretation of Blok M, with no survey data or photograph in the image. |
| [Compass](stills/compass.webp) | [Kinetic design](../examples/motion/kinetic.json), local frame 45 of `utara` | The 4:5 layout uses Liberation Sans and Liberation Serif Bold. The needle has settled and the wipe has yet to start. |

### Render one Blender still

Build the [radio](../benchmarks/README.md#build-the-siar-radio) or the [synthetic station](../examples/transit/README.md#option-a-use-the-synthetic-set) in a fresh working directory. In the same Bash session, set `scene` to the saved file. This example uses the radio. For the station use `scene="$film/station.blend"` instead.

```bash
scene="$work/scenes/Siar.blend"
out=$(mktemp -d)
blender -b --factory-startup --disable-autoexec "$scene" --python-exit-code 1 \
  --python-expr 'import bpy; s=bpy.context.scene; s.render.resolution_x=960; s.render.resolution_y=1200; s.render.resolution_percentage=100; s.cycles.samples=128; s.cycles.seed=17; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=0.008; s.cycles.use_denoising=True; s.render.image_settings.color_mode="RGB"' \
  -o "$out/frame-####" -F PNG -f 35
```

The gallery used Blender 5.3.0, Cycles OptiX and AgX Medium High Contrast. The command above uses your configured device. For a quick composition check, use 25 percent resolution and eight samples. Keep the source scene intact. GPU, Blender build and image compression can all affect individual pixels.

### Render the compass

Install the [graphics tools](../docs/getting-started/tools.md#video-and-graphics). Run this from the source checkout. It writes one PNG into a new temporary directory.

```bash
python - <<'PY'
import json
import subprocess
import tempfile
from pathlib import Path
from modules.motion2d.scene import Design
from modules.motion2d.vector import Canvas

source = Path("examples/motion").resolve()
spec = json.loads((source / "film.json").read_text(encoding="utf-8"))
spec.update(width=960, height=1200)
shot = next(item for item in spec["shots"] if item["id"] == "utara")
markup = Canvas(Design(source, spec, shot), 45, {}).markup()
frame = Path(tempfile.mkdtemp()) / "compass-45.png"
subprocess.run(["rsvg-convert", "-o", frame], input=markup.encode(), check=True)
print(frame)
PY
```

To review the motion, follow the [compass exercise](../examples/motion/README.md) and compare the title, chart and transition in the encoded clip.

## Sources and notices

- The original code and accompanying documentation use the [MIT license](../LICENSE). The film projects carry the engine notice in [the Python entry point](../filmkit/__init__.py).
- The directing exercises draw on [NolanX's story and editing material](../skills/film-director/references/edit.md#sources). Keep the [NolanX MIT notice](../skills/film-director/references/LICENSE) with those references.
- The look development exercises draw on [EL4CTEO's Blender material](../skills/film-lookdev/references/checks.md#sources). Keep the [EL4CTEO MIT notice](../skills/film-lookdev/references/LICENSE) with those references.
- [The Noto Project](https://github.com/notofonts/latin-greek-cyrillic) and [Liberation Fonts](https://github.com/liberationfonts/liberation-fonts) supplied the type in the rendered scenes. The selected fonts carry the [SIL Open Font License](https://openfontlicense.org/ofl-faq/). This repository contains no font binaries. If you distribute a scene with fonts packed into it, include the notices for those files.
- The station study credits its [visual and geographic references](../examples/transit/README.md#sources-and-interpretation). Map-based variants need the applicable map credits. The gallery uses the fictional layout.
- No voice recordings, map extracts, third-party character models, commercial textures or production footage ship with the examples. Review [the asset guide](../docs/guides/assets.md) before bringing your own files into a film.
