---
name: film-motion
description: Design and review kinetic type, titles, maps, explanatory charts, transitions and transparent overlays for a film. Use when graphics carry a scene, when a label must track an edit or when text fails after cropping or compositing. For 3D body mechanics and facial animation use film-lookdev.
---

# Give the viewer time to read

Start by naming what the viewer should be able to repeat after one play. Record the intended size, aspect ratio, edit length, language, platform overlays and earliest frame at which the answer may appear. Inspect the surrounding shots before choosing a transition.

## Pick the medium

- Use a full-frame graphic when a comparison, question or diagram carries the beat. In Film Kit, that is a `base` design.
- Use an `overlay` when editable information belongs above a plate or Blender shot. Check the actual background at its brightest, darkest and busiest moments.
- Put lettering in the 3D scene when perspective, occlusion, shadows or reflected light make it part of the world. A screen-space label alone cannot wrap around a moving object. Agree on tracking or mattes with the compositor if type must pass behind it.

Keep the project's existing tools unless they cannot perform the operation. For Film Kit, see `docs/guides/graphics.md`. The compositor adds the generated layer last and reserves `filmkit-design` for it.

## Build a readable design

1. Set the largest necessary hierarchy change. Try one still with the longest text and densest data. Check it at phone width before animating.
2. Separate reusable type, palette and spacing choices from content, units and values. Use the actual licensed font faces. Check fallback, punctuation, diacritics, tabular digits and the widest translation. A correct family name does not guarantee the same glyph metrics.
3. Identify one visual anchor the eye can keep across the cut. Draw the entry, settled and exit positions. Plan how much of the shot remains after the slowest glyph has settled. Account for the platform interface at the final crop.
4. Animate one relationship at a time. Use a stagger to establish reading order. Start and stop elements together when the viewer must compare them. Try a restrained ease before adding overshoot. Protect precise numbers from false peaks.
5. Make a J-cut, sound accent or visual match carry the transition if it helps the message. Keep the answer hidden until the intended reveal. Try the sequence without sound and verify that the intended order still reads.
6. Give each ratio its own composition where needed. Move a chart beside a title in a wide frame. Stack them in portrait. Preserve the values, hierarchy and timing across layouts.

## Verify the actual output

In a Film Kit motion project, substitute the real shot ID and unused evidence paths.

```sh
python -m filmkit doctor --graphics
python -m filmkit.graphics --shot utara
python -m filmkit.graphics --shot utara --render
python -m filmkit preview renders/previews/type-01.mp4
```

Inspect `findings` even if a clip was written. Use [the legibility and timing tests](references/legibility.md) on the source layer, the composite and the decoded final-size output. Test transparency over a light and dark background. A transparent clip is silent. Review cue placement in the actual edit.

For a revision, capture a snapshot before editing. A change to overlay copy should leave a matching Blender plate reusable. Check the new graphic, composite, cut and any audio or captions tied to it. Confirm residual dependencies before queueing renders. Keep the previous output.

Hand the editor the editable design, token and data sources, licensed font references, exact shot range, evidence and remaining risks. Follow `docs/workflow/modes.md` for review authority. A technically valid layer still needs a viewer who can read it in time.
