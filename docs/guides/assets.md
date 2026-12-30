# Choose assets, document rights and check dependencies

Start in the project created by `python -m filmkit new`. These examples use Python 3.11 or later and relative paths. Substitute your own files and permission records. On Windows, if the Python launcher is `py`, replace `python` with `py -3`. Use `/` in JSON paths and preserve capitalization.

| Location | Purpose |
|---|---|
| `../asset-catalog` | A local library shared across films. Each package has a `record.json` and SHA-256 fingerprints. Choose a location outside the repository on a filesystem that supports hard links. |
| `assets/SOURCES.md` | A readable account of the source, creator, permissions, modifications, version, intended use and shots. Retain any license evidence you can archive. Protect personal documents separately. |
| `assets/manifest.json` | A machine-readable inventory of versions. Each entry ties project files to usage rights, dependencies and credits. |
| `film.json` and `config/audio.json` | Identify the shots or sounds that use an asset ID. After adding a file to the catalog, register it with the film. |

## Choose for the shot

1. Record real-world dimensions, maximum screen size, camera distance, silhouette, poses, interactions, light direction and reflections. Decide whether you need a rig, interior, variants, UVs or close-up geometry. Search your existing library first.
2. Match the source page to the creator and file version. Record the access date, evidence of permission, media restrictions, territory, term, modification rights, attribution, worker upload rights and permission to hand over source files. Defer any use you cannot confirm. Review likeness, voice, trademark and music rights separately.
3. Open a working copy from a trusted source. Check units, axes, origin, pose, object count, linked textures and scale against a known reference. Compare through the shot camera before fetching a larger version. Follow the [look and portability checks](look.md).
4. Keep the original. Copy selected working files into `assets/models`, `assets/textures`, `assets/hdri`, `assets/fonts` or the appropriate media folder. Avoid symlinks, absolute paths, `..` and names that differ only in case in the manifest. Keep large assets out of Git.

The following local example assumes your team already has `platform-v1.blend` and written permission to use it.

```sh
python -m filmkit.assets assets model "platform"
python -m filmkit.catalog add ../asset-catalog assets/models/platform-v1.blend --source "Platform set model v1" --author "Art department" --license "Written permission for the platform set"
python -m filmkit.catalog list ../asset-catalog "platform"
python -m filmkit.catalog verify ../asset-catalog
```

`filmkit.assets` matches all search words against filenames and relative paths, skipping hidden files and symlinks. Local categories are `model`, `texture`, `sound`, `motion`, `font` and `plate`. `catalog add` copies a single file. Include `--kind motion` on that command when adding an FBX as motion data. Choose a self-contained GLB or a Blend file with packed resources. A local glTF that relies on separate buffers or textures may be rejected. Keep credentials and URLs with queries or fragments out of source references.

`list` returns a count and up to 12 matches. `verify` reads every file again. Importing identical content reuses the package. Different versions can share identical data through catalog hard links. Never edit the catalog files in place. If verification fails, stop using the affected version, restore it from a trusted source in a healthy catalog and compare hashes.

## Search Poly Haven

