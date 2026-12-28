# Blok M from the platform

In this two-second shot the camera faces an arriving train. Platform columns, glass, painted lines and rails move at different speeds across the frame. The train stops at frame 41 with its doors closed. The camera keeps moving through frame 47. Check the cab and coupler at frame 32.

## Prepare a local study

Start in the Film Kit source folder in Bash. Set `FILM_FONTS` to the folder containing a licensed `NotoSans-Medium.ttf`. Choose one of the two builds below. Use a fresh study folder if you want to compare them.

```bash
kit="$PWD"
fonts="${FILM_FONTS:?set FILM_FONTS}"
work=$(mktemp -d)
film="$work/station-study"
python -m filmkit new --study "$film"
```

### Option A. Use the synthetic set

[studio.json](studio.json) supplies invented footprints and track positions so you can test the camera, wheels and braking without GIS tools or map data. The identifiers let the scene builder find the right geometry. The coordinates are unsuitable as location evidence.

```bash
credit="Synthetic station study"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/transit/build.py -- "$kit" "$kit/examples/transit/studio.json" "$fonts" "$film/station.blend"
```

### Option B. Use mapped footprints and tracks

Set `FILM_MAPS` to a directory containing a [local OpenStreetMap extract](../../benchmarks/README.md) named `blok.json`. It must include the station footprint and complete track geometry. The offline command assumes `uv` has access to Python and a cached copy of Shapely 2.1.2. If that package is already installed in your active environment, run `python -m filmkit.osm` directly with the same arguments.

```bash
maps="${FILM_MAPS:?set FILM_MAPS}"
credit="© OpenStreetMap contributors   ·   openstreetmap.org/copyright"
uv run --offline --no-project --with shapely==2.1.2 python -m filmkit.osm \
  benchmarks/locations.json blok "$maps/blok.json" "$work/transit.map" --tracks
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P examples/transit/build.py -- "$kit" "$work/transit.map" "$fonts" "$film/station.blend"
```

### Check the chosen scene

```bash
blender -b --factory-startup --disable-autoexec "$film/station.blend" --python-exit-code 1 \
  -P modules/blender/tools/preflight.py -P examples/transit/contact.py
```

Read `FILMKIT_QA`. The contact check compares eight wheel treads with two running rails, tests the 1.067 m gauge and measures lateral alignment, vertical contact, rolling distance and stopping position. Speed should fall to zero without rollback. Inspect the contact visually as well. The [regression tests](../../tests/visual/test_transit_scene.py) also exercise faulty wheel contact.

## Set up the edit and credit

Continue from the kit folder in the same shell. The following block replaces the manifest only in the newly created study. It preserves the project mode and purpose, uses the example's inline settings and creates the appropriate label for the chosen source.

```bash
python - "$fonts" "$film" "$credit" <<'PY'
import json
import shutil
import sys
from pathlib import Path
from examples.showcase import graphic

fonts, film = map(Path, sys.argv[1:3])
source = Path("examples/transit")
manifest = film / "film.json"
project = json.loads(manifest.read_text(encoding="utf-8"))
study = json.loads((source / "film.json").read_text(encoding="utf-8"))
study.update(mode=project["mode"], purpose=project["purpose"])
manifest.write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")
shutil.copyfile(source / "mix.json", film / "mix.json")
graphic(fonts, film / "credit.png", "1000x48", [
    ("NotoSans-Medium", 24, 5, sys.argv[3])
])
PY
cd "$film"
```

The example sets `render.device` to `OPTIX`. For a CPU test, change that field in the study's `film.json` to `CPU` before packing. This inline setting is active even though the template's configuration files still exist.

## Check the sound and one frame

Use local Earshot for the two effects, or provide cleared WAVs under the same names and skip the two generation commands. The cue sheet trims 3.8 seconds from the train recording and 7.24 seconds from the city ambience, then uses two seconds of each. Adjust the trims and gains to match your recordings.

```sh
python -m filmkit.effects earshot subway/arrive subway-arrive.wav --seed 47 --generate
python -m filmkit.effects earshot city/distant city-distant.wav --seed 87 --generate
python -m filmkit.story --strict
python -m filmkit mix
python -m filmkit.farm pack arrival station.blend renders/frames/arrival
python -m filmkit.farm run renders/frames/arrival 32 33
```

Check the frame at full size. After approval for the full render, run `python -m filmkit.farm run renders/frames/arrival 0 48`. The worker can reuse the verified frame 32. Finish with `python -m filmkit finish renders/frames exports/master/Blok-M.mp4`. Watch the approach, braking and final hold. Check the brake sound and audio levels again after encoding.

## Sources and interpretation

In the mapped version, the Plaza Blok M footprint `121870309`, station `661773063` and track ways `898547116`, `512998830` and `898547118` come from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The model straightens two running tracks and a siding at a local platform cross section. The gauge is 1,067 mm. The 14.6 m rail elevation, roof curve, train profile and façade details are artistic choices. Check the IDs and track order when changing snapshots. Treat the scene as a camera study.

[VulcanSphere's platform photograph](https://commons.wikimedia.org/wiki/File:Ratangga_in_the_front_of_Plaza_Blok_M.jpg) informed the camera angle and train front. See also the [MRT Jakarta station list](https://jakartamrt.co.id/layanan-pelanggan/stasiun). Keep the applicable license with Noto Sans and document the source of the effects.
