# Build a Blender location study from GIS data

Start with a small area around the action. Use GeoJSON for prepared building footprints and road centerlines, or OpenStreetMap (OSM) JSON for roads, water and rail centerlines. Both workflows use local files. Record the date, extent, source, accuracy, license and attribution in `assets/SOURCES.md`. Log creative choices in `story/notes.md` using the [location and cultural context guide](../../knowledge/disciplines/environment-gis.md).

Run the commands from the **film project root**. Choose a new output name every time. To run the Blender scripts from the kit source, replace the `.filmkit/modules/` prefix with `modules/` and prepare your own input and output folders. The commands below use relative paths.

## Try GeoJSON without a download

Save this practice data in `assets/references/area.geojson`. The origin is in Jakarta. The building footprint and road are fictional.

```json
{
  "type": "FeatureCollection",
  "features": [
    {"type": "Feature", "id": "shop", "properties": {"building": "yes", "building:levels": 3},
     "geometry": {"type": "Polygon", "coordinates": [[[106.8200,-6.1900],[106.8202,-6.1900],[106.8202,-6.1899],[106.8200,-6.1899],[106.8200,-6.1900]]]}},
    {"type": "Feature", "id": "access", "properties": {"highway": "residential", "lanes": 2},
     "geometry": {"type": "LineString", "coordinates": [[106.8197,-6.1901],[106.8204,-6.1901]]}}
  ]
}
```

```sh
python -m filmkit.geo assets/references/area.geojson assets/references/site-v1.json --origin 106.82 -6.19
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P .filmkit/modules/blender/tools/district.py -- assets/references/site-v1.json assets/models/site-v1.blend
```

Expect one building, one road and zero `skipped` entries. Open `site-v1.json`. The first corner of the footprint is at `[0, 0]` and the footprint measures about 22.14 × 11.06 m. The estimated height of 9.6 m assumes three stories. A 6.2 m wide road runs south of the site. Check the plan from above before adjusting the camera.

