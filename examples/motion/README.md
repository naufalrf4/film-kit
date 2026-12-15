# Animate a compass and a chart

The first shot asks “Where is north?” as a needle swings into place. The second shows how many marks fit around a dial as the interval changes. A third design adds a title and measurements to the [Meridian 3D study](../../benchmarks/precision/README.md).

## Test the layouts

From the Film Kit source folder, check the [graphics dependencies](../../docs/guides/graphics.md) and audit a wide layout. The last command renders three silent MOV layers to the local cache at the default settings. Read the `clip` paths in the output.

```sh
python -m filmkit doctor --graphics
python examples/motion/rehearse.py --ratio 16:9
python examples/motion/rehearse.py --render
```

Combine `--ratio` and `--render` to render a particular layout. Choose `9:16` (default), `4:5`, `1:1` or `16:9`. The two full-frame designs use the timing in `film.json`. The `meridian` overlay always uses 720 × 900 at 24 fps for 72 frames.

| Shot | Local frames to check | Acceptance check |
|---|---|---|
| `utara` | 6, 14, 38, 58 | The question reads in order, the needle settles and the outgoing wipe covers the picture cleanly. |
| `indeks` | 0, 20, 34 | The count reaches 360°. The final bars show 72, 36, 24 and 12 marks in the ratio 6:3:2:1. |
| `meridian` | 0, 36, 71 | The title and measurements clear the metal silhouette. Inspect edges over the actual background for dark fringes. |

For an editable project, run `python -m filmkit new --motion --study ../compass-study`. The project places the two designs and `steps.json` under `graphics/` and the shared tokens in `config/design.json`. Follow the [first-cut exercise](../../docs/getting-started/start.md) to export the sequence.

## Place the overlay

For a separate film containing the Meridian shot, copy `meridian.json` and `tokens.json` together into the film root. Add `"design": {"file": "meridian.json", "mode": "overlay"}` to that shot. Keep its existing picture source. Use the study's 4:5 framing and `[0,72)` range. Inspect both ends of the movement as well as frame 36.

The dial is an original illustration. The chart divides 360° by the intervals in `steps.json`. The 96 mm bezel and 72 marks at 5° intervals describe the study model. The fonts are system copies of [Liberation Sans and Liberation Serif](https://github.com/liberationfonts/liberation-fonts) under the [SIL Open Font License 1.1](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE). The kit does not bundle the files.
