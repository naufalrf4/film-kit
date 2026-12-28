# Replay a falling die from a portable bake

This study gives Blender one moving rigid body and one stationary collision surface. Each bake solves the drop, bounce and spin once. The render process reads position and orientation from keyframes in `cast.blend`. The reference setup uses Blender 5.3.0.

## Compare two independent processes

Run from the Film Kit source folder with the same Blender build on the same machine. This shell example creates two separate outputs. On Windows, choose two unused destination paths and compare the three JSON files with `Get-FileHash`.

```sh
set -e
work=$(mktemp -d)
for run in a b; do
  blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 \
    -P benchmarks/simulation/build.py -- "$work/$run"
done
for name in setup.json poses.json simulation.json; do
  cmp "$work/a/$name" "$work/b/$name"
done
blender -b --factory-startup --disable-autoexec "$work/a/cast.blend" \
  -t 2 --python-exit-code 1 -P modules/blender/tools/preflight.py \
  -P benchmarks/simulation/check.py -o "$work/preview-" -f 0,6,12,31
```

Expect byte-identical setup, pose samples and bake receipts. The binary `.blend` files can differ. Look for `RIGID REPLAY` with 36 frames and one dynamic object. Inspect the four 256 × 320 Cycles CPU frames for the fall, contact, rebound and resting position. At frame 31 the center of the die should be about 0.14 m above the surface.

## Adapt the bake to a different shot

1. **Prepare a disposable solver scene.** Apply scale to local meshes. Remove parents, constraints, modifiers, shape keys and animation on the bodies. Use dynamic active bodies and stationary passive colliders. The sample die uses a `BOX` collision shape. The rounded corners and ivory pips affect the picture.
2. **Declare the inputs.** Give `rigid.capture` a list of project-local files in `inputs`. The example records gravity, shapes, initial poses, solver settings, seed and script hashes in `setup.json`. The seed controls the starting orientation and the order of playback checks. Regenerate the inputs and bake after changing a scene builder or parameter.
3. **Capture in order.** Start a fresh in-memory cache on solver frame 1. In this shot, solver frames 1–36 map to local frames −4 through 31. The four warm-up frames keep the solver away from frame zero. The visible range is `[0,32)` at 24 fps.
4. **Bind the replay.** Restore the initial pose, then remove the rigid bodies and their world from the playback scene. `rigid.bind` verifies the bake evidence and geometry, writes three location channels and four quaternion channels per frame, then samples poses in shuffled order before setting `scene["filmkit_simulation"]`.
5. **Reopen and audit.** Run `rigid.audit` with the source cache on the machine that made it. The worker checks the bake identifier with `verify_bake`. The keyed scene and identifier travel with the job. Keep the JSON files in the project so changes to inputs or samples are caught before dispatch.

The audit compares each integer frame with a component tolerance of `1e-5` and checks linear interpolation. Inspect subframe contact separately when motion blur is enabled. This exercise covers rigid bodies on one build and machine. It makes no reproducibility claim for other solvers, Blender versions or hardware.