| Check | How the converter interprets the data |
|---|---|
| Coordinates | [WGS84 GeoJSON](https://www.rfc-editor.org/rfc/rfc7946.html#section-4) uses longitude followed by latitude. The origin accepts longitude up to ±180° and latitude up to ±85°. The local plane uses meters, with +X east and +Y north. Input Z is ignored. |
| Extent | Clip the data so every projected point lies within 5 km of the origin. Out-of-bounds GeoJSON can stop conversion. Rounding XY to 0.001 m describes storage precision only. |
| Footprint | Use a `Polygon` tagged `building` with a single closed ring, no holes, no repeated interior points and no self-intersections. Validate the polygon yourself. Split a `MultiPolygon` into individual polygons and preserve the original ID. |
| Height | `source=height` uses the height attribute in meters. `levels` multiplies the story count by 3.2 m. `fallback` assumes two stories. Even source attributes may be estimates. |
| Roads | A `LineString` tagged `highway` becomes a flat strip for each segment. `width` uses meters or an estimate of 3.1 m per lane. Missing `lanes` defaults to two lanes. Check pedestrian paths separately. |

Clean up numeric values before conversion. The dimension reader accepts positive values up to 1,000 with an optional `m` suffix. It treats entries such as `10 ft` or `about 3` as missing. Keep the original values and explain any corrections so estimates stay distinguishable from measurements.

## Process an OpenStreetMap snapshot

Prepare a local OSM JSON file you have permission to use. Its `elements` array should include nodes with coordinates and ways referencing those node IDs. This example for `assets/references/locations.json` matches two entries in the kit's `benchmarks/locations.json`.

```json
{
  "hi": {"title":"Bundaran HI","origin":[106.8231,-6.1951],"anchor":"Monumen Selamat Datang"},
  "blok": {"title":"Blok M","origin":[106.79768,-6.24434],"anchor":"Plaza Blok M"}
}
```

Use Python with Shapely 2.1.2 and [GEOS 3.10 or later for triangulation](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.constrained_delaunay_triangles.html). If the package is already in your uv cache, use the offline commands below. If your active environment already has it, start each conversion command at `python`.

```sh
uv run --offline --no-project --with shapely==2.1.2 python -m filmkit.osm assets/references/locations.json hi assets/references/hi.json assets/references/hi-v1.map
uv run --offline --no-project --with shapely==2.1.2 python -m filmkit.osm assets/references/locations.json blok assets/references/blok.json assets/references/blok-v1.map --tracks
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P .filmkit/modules/blender/tools/district.py -- assets/references/blok-v1.map assets/models/blok-v1.blend
```

- `anchor` must match the `name` tag exactly. Cross-check IDs in `anchors` and positions on the map to distinguish places with the same name. The `sha256` key records the snapshot hash. Save the location file and parameters separately.
- The converter merges road surfaces before triangulation to reduce overlaps. It includes selected road classes and closed ways tagged `natural=water`. It leaves out multipolygon relations and transit routes. Compare feature counts with the source because `skipped` omits some excluded categories.
- `district.py` builds massing, water, flat ground and roads. The example camera points at the center of the location. Roads, bridges and tunnels share one plane. Separate their elevations before checking traffic.

### Rail geometry and service direction

With `--tracks`, the JSON also includes `tracks`. Use these points to build rails in your shot script. `district.py` leaves the rails undrawn. Omitting the option also omits the `tracks` key.

- Each entry includes a way `id` as text, a `railway` type from `subway`, `light_rail`, `rail`, `tram` or `monorail`, flags for `bridge` and `tunnel`, and a `layer` that is an integer or `null`. The `points` follow the original node order in meters on the buildings' XY plane.
- [OSM layer](https://wiki.openstreetmap.org/wiki/Key:layer) describes vertical ordering at crossings. Get track and platform elevations from a section drawing or label them as estimates. Check service direction against the operator's references. Interpolate positions when clipping segments at the camera boundary. Check snapshot node IDs before joining ways.
- Tracks with unsupported types, missing nodes, out-of-bounds coordinates or duplicate points appear in `skipped`. The first valid version of an ID wins. Reversed lines with identical geometry, type and level flags count once. A closed loop may repeat its first point at the end.
- In the Blok M study, compare centerline `512998830` with the two outer lines, `898547116` and `898547118`. Recheck branch nodes and line order when the snapshot changes. The 14.6 m elevation in `examples/transit` is an artistic choice.

## Turn the plan into a shot

In your Blender script, add the film project root to `sys.path`, then run `import filmkit` to load the project modules. The paths below are relative to `modules.blender`.

| Element | How to build it |
|---|---|
| Terrain | Pass `environment.terrain.relief(rows, spacing, origin, material)` a grid at least 2 × 2 with equal sample spacing in meters on both axes. The first row is in the south and `origin` is the southwest sample. Fill missing values and reconcile datums. Fit roads and foundations to the terrain profile. |
| Buildings | Use `architecture.facade.windows` with a fixed seed for combined background panels. Replace nearby buildings with [licensed assets](assets.md). Compare facade modules, shadows under eaves and doors with photographs from the period. |
| Surfaces | `materials.surface.pbr` packs Base Color, Roughness, Metallic and either Normal or Height maps. Normal requires the active UV map for every texture. Height drives bump. Without Normal, choose `uv=True` or the default box projection and check `scale`. |
| Light | `environment.environment.exterior` creates the sky and sun. Pass `hdri` and set `energy=0` when the HDRI already provides direct light. Limit `haze` to the visible volume and check noise and render time over several frames. |
| People | `crowds.cast.load_collection` loads a trusted local collection. `place(collection, route)` takes a model facing +Y and a sequence of `(frame, x, y, z, yaw_degrees)` with increasing frames and continuous angles. For `crowd`, prepare varied walk cycles in place. `end` bounds the initial distribution. Leave room for subsequent movement. |
| Vehicles | `traffic.routes.Route.from_chain` joins selected road segments. Check access and [traffic direction](https://wiki.openstreetmap.org/wiki/Key:oneway), including `oneway=-1`. `traffic.traffic.lane` and `animate` support a clockwise roundabout without entrances or exits. Vehicles face +Y. Put axles at wheel centers and space cars according to their lengths. |

## Before approving the location

1. Compare a plan, a section and the eye-level view. Label features as sourced, estimated or designed. Check landmarks against control points you held back from alignment.
2. Review [motion](motion.md) at junctions, foot and wheel contact, turn direction, spacing between actors and occlusion. Linear interpolation can introduce foot sliding. On a single-shot clip, `python -m filmkit.temporal clip.mp4` flags possible freezes and brightness spikes. Inspect every warning in playback.
3. Register the Blend file, local data and build scripts in the shot's `inputs` or `shared`. Rebuild the Blend file when the source changes. Retain the previous version for comparison.
4. Include © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL and the copyright URL in the credits or description. When the map is a major element, also place a legible credit in a corner of the map. Check the [OSMF guidance for film](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines#TV,_film,_or_video_productions) and separate permissions for imagery, map tiles and photographs.

References and converter behavior were checked on December 30, 2026. Feature availability, names and IDs depend on the snapshot. Use the study for cinematic layout. Engineering measurements require independent sources and verification.