[Poly Haven](https://polyhaven.com/license) releases its assets under CC0 and does not require asset credits. Keep the creator and source in your project records. [CC0](https://creativecommons.org/publicdomain/zero/1.0/) leaves third-party trademark, publicity and privacy rights in place. For other assets under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), retain the required attribution, license link and description of changes.

The first two commands contact the [Poly Haven API](https://polyhaven.com/our-api). `search` retrieves metadata for one category and filters keywords locally. `fetch` displays the proposed files, creator and size for [Concrete Floor 01](https://polyhaven.com/a/concrete_floor_01). Run the last command only when you have permission to download.

```sh
python -m filmkit.catalog search texture "concrete floor"
python -m filmkit.catalog fetch ../asset-catalog concrete_floor_01
python -m filmkit.catalog fetch ../asset-catalog concrete_floor_01 --download
```

- `texture` selects 1k JPEGs for base color, roughness, OpenGL normals and metallic where available. For close-ups, try `--resolution 2k --texture-format png`. `--height` replaces the normal map with a height EXR. Keep the same options for inspection and download.
- `hdri` retrieves an EXR. `model` retrieves glTF and its listed buffers and textures. Preserve the directory structure. The default download limit is 128 MiB per package. Check your needs before changing `--max-mib`.
- In Blender Python with the project loaded, `filmkit.catalog.pbr_maps(Path(folder))` checks a Poly Haven texture package and returns paths by map function. Use the `folder` value from the catalog result. Check `dimensions_mm` in `record.json` when available.

## Connect a version to a shot

Suppose the platform model needs one floor texture. Calculate the file hashes after the last copy. Run this Python snippet from the project root.

```python
from pathlib import Path
from filmkit.records import hashes

root = Path.cwd()
print(hashes(root, ["assets/models/platform-v1.blend", "assets/textures/floor-v1.png"]))
```

This sample `assets/manifest.json` assumes permission for **both** files in practice and production. Replace the two SHA placeholders with the corresponding 64-digit hexadecimal hashes. Preserve other entries when updating a manifest.

```json
{
  "version": 1,
  "assets": [
    {
      "id": "set-platform-v1", "version": "1",
      "source": "Platform set model v1", "author": "Art department",
      "license": "Written permission for the platform set", "credit": "Platform model by the art department",
      "use": ["study", "production"],
      "files": {"assets/models/platform-v1.blend": "SHA256_MODEL"},
      "depends": ["floor-v1"]
    },
    {
      "id": "floor-v1", "version": "1",
      "source": "Floor texture v1", "author": "Art department",
      "license": "Written permission for the floor texture", "credit": "Floor texture by the art department",
      "use": ["study", "production"],
      "files": {"assets/textures/floor-v1.png": "SHA256_TEXTURE"}
    }
  ]
}
```

Add `"assets": ["set-platform-v1"]` to the `platform` shot. Include both paths in `inputs` alongside the other visual sources. `depends` brings in the texture ID transitively. `inputs` connects file changes to the render plan. Use `shared` for film-wide 3D inputs and link the necessary IDs in each shot that uses them. IDs may contain lowercase letters, digits and hyphens between words. Each file path can have only one active asset owner. Avoid circular dependencies.

| Context | What to record |
|---|---|
| Embedded model, rig, shader or instance | Link the source ID in `assets` even after packing the Blend file. List the code, scene, camera, driving data and other dependencies that affect pixels in `inputs`. Film Kit cannot infer every object's origin from the scene. |
| Artwork and typography | Register IDs for `layers` media and `design` dependencies. A system font needs a licensed project copy with the same hash. In Studio, overlay-only media are checked at `compositing/ID`. Scene assets also affect `assets/ID`. Creator checks both at preview submission. |
| Sound | In `config/audio.json`, include IDs in `audio_assets` for the `audio` master or every cue file in `mix`. Review recording rights and usage at Creator `preview` or Studio `sound`. |
| Cache, data and references | Keep input versions and ownership records for proxies, JSON data, references and simulations. Automatic visual media checks skip `.py`, `.md`, `.txt` and most `.json` files. Explicitly register any licensed dependencies those files imply. |

## Keep the exact font files

Before archiving a study or film, identify the fonts used by each shot on the machine that composed the images. Run this read-only snippet from the film project root.

```python
from pathlib import Path
from filmkit.graphics import dependencies
from filmkit.plan import fingerprint, read

root = Path.cwd()
spec = read(root)
for shot in spec["shots"]:
    if "design" in shot:
        for name in dependencies(root, spec, shot):
            font = Path(name)
            if font.is_absolute() and font.suffix.lower() in {".ttf", ".otf", ".ttc"}:
                print(shot["id"], font, fingerprint(font))
```

Check the name, style and version against the license before copying. For the compass exercise, keep a copy of the chosen font and the SIL OFL text in `assets/fonts/`. Record the file hash and permission evidence in the manifest. Link the ID in `assets` on every shot that uses the font. The `study` permission covers practice only. On the recovery machine, check that Fontconfig finds the same version, compare hashes again and inspect line breaks. Restoring an archive does not install fonts.

## Check permissions and credits

In Creator, run `python -m filmkit.gates status preview` to see picture and sound requirements. In Studio, use the commands below with your shot ID. `requirements` and `blocked_by` identify missing media or decisions. Unknown IDs, cycles, changed hashes and unsuitable permissions can stop processing earlier.

```sh
python -m filmkit.gates status assets/platform
python -m filmkit.gates status compositing/platform
python -m filmkit.gates status sound
python -m filmkit.gates impact
```

Use this Python API to check selected files and preview the credits without creating an archive. Choose `study` for Quick practice, `production` for Creator and Studio, or `redistribute` to check the right to share source assets. These permissions are independent. Record only uses covered by your evidence.

```python
from pathlib import Path
from filmkit.plan import read
from filmkit.registry import inspect

root = Path.cwd()
report = inspect(root, read(root), purpose="production")
print(report["files"], report["credits"])
```

Check the list against the sources, composite and credits actually legible after encoding. The `credit` field does not draw credits on screen. An internal record alone cannot establish legal permission. For a revision, create a new version, compare `plan --since` with the original snapshot and follow the [approval workflow for your mode](../workflow/modes.md). Retain previous evidence for [archive recovery](../workflow/archive.md).

## Import a PNG sequence from an editor

This example uses a **24 fps** edit with 48 images from `take-00127.png` through `take-00174.png`. Check permissions, starting number, original frame rate, even dimensions and square pixels. Choose a new destination folder.

```sh
python -m filmkit.plates assets/references/take-00127.png plates/door --count 48 --fps 24
```

The importer checks continuity and format, copies the sequence starting at `000000.png` and records each image hash in `plates/door/plate.json`. Register `plate.json` and its own SHA-256 hash in the `door-v1` entry. Reference that ID on the shot.

```json
{"id":"door","beat":"The cafe door closes.","plate":"plates/door","assets":["door-v1"],"in":0,"out":48}
```

`out` is exclusive. Use `plate` on this shot and omit Blender `inputs`. Resolution and frame rate must match `config/visual.json`. Playing a 30 fps source at 24 fps without interpolation extends its duration by 25 percent. Check movement and sync. `preview` uses the sequence when no proxy is present. `finish` checks hashes. Import revisions into a fresh folder. A plate change enters the compositing plan without a new 3D render.

## Light a studio scene from an existing library

Run this exercise from the **kit source root** only. Use `examples/library.py` if your catalog already has the 1k packages for [Dirty Football](https://polyhaven.com/a/dirty_football) by Rohit Seervi, [Studio Small 08](https://polyhaven.com/a/studio_small_08) by Sergej Majboroda and [Metal Plate](https://polyhaven.com/a/metal_plate) by Rob Tuytel. The texture package needs `--texture-format png --height`. Use one version per filename and a fresh output path.

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P examples/library.py -- ../asset-catalog ../studio-v1.blend
blender -b --factory-startup --disable-autoexec -t 2 ../studio-v1.blend --python-exit-code 1 -P modules/blender/tools/preflight.py -o ../studio-v1- -f 12
```

The script checks the ball's dimensions, places its lowest point on the plate and creates a 24-frame camera move. The second command reopens the scene and renders one 320 × 320 CPU frame. Inspect the seams, contact shadow and plate texture in `studio-v1-0012.png`.
