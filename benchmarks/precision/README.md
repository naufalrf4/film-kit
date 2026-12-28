# Meridian marine compass

Use this 4:5 product shot to compare a turned profile with an imported solid and check type over moving metal. The bezel measures 96 mm across, with an 82 mm opening and a height of 9.7 mm. Blender builds the engraved dial, 72 marks spaced 5° apart, a swinging needle, shaders, lights and camera. The 3D scene needs no fonts, downloaded textures or sound.

The camera covers frames 0–71 at 24 fps, three seconds at 720 × 900. For the [optional title overlay](../../examples/motion/README.md), keep the title within the top 21% of the image and start the specifications at 84% of the image height.

## Build the Blender version

Start in the Film Kit source folder with `blender` on `PATH`. These shell commands use a fresh temporary directory outside the repository. On Windows, create a temporary folder and substitute its absolute path for `$work`.

```sh
work=$(mktemp -d)
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P benchmarks/precision/build.py -- "$work/lathe.blend"
```

## Compare a Forma bezel

This step is optional. Only the bezel crosses the GLB boundary. Both builders use the radius and height samples in [meridian.py](meridian.py). For the local Forma CLI, start a fresh process with the default meter units.

```sh
python benchmarks/precision/meridian.py meridian_a17 > "$work/rim.forma"
forma eval --strict --out "$work/rim.glb" --render "$work/quad.png" "$work/rim.forma"
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
  -P benchmarks/precision/build.py -- "$work/meridian.blend" --glb "$work/rim.glb"
```

For [Forma through MCP](../../docs/guides/forma.md), choose a unique part ID, evaluate the generated source in strict mode, inspect that part and export only its ID to a new GLB.

The profile repeats its first point at the end so the center bore stays open. With Forma 0.4.6, look for `WT=ok NM=0 B=0 g=1`. Both builds check the bounds, the profile landmarks on positive X, the single through-hole and the input metalness and roughness before applying the final shader.

When reusing a catalog GLB, pass `--sha256` followed by the checksum from its receipt. Inspect the object properties `filmkit_source` and `filmkit_genus`, plus `filmkit_sha256` for a GLB import.

## Inspect one frame

```sh
blender -b --factory-startup --disable-autoexec "$work/lathe.blend" -t 2 \
  --python-exit-code 1 -P modules/blender/tools/preflight.py -o "$work/lathe-" -f 36
```

For the imported version, repeat with `meridian.blend` and a new output prefix. Reopen both scenes without Forma or the GLB to check portability. Compare the rim highlight, needle shadow, engraving and title clearance at the same scale. Inspect frames 0 and 71 for the limits of movement. Use a short moving interval to judge fine-line flicker and how the needle settles.
