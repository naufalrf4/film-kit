# Diagnose a shot without rebuilding it

Start with one normal-speed pass and a timecode. Compare the same interval before and after the smallest plausible fix. Keep a control render. Report a hypothesis as such until a comparison supports it.

| Symptom | Isolate it | Inspect after the change |
|---|---|---|
| The actor floats | Plot the planted foot in world space, then view the contact shadow by itself. | Heel strike, toe roll, sole clearance and pelvis travel at each support change. |
| Fingers slide on a handle | Measure the grip relative to the moving prop through the reach and release. | Wrist rotation, fingertip penetration, the switch to the prop constraint and the outgoing hand arc. |
| The mouth loses a consonant during a smile | Compare the speech layer against the combined expression around the closure. | Look for a seal on /m/, /b/ or /p/. Check lower lip against upper teeth on /f/ or /v/. |
| Teeth stretch or pierce a lip | Measure rigid spans and opposing surface distances between keys. | Check skin weights, local space, interpolation and the fastest release in profile. |
| The whole body drifts during an eye dart | Disable just the new animation layer and inspect transforms on the root and pelvis. | Compare stable root transforms and existing body action on every affected frame. |
| A car skates | Compare forward distance to rolling radius times wheel rotation in radians, allowing for slip and turns. | Verify lane direction, inner and outer wheel travel, suspension and contact at braking. |
| The skyline looks pasted on | Track relative displacement of near and far landmarks, occlusion and haze through the move. | Check consistent horizon, projected edges, light direction and depth across the cut. |
| Surface detail shimmers | Compare filtering, mip behavior and unfiltered samples on a moving crop. Inspect normal and roughness maps as data. | Check UV scale, tangent orientation, subpixel detail and denoising under motion. |
| A light jumps | Hold exposure and compare a neutral patch or a light pass across the boundary. | Inspect camera changes, view transform, key placement, shadow contact and any motivated flicker. |

## Evidence from Film Kit

For `platform` use actual file names and frames. The first command needs two matching look review folders. The others need an existing motion preview.

```sh
python -m filmkit.qa reviews/platform-wire-v1 --match reviews/platform-clay-v1 --frame 37 --sheet reviews/platform-grid-v1.png
python -m filmkit.sheet renders/previews/platform-v1.mp4 reviews/contact-01.png --mark 27 --mark 28 --mark 29
python -m filmkit.temporal renders/previews/platform-v1.mp4
```

For face tests, follow `docs/guides/face.md`. Use evaluated vertices for `--rigid-span`, `--contact` and `--separate`. Re-pick the points after topology changes. Check the units in each flag and report. Start with four substeps on a fast transition and sample more densely if the answer changes. Inspect the mesh around the measured points as well.

## Forecast a batch

Split light, typical and heavy shots. Record Blender build, device and backend, driver, available memory, image dimensions, samples, adaptive threshold, denoising, motion blur, frame count and output format. Separate cold startup, warm rendering, transfer and verification. For each group, divide measured wall time by completed frames and multiply by remaining comparable frames. Keep a contingency for variability. Verify a resume skips valid frames. Do not extrapolate a different GPU from its model name.

## Sources

The [lighting study](https://github.com/EL4CTEO/blender-skills/tree/d26a1324ab74b5e1b952b1f7d5e776231d3aae8e/skills/blender-lighting-lookdev) and [animation study](https://github.com/EL4CTEO/blender-skills/tree/d26a1324ab74b5e1b952b1f7d5e776231d3aae8e/skills/blender-animation) informed this checklist. Retain the [upstream MIT notice](LICENSE).
