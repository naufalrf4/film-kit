# Choose an exercise

Start with the smallest scene that can answer your question. The compass runs without Blender. For a Blender exercise with no external models or textures, try the [Meridian instrument](../benchmarks/precision/README.md) or the [one-second courtyard](../benchmarks/README.md).

| What you want to test | Exercise | What you supply |
|---|---|---|
| Readability, timing and layout at four aspect ratios | [Compass and chart](motion/README.md) | FFmpeg, librsvg, Fontconfig and Liberation fonts |
| Titles over a moving, reflective object | [Meridian](../benchmarks/precision/README.md) and its [overlay](motion/README.md) | Blender and the graphics tools. Forma is optional. |
| A comic pause and an incoming sound before the cut | [Kedai café dialogue](dialogue/README.md) | Cleared voice takes and effects at the required lengths |
| Urban scale, traffic and rail alignment | [Bundaran HI](jakarta/README.md) or [Blok M](transit/README.md) | Blok M includes a synthetic set. For mapped geometry, supply local extracts. Bundaran HI also needs an external character and vehicle adapter. |
| How eight lighting and material passes change a building | [Pendhapa Ageng in Solo](../benchmarks/README.md) | Local map data, reference photos and surface maps |
| A product close-up with moving controls | [Siar radio builder](product/build.py) and [build instructions](../benchmarks/README.md) | Blender and two Noto font files |
| A seven-second edit across three locations and sound beds | [Three-shot benchmark](../benchmarks/README.md) | The finished radio and city scenes, fonts and cleared recordings |

Start the example commands in the Film Kit source folder. Use a new study folder for working copies and generated files. The examples omit third-party fonts, recordings, map extracts and human models. Check the rights for your files before use.

Commands using `mktemp`, shell variables, arrays or here-documents assume Bash. For a first project using portable Python commands, see [Make a first cut](../docs/getting-started/start.md).
