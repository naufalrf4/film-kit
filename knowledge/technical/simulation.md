# Repeatable simulations and interactions

Decide which movements depend on the previous state, direct the contacts that matter to the story and prove that you can read the result in any frame order. Keep a motion clip and a record connecting the action, effect sources and output for each frame.

## Start with what we need to see

Write down the cause, instant of contact and visible consequence. Lock those three beats before adding particles. Decide what drives what. A tire can push water aside without the water affecting the vehicle's speed. If an object floats and the water surface determines its movement, simulate that two-way interaction or animate the object first and test the fit.

| What the shot needs | First approach | When to add complexity |
|---|---|---|
| A lamp reflection trembling in a distant puddle | Animate surface normals and control the glints. | The water silhouette changes, a reflected foot breaks up or spray reaches an actor. |
| Rain crossing a beam of light | Scatter drops with stable IDs, plausible paths and lifetimes. | Drops must stop at the roof, drip from cloth or trigger ripples. |
| A character stepping back as a board falls | Key the pose, release, main impact and reaction. | Several objects knock one another over or pile up. |
| A jacket moving in the wind | Animate the main shape and hold the collar and cuffs. | Folds interact with an arm, bag or torso. |
| Humid air on a platform | Use a bounded, static volume with side lighting. | Smoke has to curl through an opening door or trail behind a vehicle. |

