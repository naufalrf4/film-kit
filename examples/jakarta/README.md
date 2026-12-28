# Bundaran HI after rain

This 48-frame study at 24 fps combines mapped building footprints and a pool center from `hi.map` with a staged street scene. The camera, distant skyline, pedestrian corridor, circular lanes, fountains and window interiors are artistic choices. The monument's pose and proportions are estimates from visual references. Describe the result as an interpretation of the site.

## Inputs and limits

This example needs a compatible external vehicle and character adapter and a local collection of cleared assets. Neither ships with the kit. The [district benchmark](../../benchmarks/README.md) can build a simpler massing study without those character assets.

In Bash, start in the Film Kit source folder. Keep `work` from the [map preparation steps](../../benchmarks/README.md) or point it to a folder containing `city/hi.map` and a new `scenes/` directory. Set these environment variables before running the builder.

- `FILM_VEHICLE_ADAPTER` points to an import root providing `shots.traffic.cars`, `shots.traffic.forms`, `shots.delivery.actors` and `shots.delivery.handfit`. See the [scene builder](build.py) and [actor integration](people.py) for the interfaces.
- `FILM_STUDY_ASSETS` points to the asset root expected by the adapter. The builder reads `assets/traffic/modern_buildings_night_1k.hdr`, 2K Asphalt 02 JPGs (`diff`, `nor_gl`, `rough`) under `assets/traffic/` and 1K `diff` and `disp` JPGs for Concrete Pavement 03 and Concrete Wall 005 under `assets/streets/`.

```bash
kit="$PWD"
models="${FILM_VEHICLE_ADAPTER:?set FILM_VEHICLE_ADAPTER}"
cache="${FILM_STUDY_ASSETS:?set FILM_STUDY_ASSETS}"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/jakarta/build.py -- "$kit" "$models" "$cache" \
  "$work/city/hi.map" "$work/scenes/Bundaran-HI.blend"
blender -b --factory-startup --disable-autoexec "$work/scenes/Bundaran-HI.blend" \
  --python-exit-code 1 -P modules/blender/tools/preflight.py -P examples/jakarta/contact.py
```

The build step uses the adapter. The portable scene and worker should open without it. Confirm that preflight passes in a fresh process before packing.

## Check the shot

Read `FILMKIT_QA`. The contact audit covers 63 cars, two pedestrians and the drivers over the 48-frame interval. It checks vehicle footprints and foot contacts on a common ground plane, plus driver grip. Inspect hands, clothing and road joins from the camera. At frame 15, check the pedestrian's clearance from the statue. The traffic follows three constructed circular lanes. For a mapped street, see `Route.from_path` in the [motion guide](../../docs/guides/motion.md).

In the [three-shot study](../../benchmarks/README.md), this shot is `hi` with source range `[0,48)` at 24 fps. Check one still and a short moving interval before authorizing a batch. Use [Film Kit jobs](../../docs/guides/farm.md) and put the titles, credits, contrast and bloom in the [composite](../../docs/guides/review.md). The older [standalone finish script](finish.py) assumes 540 × 960 source frames. Keep it away from a 1080 × 1920 sequence.

For a single-shot export named `hi-v1.mp4`, run `python -m filmkit.temporal hi-v1.mp4` to flag global luminance changes and possible freezes. Play the clip at its intended size to inspect sliding feet, flickering windows and moving reflections.

## References and rights

- The [National Gallery of Indonesia](https://gni.kemenbud.go.id/pameran-virtual/poros/karya/monumen-selamat-datang) provides visual context for the welcoming figures and their proportions.
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Record the snapshot date and distinguish mapped features from artistic changes.
- See the [MakeHuman and CharacterCreator asset notes](https://github.com/kblood/CharacterCreator/blob/e41b9b4368fe923ea2d83e4e635b898ce233d815/LICENSE-NOTES.md) for the CC0 body, clothing and hair assets. Posing, animation and clothing adjustments depend on the external adapter.
- [Asphalt 02](https://polyhaven.com/a/asphalt_02), [Concrete Pavement 03](https://polyhaven.com/a/concrete_pavement_03), [Concrete Wall 005](https://polyhaven.com/a/concrete_wall_005) and [Modern Buildings Night](https://polyhaven.com/a/modern_buildings_night) are [Poly Haven assets](https://polyhaven.com/license).
- Clear the vehicle models, rigs and recordings separately. Keep restricted files out of the public kit.
