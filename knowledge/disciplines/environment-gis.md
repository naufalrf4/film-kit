# Building a location from maps and field observations

Check orientation, scale and elevation against independent references. Design buildings, streets, planting and drainage as parts of the same place. If viewers follow someone from a bus stop to a train platform, the route should make sense both at street level and from the air.

## Track the evidence for each feature

A geographic information system (GIS) connects geometry with attributes and location. A building footprint tells you where the structure meets the ground. You need other evidence for roof height, entrances and accessible routes. Give each feature one of three labels in your notes.

| Status | Example | Record |
|---|---|---|
| Sourced | A rail alignment from a map snapshot, a column height from a measured drawing | ID, date, coverage, units, permission and accuracy where available |
| Estimated | Height inferred from the floor count, a doorway located from an oblique photo | Formula, comparison reference, uncertainty and effect on the shot |
| Designed | An extra kiosk, background trees, reflections from lamps | Artistic reason and boundaries of the area open to change |

## Maps and elevation

A *coordinate reference system* (CRS) defines how to interpret coordinates. A *datum* provides the reference for position or height. Vector data stores points, lines and polygons. A raster lays samples out on a grid. Cell resolution describes sample spacing. Check positional accuracy separately. For each digital elevation model (DEM), find out whether it represents bare earth or includes buildings and tree canopies. See the [USGS definition of a bare-earth DEM](https://www.usgs.gov/faqs/what-a-digital-elevation-model-dem).

A **parcel** is a plot of land. A **building footprint** is the part occupied by the structure. A **block** groups parcels between streets. A *network* shows which points connect. A *section* shows height and clearance. Paths that appear to touch in plan may sit on different levels in section.

## From geographic coordinates to meters

[GeoJSON RFC 7946](https://www.rfc-editor.org/rfc/rfc7946.html#section-4) specifies WGS84 longitude followed by latitude in degrees, with optional ellipsoidal height in meters. The length of a degree of longitude varies with latitude. Choose an origin close to the action and save the transform alongside the source data. In a local east-north-up (ENU) system, X points east, Y north and Z up. [PROJ](https://proj.org/en/stable/operations/conversions/topocentric.html) explains conversion from geocentric coordinates and the role of the origin.

**Film Kit limits.** `filmkit.geo` approximates XY on a local plane and rejects points farther than 5 km from the origin. Input Z coordinates do not generate terrain. Staying within 5 km gives no guarantee of survey accuracy. For a large area or an intercity route, choose a suitable regional projection, split the area into tiles and align shared points along the boundaries. Retain the original coordinates so you can repeat the transform.

Before combining ellipsoidal heights from a global navigation satellite system (GNSS) receiver with elevations relative to sea level, identify the vertical datum and local [geoid](https://oceanservice.noaa.gov/facts/geoid.html) model. If those references are unavailable, give heights relative to a local benchmark such as the platform floor.

Indonesia's Geospatial Information Agency, BIG, [documents DEMNAS](https://big.go.id/content/produk/demnas) at a spacing of 0.27 arcseconds with the EGM2008 vertical datum. Near the equator that is roughly 8 m between samples. Use it to read the landform. A curb or a single stair riser needs a more detailed section or measurement.

## Lay out the site, architecture and landscape

1. **Observe the site.** Record the date, time, camera direction and weather. Find two views of each major landmark. Mark the horizon, openings, objects of known size and hidden areas. Distinguish measurements from estimates based on perspective.
2. **Build the terrain.** Check missing values, row and column spacing, rotation and pixel centers in the [GDAL raster transform](https://gdal.org/en/stable/tutorials/geotransforms_tut.html). The `relief` function in `modules.blender.environment.terrain` expects a uniform grid in meters with the southern row first. For a north-up raster starting in the northwest, reverse the rows and align the origin to the center of the southwestern sample. Reproject rotated grids and grids in degrees before this step.
3. **Read the street network.** Place blocks, roads, railways, pedestrian routes and transfer points. Trace traffic direction and access from both ends. Distinguish shopfronts, the clear walking path, street furniture and the curbside zone using [NACTO's sidewalk zones](https://nacto.org/publication/urban-street-design-guide/street-design-elements/sidewalks/sidewalk-zones/). Check widths and local practice against site references.
4. **Construct the buildings.** Check setbacks, the relationship of the ground floor to the street, column rhythm, roof spans, joints and gutter drainage. Divide background façades into stories and repeating bays. [Esri's façade rules](https://doc.arcgis.com/en/cityengine/latest/tutorials/tutorial-7-facade-modeling.htm) illustrate that subdivision. Model the distinctive features of prominent buildings separately.
5. **Design the outdoor spaces.** Follow slope, moisture, shade, maintenance patterns and room for canopy growth. Group plants by function. Keep access to stops, doors and drains clear. The [EPA describes vegetated swales](https://www.epa.gov/green-infrastructure/types-green-infrastructure) as shallow channels that slow runoff. Show flow direction, inlets and overflow wherever the camera sees them.
6. **Check through the camera.** Compare eye height, rooflines and occlusion in motion. Test buildings reflected in puddles and shadow direction for the time of day. Instance repeated trees with stable IDs. Add detail where [motion and reflections](modeling.md) reveal it.

## Local planning and culture

**Planned and built features.** Use [Smart RDTR Jakarta Satu](https://jakartasatu.jakarta.go.id/geoportal/layanan/smart-rdtr/peta) to read Jakarta's spatial plans. Compare dated photographs and operator records to establish what existed when the story takes place. Mark transfers, waiting areas, service routes and limits of public access. Walk the street → sidewalk → door → stairs → platform route at the character's pace. If the cut is too short, signal a time jump or start the shot farther along the route.

**Architecture and landscape.** Read the sequence and use of spaces before choosing ornament. Draw a section from roof ridge through eaves, threshold and road shoulder to the drain. Trace runoff in the rain and locate shelter. Distinguish sidewalk shade trees, yard planting and waterside vegetation. Check mature canopy width, season, pruning and drivers' sightlines. Zoning alone cannot establish a façade design, plant species or how a building is used at a given hour.

**Cultural accuracy.** [Paragraphs 8–9 of UNESCO's recommendation on the historic urban landscape](https://www.unesco.org/en/legal-affairs/recommendation-historic-urban-landscape-including-glossary-definitions) connect urban form with social and cultural practices. For official Indonesian names, choose a gazetteer from the period, such as the [2023 edition of *Gazeter Republik Indonesia*](https://sinar.big.go.id/detail/referensi/13). Distinguish the official name, the wording on signs at the time and the name residents use in conversation. Check language, reading direction, clothing, activities, opening hours and boundaries of private space with local sources.

For living traditions and restricted spaces, document community sources, what may be recorded or depicted and what remains uncertain. See [points 4–5 of UNESCO's ethical principles](https://ich.unesco.org/en/ethics-and-ich-00866) on consent and customary access restrictions. Leave out unconfirmed sensitive details. In a fictional scene, you can frame a documented public space and identify your interpretation.

### Check observed motion against physics

Use footage with a known frame rate. Measure travel along a plane of known scale. For a small object dropped from rest, neglect air resistance in a first estimate. The [vertical motion equation](https://openstax.org/books/college-physics/pages/3-4-projectile-motion) gives a fall time of `t = √(2h/g)`. From 1.2 m with `g ≈ 9.8 m/s²`, that is about 0.49 seconds or 12 frame intervals at 24 fps. A large discrepancy can point to a scale error, the wrong playback rate or an overlooked initial velocity. For leaves and cloth, compare wind and drag against footage.

**Wheels on a bend.** When a [wheel rolls without slipping](https://openstax.org/books/university-physics-volume-1/pages/11-1-rolling-motion) in one direction on level ground, the distance its center travels is `s = r × |Δθ|`, with the angle in radians. A tire of radius 0.318 m covers about 2 m per revolution. Measure each wheel center along its own path. On a bend, the outside wheel travels farther. Check the direction of rotation separately because the distance formula takes the absolute value.

## Compare map and camera positions

Reserve independent control points in the foreground, middle distance and background. After alignment, calculate each horizontal residual as `√(ΔX² + ΔY²)` and record the signed vertical difference. Check the screen projection error as well. A uniform shift suggests a problem with the origin. Error that grows with distance can indicate scale or rotation. If you adjust the model to fit a test point, it loses its value as an independent check.

**Worked example.** A test point displaced +0.3 m east and −0.4 m north has a horizontal error of 0.5 m. If a 20 m plane facing the camera fills 1,000 pixels, a 0.5 m shift parallel to that plane can show up as 25 pixels. Reproject other points with the shot camera because screen scale varies with depth. Record the largest error, especially near doors and contact points.

## A platform above a road

[MRT Jakarta’s station profile](https://bisnis.jakartamrt.co.id/naming-right) places Blok M between two parks and Plaza Blok M. Use those landmarks to orient the camera. Compare dated photographs with the proposed sightline and verify track height, signage and image permissions separately.

In plan, a rail line crosses a road. Check node connectivity, bridge or tunnel tags and the [meaning of the OSM layer tag](https://wiki.openstreetmap.org/wiki/Key:layer). The number describes vertical order at the crossing. Get the height difference from a section or another benchmark. Draw a longitudinal profile, place the columns and measure vehicle clearance. Move the camera under the viaduct before signing off on the aerial view.

## Problems an aerial view can hide

| Symptom | Where to investigate |
|---|---|
| A three-story building is reported as 9.6 m tall | Check the source attributes. In the absence of a height, `filmkit.geo` estimates 3.2 m per story. If the floor count is missing too, it assumes two stories. |
| A sidewalk floats along one edge | Compare the section with the elevations and datum. The initial road conversion is flat. |
| A building is missing | Review `skipped`. The GeoJSON converter extrudes only simple footprints without holes. |
| Trees move between reverse angles | Keep a fixed distribution in world coordinates and use the same area boundaries across shots. |
| A gate changes name across cuts | Compare operator records and photos from the same year. Lock the spelling, language, color and arrow direction for each gate. |

## Review the location

- [ ] Record coverage, data age, CRS, datum, grid orientation, missing-data handling and control point residuals.
- [ ] Keep a plan, section and eye-level comparison. Check routes, doors, columns, vegetation, runoff and contact of [feet](rig-animation.md) and wheels in motion.
- [ ] Label every important feature as sourced, estimated or designed. Note departures from the real site in the shot record.
- [ ] Check names, signage, activity hours, access restrictions and use of space against the period. Record local contributors' corrections and doubts without disclosing personal information.

Set tolerances from shot needs and source quality. Independent points must fall within them. Reject invented connections between levels, movement through structures and landmarks that shift across cuts. If elevation is unknown, limit claims to the plan view and identify reconstructed features.

## Sources and credits

References were reviewed on December 30, 2026. Planning portals, gazetteers and map snapshots change. NACTO and EPA guidance can help you read the space. Choose dimensions and materials from the location you depict.

Keep separate snapshots, source IDs, dates and usage rights for maps, imagery and photographs. For [OpenStreetMap](https://www.openstreetmap.org/copyright) data, follow the [OSMF guidance for film and video](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines#TV,_film,_or_video_productions). If attribution runs in the end credits or description, include the copyright page address. When the map is a major visual element, also show legible attribution on the map. Check it after encoding. See the [GIS guide](../../docs/guides/city.md) for conversion and inspection in Blender.
