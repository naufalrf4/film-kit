# Animate characters, crowds and vehicles

Work from the film project root. Decide what triggers the action, when the character's weight shifts and when the motion settles. Record each character's intent in `shots[].acting`. Lock the [camera](camera.md) to compare silhouettes, contacts and screen direction. Use meters, Z up and local frames in `[first, stop)`. At 30 fps, `[0, 75)` spans 75 frames or 2.5 seconds.

| System | Orientation and units |
|---|---|
| `Biped` character | Rest pose faces −Y. The character's left is +X. `heading`, stride phase and hand rotation use radians. |
| `crowds.cast` instances | Models face +Y. Routes use world coordinates and Z rotation in degrees. |
| Cars | Forward is +Y and right is +X. Distance uses meters, speed uses m/s and wheel rotation uses radians. |

## Choose a rig and motion source

- For straight walks, standing poses and simple gestures, use a copy of a clothed deformation rig with proportions close to a 1.65 m adult. `Biped` orients the torso and head through bone rotations (FK) and solves two-bone chains toward wrist or ankle targets (IK). Targets beyond reach are clamped to limb length. Check the hand's distance from the prop after solving the pose.
- For runs, jumps, lifting, stairs, complex turns, contact between characters or close-ups of hands, choose a rig with dedicated controls or licensed motion capture retargeted to the destination skeleton. Check foot plants, weight distribution, fingers and cloth separately. See [Anatomy and animation](../../knowledge/disciplines/rig-animation.md).
- `Biped` keys the torso, head, limbs, clavicles and recognized fingers. Its eye channels are `blink_left`, `blink_right`, `look_left`, `look_right`, `look_up` and `look_down`. Preserve a copy of any existing performance. Start a new action on a duplicate ready for posing. The jaw bone and custom artist channels remain separate. Add [speech articulation](face.md) after the body movement. Test third-party adapters separately because their bone lists can differ.
- For a retargeted action, use `play_action` from `modules.blender.characters.rig`. For example, `strip = play_action(armature, action, 10, source_fps=24, fps=30, repeat=2)`. It requires a single object slot and `pose.bones` curves. The helper adds an NLA strip to an armature with no existing animation and sets the timing. Check bone names, axes and rest pose. Inspect the loop seam and avoid counting hip travel twice when adding a root path.

## Prepare a character

1. Use a copy of an unparented armature with no actions, NLA strips or competing constraints on the deform bones. Apply transforms so scale is one and rotation is zero. Match the hierarchy and axes of a MakeHuman-style rig.
2. Provide `spine_01` through `spine_03`, `neck_01`, `head` and pairs of `upperarm`, `lowerarm`, `hand`, `thigh`, `calf` and `foot` with `_l` and `_r` suffixes. Shoulder movement requires an unconstrained `clavicle_l` or `clavicle_r` as the upper arm's parent. Each finger needs its own bones.
3. Combine the shoes into one single-user mesh with an Armature modifier pointing to this rig. Preserve rest-pose coordinates, left foot on +X, `foot_l` and `foot_r` groups and stable vertex order. `walk` and `stand` rewrite bone weights in the bottom 46 mm of each shoe. Check thick soles and clothing hems before proceeding.

### Two options for the platform shot

Add this snippet to your project's Blender script. Call `platform_action(armature, shoes)` for a raised hand or `platform_action(armature, shoes, walking=True)` on a fresh copy for a walk. The example uses frames 0 through 74 at 30 fps. Adjust the timing to your shot and the hand targets to the size of your rig.

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import filmkit
from modules.blender.characters.gesture import Gesture
from modules.blender.characters.human import audit_walk, stand, walk
from modules.blender.characters.performance import Performance
from modules.blender.characters.rig import Biped

