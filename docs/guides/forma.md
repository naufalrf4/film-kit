# Build a precision part with Forma and Blender

Look in the [asset catalog](assets.md) first for a model with the right dimensions and clear usage rights. Use Forma for profiles, holes, joints or clearances you need to measure. Use Blender for [GIS locations](city.md), procedural geometry, instances, rigs, shaders, effects, cameras and rendering. Put titles and logos in [composite layers](graphics.md) so you can revise the text independently.

## Set the dimensions

This exercise uses a brass ring with a 96 mm outside diameter, an 82 mm bore and a height of 9.7 mm. Center the base at the origin with Z up. The 48 mm outer radius and 41 mm inner radius give a 7 mm wall thickness. Save the following recipe as `assets/references/ring.forma` in your film project. All lengths are in meters.

```text
ring_a17 = pipe(0.048,0.041,0.0097,segs=96) | align_z0(0) | mat("Brass",color=(0.83,0.48,0.13),metallic=1,roughness=0.26)
```

## Export just the new part

Choose one of the following methods. Use a new output path and an unused part name. Leave the user's units, scene and checkpoints untouched.

**Forma MCP**

1. Call `inspect({})` to check the session. If `ring_a17` already exists, change the ID in the recipe and all subsequent calls. Use a dedicated session with units in meters. If you are unsure about its state, start a fresh CLI process instead.
2. Pass the recipe text as `code` to `eval` with `strict=true`. Call `inspect({"part":"ring_a17"})`. For this ring, expect `WT=ok`, `NM=0`, `B=0` and `g=1`. The mesh should be watertight, with no nonmanifold or boundary edges and one through-hole.
3. Call `export` with `part="ring_a17"` and a new absolute `path` pointing to `assets/models/ring.glb`. Leave `scene` disabled to exclude other parts.

**Local CLI**

If `forma` is on `PATH`, run this command from the film project root.

```sh
forma eval --strict --out assets/models/ring.glb assets/references/ring.forma
```

[Forma 0.4.6](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/docs/reference/language-and-formats.md) uses Z up and converts the axes for [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#coordinate-system-and-units), which uses Y up and lengths in meters. Blender's importer restores Z up. Check orientation before applying another rotation.

## Pin a version in the catalog

Replace `../asset-catalog` with your catalog location outside the project. Use the actual creator and permissions. The example assumes you made the model yourself.

```sh
python -m filmkit.catalog add ../asset-catalog assets/models/ring.glb --kind model --source "ring.forma revision 1" --author "Props department" --license "Original work made for this film"
python -m filmkit.catalog verify ../asset-catalog
python -m filmkit.catalog list ../asset-catalog ring.glb
```

Choose the `folder` for the approved version. Record the version ID, SHA-256, recipe, authoring tools, permissions and shot ID in `assets/SOURCES.md`. Keep the approval record outside the catalog so you can compare hashes when another copy arrives.

## Verify the dimensions in Blender

Save this script as `check_ring.py` in the film project root. It checks the imported file in memory. When assembling the shot, use the object returned by `solid` before setting its final placement and shader.

```python
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import filmkit
from modules.forma.exchange import solid

folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
receipt = json.loads((folder / "record.json").read_text(encoding="utf-8"))
ring = solid(
    folder / "ring.glb",
    sha256=receipt["sha256"]["ring.glb"],
    bounds=((-0.048, -0.048, 0), (0.048, 0.048, 0.0097)),
    landmarks=[(0.041, 0, 0)],
    genus=1,
    pbr=(1, 0.26),
)
print(ring["filmkit_source"], ring["filmkit_genus"], tuple(ring.dimensions))
```

Replace `../asset-catalog/asset-ID` with the `folder` value you selected. Run this command from the film project root.

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P check_ring.py -- "../asset-catalog/asset-ID"
```

Expect `GLB 1` and dimensions close to `(0.096, 0.096, 0.0097)` m. If import fails, check these four areas.

| Check | What to correct |
|---|---|
| GLB container | Use a local file matching the approved hash, with one node, one mesh and one internal buffer. Export assemblies one part at a time. Add textures and rigs after import. |
| Geometry | Apply modifiers and repair damaged faces, reversed normals or disconnected pieces. `solid` computes genus on a copy of the mesh after merging coincident vertices. |
| Placement | Set one Blender unit to one meter. The default tolerance for XYZ bounds and landmarks is 0.01 mm. Each landmark must coincide with a vertex. On asymmetric parts, choose features that distinguish front from back. |
| Material | Use one connected Principled BSDF with Metallic 1 and Roughness 0.26 and no texture inputs on those two channels. These values are specific to the practice ring. |

Outer bounds and a single landmark leave much of the profile and joint clearance unchecked. Add measurement points at lips, grooves and contact surfaces. Rotate the assembly through its range of motion and inspect gaps, intersections and edge highlights through the camera.

## Work without Forma

Use a verified GLB from the catalog. If no suitable version exists, supply a zero-argument Blender function that adds exactly one object. Call `solid(None, build=build_ring, ...)` with the same `bounds`, `landmarks`, `genus` and `pbr`, omitting `sha256`. If you supply a GLB path, a missing, corrupt or changed file stops the build. Choose the Blender path explicitly.

The ready-to-run example in the **kit source** builds the Meridian compass without Forma. Its stepped profile differs from the practice ring. Choose an unused output name in your working directory.

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P benchmarks/precision/build.py -- ../meridian.blend
blender -b --factory-startup --disable-autoexec ../meridian.blend -t 2 --python-exit-code 1 -P modules/blender/tools/preflight.py
```

To compare the Forma route, generate the matching profile with `python benchmarks/precision/meridian.py meridian_a17`. Save the output as a fresh recipe and export the GLB. Pass `--glb` and `--sha256` after a new output path in the build command. The practice ring GLB has the wrong profile for Meridian.

## Before sending to a worker

Register the Blend file, recipe, script and local visual inputs that affect the shot. After a design change, export a new version and rebuild the Blend file. Pack resources, reopen the file and run `.filmkit/modules/blender/tools/preflight.py` from the film project root. For this example the [worker](farm.md) needs only the self-contained scene. It can run without Forma or the original GLB. Inspect a still at delivery size and a short clip for flickering highlights or parts passing through each other.

References were checked on December 30, 2026. The exchange workflow was tested with Blender 5.3.0 and [Forma 0.4.6](https://github.com/wrong-nebula/sculta/releases/tag/v0.4.6). See the [CLI and MCP commands for that version](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/README.md) and the [GPL-3.0-or-later license for forma-3d](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/package.json). Film Kit does not bundle the Forma engine. Check rights to the design and model inputs separately.
