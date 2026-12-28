# Two cars yield at a pedestrian crossing

This silent 112-frame shot at 24 fps uses a straight synthetic road. The fixed layout lets you measure the crossing position, stopping distance and gap between cars. For streets derived from a map, see `Route.from_path` in the [motion guide](../../docs/guides/motion.md).

## Prepare the scene

The study needs an external vehicle and character adapter and licensed local assets. The kit does not include either collection. If you have neither, start with the [synthetic station exercise](../../examples/transit/README.md) to test braking and wheel contact.

Run from the Film Kit source folder in Bash with Blender on `PATH`. Set `FILM_VEHICLE_ADAPTER` to a Python import root containing the `shots.traffic` and `shots.delivery` modules used by [build.py](build.py). Set `FILM_STUDY_ASSETS` to the matching asset collection with the character files, vehicle models and asphalt maps. Check that the vehicle version provides the glass material slots expected by the builder.

```bash
adapter="${FILM_VEHICLE_ADAPTER:?set FILM_VEHICLE_ADAPTER}"
cache="${FILM_STUDY_ASSETS:?set FILM_STUDY_ASSETS}"
work=$(mktemp -d)
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P benchmarks/crossing/build.py -- "$adapter" "$cache" "$work/shot"
cat "$work/shot/audit.json"
blender -b --factory-startup --disable-autoexec "$work/shot/crossing.blend" \
  -t 2 -o "$work/hero-####" -f 48
```

Read the audit before continuing. The build stops on a reported issue. Use a new output directory after fixing an input.

## Check contact and staging

- **Traffic.** Compare the cars and pedestrian on the same ground plane. Check wheel travel against rotation and tire height against the road. The second car should stop behind the first.
- **Pedestrian.** Check sole height and planted-foot drift. Watch the weight transfer between steps and the relationship between the feet and the crossing stripes.
- **Drivers.** Inspect `lead` and `tail` for palm orientation, grip distance and skin penetration at the steering wheel. The adapter's `shots.delivery.handfit.restore` realigns skin, cuffs and hand bones after body proportions change. Look through the windscreen from the shot camera to judge finger placement, cloth intersections and facial visibility.

The [motion guide](../../docs/guides/motion.md) explains the measurements and their limits. The [motion regression](../../tests/visual/test_motion_blender.py) and [driver contact checks](../../tests/visual/test_driver_contact.py) cover related failure cases. A clean audit still leaves acceleration, performance and readability to the viewer.

## Review the movement at low resolution

After inspecting the still, use this optional CPU preview to check the order of events. It renders 112 frames at 320 × 180 with two samples and motion blur disabled. Keep the higher-resolution scene for judging noise, materials and fingers.

```bash
blender -b --factory-startup --disable-autoexec "$work/shot/crossing.blend" \
  -t 2 --python-exit-code 1 \
  --python-expr 'import bpy; s=bpy.context.scene; s.cycles.device="CPU"; s.render.resolution_x=320; s.render.resolution_y=180; s.render.use_motion_blur=False; s.cycles.samples=2; s.cycles.max_bounces=2' \
  -o "$work/frame-####" -s 0 -e 111 -a
ffmpeg -n -framerate 24 -start_number 0 -i "$work/frame-%04d.png" \
  -c:v libx264 -threads 2 -crf 17 -pix_fmt yuv420p -movflags +faststart "$work/Crossing.mp4"
python -m filmkit.sheet "$work/Crossing.mp4" "$work/Crossing-review.png" --mark 48 --mark 82
```

Watch the driver's glance, the pedestrian's last step and the pause before the cars move again around frame 83. Blender includes the end frame `111`. A Film Kit job for the same 16:9 shot uses `[0,112)` at 24 fps. Declare the scene, scripts, motion modules and assets as dependencies, then choose the sample count from a local test.

Review the [MakeHuman and CharacterCreator asset notes](https://github.com/kblood/CharacterCreator/blob/e41b9b4368fe923ea2d83e4e635b898ce233d815/LICENSE-NOTES.md) and [Asphalt 02](https://polyhaven.com/a/asphalt_02) terms. Verify separate rights for the vehicle models and rig. Keep restricted media local unless transfer and release are authorized.