In [the water work on *Moana*](https://www.disneyanimation.com/publications/moana-performing-water/), Frost, Stomakhin and Narita combined procedural animation with directed simulation. Apply that choice of scale to your own shot. Establish the main shape the audience sees, then use small details to explain its interactions.

## Why the time step matters

For a body subject to a net force, acceleration follows `a = F / m`. Its next velocity and position depend on the current state, forces and contacts. A *solver* computes how the state evolves. *Substeps* divide the time covered by one frame. *Iterations* repeat the solution of contacts or constraints within a step. [Blender's Rigid Body World](https://docs.blender.org/manual/en/5.3/physics/rigid_body/world.html) distinguishes the two controls.

At roughly constant relative speed and normal time scale, estimate travel per step as `v / (fps × substeps)`. The tip of a board moving at 6 m/s at 24 fps travels 25 cm in one frame. Even four substeps leave 6.25 cm per step. The tip could skip a thin barrier. Check the rotating tip's path and the collider's thickness and shape, then shorten the step. If a stack keeps shaking despite contacts being detected, check initial overlaps and solver iterations. The estimate flags risk. Inspect the result to confirm the collision.

### Rigid bodies and fracture

1. Set the scale in meters, gravity, mass based on dimensions and material, center of mass, friction and restitution. Use simple collision shapes that approximate the silhouette at contact. Test free fall, sliding and stopping before stacking objects.
2. Design large fracture pieces along the grain or weak points. Hold connected pieces together with [breakable constraints](https://docs.blender.org/manual/en/5.3/physics/rigid_body/constraints/introduction.html). Test the joints and breaking threshold with light and heavy impacts. Check that nothing breaks before the trigger.
3. Choose when control passes from keyframes to dynamics. Match position and instantaneous velocity to prevent a jump. Bake the large pieces first. Use impact times and positions to drive dust, small debris and sound.

On [the dam sequence in *Frozen 2*](https://www.disneyanimation.com/publications/deconstructing-destruction-making--breaking-frozen-2s-dam/), Tollec and colleagues planned destruction events during layout so characters could react to the dynamics. Use that order when the reaction carries the shot.

### Cloth and hair

- Lock body animation and collision surfaces. Start in a pose free of intersections. Pin cloth at sewn attachments. Distinguish resistance to stretch, shear and bending. Try one step, a shoulder turn and a sudden stop.
- Increase time resolution before inflating collision margins. Enable self-collision where the camera sees folds interacting. Look for ballooning, trapped folds and vibrating edges. [Blender's cloth collision guide](https://docs.blender.org/manual/en/5.3/physics/cloth/settings/collisions.html) and [Bridson, Fedkiw and Anderson](https://graphics.stanford.edu/papers/cloth-sig02/) explain the relationship between thickness, contact and friction.
- Bind hair roots to the scalp. Animate a few guides, then generate follower strands. Check growth direction, the lag at the tips during a turn and contact with ears, collar and shoulders. Inspect the backlit silhouette. Add strands after the main clumps move convincingly.
- Use a common gust direction for hair, coat tails and leaves. Vary response time with mass and flexibility. [Wilson and colleagues](https://disneyanimation.com/publications/simulating-wind-effects-on-cloth-and-hair-in-disneys-frozen/) describe wind fields and visualization tools for keeping these relationships consistent.

### Liquid, smoke and fire

**Liquid.** Limit the *domain*, the volume the solver computes. Separate sources, drains and colliders. See [Blender's domain settings](https://docs.blender.org/manual/en/latest/physics/fluid/type/domain/settings.html?highlight=fire) for the relationship between resolution and added detail. Make barriers thick enough for the chosen cell size. Check still water for leaks before moving a collider. Judge water height and the timing of the main wave before smoothing the surface. Add [secondary particles](https://docs.blender.org/manual/en/5.3/physics/fluid/type/domain/liquid/particles.html) such as spray, foam and bubbles once the major movement works.

**Gas and fire.** Inspect the density field that defines smoke, the velocity field that transports it, the temperature that affects buoyancy and the combustion fields the solver provides. Check the initial burst, wind direction, expansion, decay and domain boundaries. Match emission to its effect on nearby surfaces. Dark smoke may come from the shader or lighting. Compare field slices against the render before resimulating. Houdini's [Pyro Solver Sparse](https://www.sidefx.com/docs/houdini/nodes/dop/pyrosolver_sparse.html) illustrates the distinction between sourcing fields and evolving them.

**Cost.** In a fixed box with uniform cells, halving the cell width along each axis multiplies the cell count by eight. Substeps, active regions, channels and compression also affect actual time and storage. Test a smaller domain at the same physical scale. For more complex cloth, rope and hair constraints, compare [Vellum](https://www.sidefx.com/docs/houdini/nodes/sop/vellumsolver.html) if available. Review the [tool selection guide](interchange.md) before adding another application.

## Weather and scatter that hold up in motion

Give each source a fixed random seed and each drop, leaf or fragment an identity for its lifetime. [Distribute Points on Faces](https://docs.blender.org/manual/en/5.3/modeling/geometry_nodes/point/distribute_points_on_faces.html) produces an `id` attribute that [Random Value](https://docs.blender.org/manual/en/5.3/modeling/geometry_nodes/utilities/random_value.html) can use. Derive size, orientation and phase variations from that identity. Retest after source topology changes. Randomizing every position on every frame causes popping.

Separate distant rain, near drops and contact splashes. End paths at the first surface, keep sheltered areas under roofs dry and trigger ripples at impact. When wind slants the rain, check which side of a building should stay dry. Let snow accumulate where surfaces can hold it. Extend the scatter area beyond the frame as the camera moves so reflections and shadows stay present.

## Bake before distributing frames

A *cache* stores results by step. A *bake* computes and saves a range for playback. A *checkpoint* contains the solver state needed to continue computing. A finished image or display volume may lack that state.

1. Record shot ID, file version, units, fps, gravity, time scale, modifier order, topology, collider animation, seeds, substeps, iterations, solver version and bounds. Use a new folder for each revision. Register visual inputs and a cache checksum manifest as film dependencies. Refresh the manifest after changes. When reopening, recompute the hashes of the cache files you actually use and compare them with the manifest. Checking an old manifest alone misses changes to its contents.
2. Allow preroll before the first displayed frame and handles after the last for motion blur and edit revisions. [Blender's fluid cache](https://docs.blender.org/manual/en/5.3/physics/fluid/type/domain/cache.html) uses positive frame numbers and includes the end frame. Try simulation frames 1–12 for warm-up, 13–60 for the local shot interval `[0,48)`, then 61–62 as handles. Apply `simulation frame = local frame + 13` explicitly when reading the sequence or creating a plate. Check both ends. Film Kit does not shift this timing automatically.
3. Compute interdependent states in order. Save the primary result before dependent detail. For fluids, review Modular and Resumable options and their storage overhead. The cited Blender guide says Bake All cannot pause and resume. After an interruption, confirm the process has stopped. Resume from a valid checkpoint or restart from the initial conditions in a new folder.
4. For [OpenVDB](https://www.openvdb.org/documentation/doxygen/overview.html), record the numbered file list, active bounds, voxel size, grid-to-world transform and each field's name, type and units. Verify `density`, temperature and velocity where required. [Blender's volume reader](https://docs.blender.org/manual/en/latest/modeling/volumes/properties.html?highlight=files) needs a matching sequence and velocity grid. Test motion direction and scale with a puff that travels a known distance.
5. Close the scene and reopen it from a test location. Read the last, first and middle frames in that order without recomputing. Compare against sequential playback, including shadows and motion blur. Look for gaps in numbering, empty files, checksum differences, suspiciously identical frames and sudden shifts in volume bounds. A matching seed cannot guarantee identical output across versions or machines.
6. A standard Film Kit job needs a self-contained scene. Listing a cache as an input does not transfer external VDB files. When separate files are essential, use a local application with access to the source cache to produce a verified image sequence. Split [render ranges](lighting-rendering.md) only after independent frame access has been demonstrated.

## Puddle exercise and acceptance checks

At 24 fps a shoe touches a puddle on local frame 18. Under the mapping above, the contact belongs on simulation frame 31. Compare local frames 17, 18 and 19 for a premature splash. Watch the entire step at playback speed, first from the side and then through the shot camera. On a copy, move the step by two frames. Recompute the affected water and spray. Check that the sound follows the step while distant rain stays stable.

- [ ] Cause, contact, reaction and sound occur in order. Check for penetration, sudden gains in energy, leaks, clipped domains and drops under cover where they make no physical sense.
- [ ] Wind direction and response delays agree. Cloth and hair silhouettes stay free of distracting vibration at playback speed.
- [ ] Save the frame mapping, checksums, settings, compute time and peak storage. Random access in a freshly opened scene matches sequential playback.
- [ ] The previous version still opens. Changing a trigger updates every dependent effect without deleting old sources. Use automatic luminance measurements to pick passages for viewing, then judge the movement in the clip.
