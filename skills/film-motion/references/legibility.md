# Check the ink, timing and data

## A concrete test with the compass

In the motion starter, `utara` runs for 60 frames at 24 fps. Its question appears first. The reveal key at frame 8 starts at zero opacity. On the reference encode the first faint letter appears at frame 9. The six characters in “north?” have a one-frame stagger and a ten-frame rise. The last character reaches its settled position at frame 23. The needle settles at frame 38. That leaves 29 frames of settled type (23 through 51, about 1.21 seconds) before the first wipe key. The wipe is still at zero on frame 52. Check the first dark edge at 53 and the first crop of the letters at 57. If a first-time reader misses the question, compare six more hold frames before changing the font.

1. Inspect frames 7, 8, 23, 45 and 52. Check that nothing gives the answer away before the reveal and that the question remains separate from the ascender on the “h”.
2. Watch at normal speed. Ask a first-time viewer to read the question aloud and point to the needle as it settles. A mathematically valid hold can still feel short.
3. Compare 9:16, 4:5, 1:1 and 16:9. Check the local safe box, outer crop and actual platform controls. A safe-area check may pass even when two lines touch.
4. In the chart shot, `indeks`, look for the rounded 360° at local frame 18 and its final key at 20. Check the bars at 34. Add 60 to each local number to find it in the full edit. Intervals of 5°, 10°, 15° and 30° give 72, 36, 24 and 12 marks per revolution. In the original 540-pixel-wide frame they share a left edge at x = 54 and span 432, 216, 144 and 72 pixels. Check the ratios and labels again after changing the crop or data.

From a source checkout, `python examples/motion/rehearse.py --ratio 4:5` audits the layouts. Inside a generated film, use its own configuration. After a preview, inspect the relevant program frames.

```sh
python -m filmkit.sheet renders/previews/type-01.mp4 reviews/type-01.png --mark 8 --mark 9 --mark 23 --mark 38 --mark 53 --mark 57
python -m filmkit.sheet renders/previews/type-01.mp4 reviews/chart-01.png --mark 77 --mark 78 --mark 80 --mark 94 --mark 131
```

## Diagnose a failed layout

| Observation | Likely cause to test | Controlled revision |
|---|---|---|
| The line fits on one machine only | Font substitution, a different face or a missing glyph | Compare the font file hashes and actual ink bounds. Resolve rights before moving the file. |
| The title fits when still but clips on entry | The transition overshoots or passes through a mask | Inspect the maximum travel, including blur and outline. Shorten the path before shrinking the type. |
| Two lines touch after translation | New ascenders, descenders or tracking change the ink extents | Adjust the baselines for this ratio and inspect the longest words. |
| The label disappears over moving footage | Local contrast reverses mid-shot | Test a small backing shape, alternate placement or different timing over the same plate. |
| A dark rim appears around a light title | Alpha interpretation or an extra conversion | Compare straight and premultiplied handling over white, black and the actual background. Convert once at the correct boundary. |
| A percentage exceeds its source value | Interpolation, rounding or an overshooting ease | Use monotone timing, check intermediate values and verify the last frame against the source. |
| A route implies the wrong distance | The projection or schematic scale is ambiguous | Check landmarks, orientation and attribution. Label the diagram as schematic when distances are illustrative. |

## Record the decision

Include the shot, canvas and crop, source data version, layout, font, first fully readable frame, last unobscured frame, observed issue and chosen correction. Keep a lossless still for edge quality and a short encoded clip for timing. If the design uses rapid flashes, review the delivery platform's accessibility requirements before release.