def platform_action(armature, shoes, *, walking=False):
    actor = Biped(armature, shoes)
    cue = Performance(
        0, 75, 30, seed=17,
        gaze=[(7, 0.7, -0.2), (45, -0.2, 0.5)],
        shifts=[(15, 0.75), (48, -0.3)],
    )
    if walking:
        root = walk(actor, (-1.5, 0), 1, 0.48, 30, 75,
                    speed=1.22, cadence=1.05, performance=cue)
    else:
        rest = ((-0.24, -0.145, 0.94), (0.1, -0.25, -1), -0.1, 0.38, 0)
        hand = Gesture([
            (0, *rest),
            (28, (-0.133, -0.26, 1.17), (0.4, -0.85, 0.29), 0.4, 0.14, 0.1),
            (62, *rest),
        ])
        root = stand(actor, (0, 0), cue, right_hand=hand)
    return audit_walk(root)
```

- `Performance` uses absolute frame numbers within the shot range. Positive gaze values point to the character's left and upward. Keep the same seed when comparing revisions. Check the sequence of eye, head and body movements. For expressions and lip sync, see the [facial performance guide](face.md).
- Each `Gesture` key contains a frame, wrist XYZ in rig space, a finger direction vector, twist, curl from 0 to 1 and shoulder lift from −0.45 to 0.45 radians. Give at least two poses in time order. Add an intermediate direction if the fingers turn nearly 180°. For a held prop, check the grip and thumb position between frames.
- In `walk`, `direction=1` moves toward +X and `-1` toward −X unless you set `heading`. `cadence` counts complete two-foot cycles per second. The helper accepts 0.65 to 1.35 cycles per second and a stride length of 0.65 to 1.45 m, calculated as `speed / cadence`. Match `first`, `stop` and fps to `Performance`.

### Read the foot contact audit

`audit_walk` measures the average XY position of the deformed sole and its lowest Z point relative to a single `ground` plane. Read `issues`, `max_slip_m` and `max_ground_error_m`. The default thresholds are 8 mm of cumulative drift from the start of a plant and 5 mm of height error. The audit also checks penetration during the swing. Inspect heels, toes, joints and cloth yourself. On uneven ground, compare each foot target with the local surface.

`landings` lists the start of each new plant. A foot planted on the first frame produces no automatic sound. After the audit is clear, generate suggested cues from licensed local [audio](audio.md) samples. Replace the root name, shot ID and file paths with your own. Review sync and timbre before adding cues to the mix.

```sh
blender -b --factory-startup --disable-autoexec shots/platform/walk-v1.blend -t 2 --python-exit-code 1 -P .filmkit/modules/blender/tools/footsteps.py -- Rani platform reviews/steps-v1.json audio/sfx/step-a.wav audio/sfx/step-b.wav --prefix rani
```

## Stage a crowd

Use `load_collection`, `place` and `crowd` from `modules.blender.crowds.cast` with trusted local collections that walk in place. A `place` route contains `(frame, x, y, z, yaw_degrees)` with increasing frames and continuous angles. Vary phase, speed and wardrobe. `crowd` distributes actors along one line moving in the same direction. `end` limits the initial distribution. Leave room for movement beyond it. Check collisions, repeated faces, occlusion and sliding feet. Use `place_lod` to choose a single level of detail for the entire shot based on [screen size](look.md).

## Turn a GIS route into a traffic queue

Choose a level road segment from the [GIS conversion](city.md). Verify its ID, access, width and direction. Measure distance from the start of the route after rounding its bends. This example assumes a straight 80 m segment, 24 fps and 240 frames. Run it after the import setup above. `cars` and `wheels` are dictionaries keyed by `lead` and `tail`, containing car roots and wheel lists respectively. `walkers` contains pedestrian objects at the same street level.

```python
from modules.blender.traffic.routes import Crossing, Route, Vehicle, queue
from modules.blender.traffic.traffic import audit_cars, follow

def queue_traffic(path, cars, wheels, walkers=()):
    route = Route.from_path(path)
    vehicles = {"lead": Vehicle(13, 8, 7), "tail": Vehicle(4, 9, 5)}
    traces = queue(route, vehicles, 0, 240, 24, crossings=[Crossing(35, 0, 172, width=3)])
    for name, samples in traces.items():
        follow(cars[name], wheels[name], route, samples, tire=0.318)
    return audit_cars(cars.values(), 0, 240, pedestrians=walkers)
```

1. `Vehicle(start, cruise, speed, length)` places the center of the car at the starting distance and specifies cruise speed, initial speed and length. The default length is 4.6 m. `Crossing` keeps the front bumper behind the 35 m mark during `[0, 172)`. At frame 171, the lead car's center is stopped at 32.7 m. If braking starts too late, move the cue earlier or lower the initial speed.
2. `Route.from_path` handles `oneway=-1`. On a two-way road the default offset is one quarter of the road width to the left. Use `reverse=True` for opposing traffic. At a junction, `Route.from_chain([(road_a, False), (road_b, True)])` reverses the second segment if it is two-way. Check that the chosen ends meet and set the offset where traffic direction changes. The default lateral acceleration limit of 2.1 m/s² slows cars before bends.
3. Put each wheel's origin on its axle. Parent wheels directly to the car root, use XYZ Euler rotations and set scale to one. Avoid animated parents above the root. `lamps` accepts brake lights with separate light data for each vehicle. `body` accepts a separate child chassis for body lean.
4. For a roundabout, use `lane` and `animate` from the same module as `follow`. Match speed and `variation` within each lane. Each tire has its own steering angle and distance traveled. The default route runs clockwise with no entrances or exits.
5. `audit_cars` checks oriented rectangular footprints in the XY plane, axle height and tire rotation. The default tolerances are 8 mm of rolling distance per frame interval and 5 mm of height error. One set of car dimensions applies to the whole fleet. Audit bridges separately from the roads below. Check actual meshes and motion between frames at close clearances.

## Seat a driver and check the grip

Call `seat_driver(driver, car, glance=[(0, 0), (32, 0.16), (52, 0.02)])` from `modules.blender.characters.human` on a separate `Biped`. Position the seat with `seat`. Use the same `wheel`, `radius` and `tilt` values for the pose and for `audit_driver(driver.root, driver_skin, first, stop, details=True)` from `modules.blender.vehicles.grip`.

The steering wheel rim must be a separate connected component in the unit-scale car mesh with outward-facing normals. Preserve skin topology and weights for the palm and every finger. The audit compares the deformed skin with the rigid rim from the first frame. `max_gap_m` covers the palm, thumb and two nearest fingers with a 4 mm threshold. `max_region_gap_m` includes fingers that spread away from the wheel. The `max_penetration_m` threshold is 3 mm. Check palm orientation, cuffs and grip through the main camera. For a turning wheel or shifting grip, animate both sides of the contact and measure again.

## Review motion

Play a single-shot clip at the target frame rate. For a clip starting on the shot's first frame, video frame number equals source frame minus `in`. Mark contacts, changes of direction and extreme poses. Compare both sides of the cut with neighboring shots.

```sh
python -m filmkit.sheet renders/previews/platform-v1.mp4 reviews/platform-motion-v1.png --mark 27 --mark 28 --mark 29
python -m filmkit.temporal renders/previews/platform-v1.mp4
```

In Creator, review motion through the proxy in `preview` and link [facial evidence](face.md) per shot. In Studio, check `python -m filmkit.gates status animation/platform`. In Quick, use the results to refine the exercise. See the [workflow for each mode](../workflow/modes.md).

Inspect freeze and brightness warnings yourself. Retain clips, reports, corrections and notes on anything still untested. Register the Blend file, build scripts, motion data and targets in `inputs` or `shared`. Record versions and permissions for rigs, wardrobe, props and motion capture in `assets/manifest.json`. Reference [asset](assets.md) IDs in `shots[].assets`. For dialogue, include a face report for every speaking role. Only an authorized reviewer can record the [review decision](review.md).
