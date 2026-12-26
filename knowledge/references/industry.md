# Choosing evidence for a production decision

Match the source to the question, then design a small test that could support or overturn your choice. The exercises below are suggestions for Film Kit. Each studio's findings reflect its own hardware, software and film.

## What kind of evidence do you need?

| Question | Most useful evidence | Limits |
|---|---|---|
| Why does an edge darken or noise persist? | Theory, equations and methods papers | They cannot choose the best settings for your shot. |
| Does this channel or file type work? | Official documentation for the exact writer and reader versions | A particular application build may disable the feature. |
| How did another team direct this effect? | SIGGRAPH talks, interviews with practitioners and studio breakdowns | Artistic choices and production costs depend on the show. |
| Can we use this handoff in production? | Your test files, measurements and review of the result | Findings apply to the versions, inputs and machines tested. |

If sources disagree, check which part of the system each describes. A library may read a format even when the application ships without the adapter. For licensing, inspect the license files and notices in the release you use.

## Theory and technical papers

- **Light and sampling cost.** Matt Pharr, Wenzel Jakob and Greg Humphreys, [*Physically Based Rendering*, fourth edition](https://pbr-book.org/4ed/contents). Start with [Monte Carlo error](https://www.pbr-book.org/4ed/Monte_Carlo_Integration/Monte_Carlo_Basics), then read about [light paths](https://www.pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/Path_Tracing) and [accelerating ray intersections with a BVH](https://www.pbr-book.org/4ed/Primitives_and_Intersection_Acceleration/Bounding_Volume_Hierarchies). Time geometry preparation and noise reduction separately. Changing sample count mainly addresses the second problem.
- **Alpha.** Thomas Porter and Tom Duff, [*Compositing Digital Images*](https://keithp.com/~keithp/porterduff/p253-porter.pdf#page=1), SIGGRAPH 1984. Compare their compositing operators with the [W3C formulas](https://www.w3.org/TR/compositing-1/). Calculate a 25% opaque red edge over white and compare with a pixel before the display transform.
- **Cloth contact.** Robert Bridson, Ronald Fedkiw and John Anderson, [*Robust Treatment of Collisions, Contact and Friction for Cloth Animation*](https://graphics.stanford.edu/papers/cloth-sig02/), SIGGRAPH 2002. Separate collision thickness from bending resistance. Test a jacket sleeve passing the edge of a bag before adding wrinkles.
- **Sparse volumes.** Ken Museth, [*VDB, High-Resolution Sparse Volumes with Dynamic Topology*](https://ken.museth.org/OpenVDB_files/Museth_TOG13.pdf), ACM Transactions on Graphics, 2013. This data structure takes advantage of empty space. Compare two smoke puffs with the same domain bounds and different active cell counts. Measure file size and read time separately.
- **Deep compositing.** Delio Vicini and colleagues, [*Denoising Deep Monte Carlo Renderings*](https://disneyanimation.com/publications/denoising-deep-monte-carlo-renderings/), Computer Graphics Forum, 2018. A pixel can hold samples at several depths. Read [OpenEXR's interpretation of deep pixels](https://openexr.com/en/latest/InterpretingDeepPixels.html) before testing smoke that obscures half an object. Compare the cost with separating two ordinary layers.

## Cinematography and studio practice

| Source and context | Test to try |
|---|---|
| ARRI, [*Lighting Handbook*](https://www.arri.com/resource/blob/83996/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf#page=13), and the American Society of Cinematographers' [interview with Jon Joffin](https://theasc.com/post/shot-craft/remote-location-lighting-with-jon-joffin-asc/) | Place an actor under an overcast sky. Compare a white bounce card with a black flag that takes away fill. Lock exposure and watch the eye nearest the camera. |
| Derek Nowrouzezahrai and colleagues, [*A Programmable System for Artistic Volumetric Lighting*](https://disneyanimation.com/publications/a-programmable-system-for-artistic-volumetric-lighting/), SIGGRAPH 2011 | Separate fog shape from light scattering. Change the volume bounds first and light direction second. Watch when a beam starts to obscure the face. |
| Keith Wilson, Aleka McAdams, Hubert Leo and Maryann Simmons, [wind on cloth and hair in *Frozen*](https://disneyanimation.com/publications/simulating-wind-effects-on-cloth-and-hair-in-disneys-frozen/), SIGGRAPH 2014 | Add wind direction markers to a test version. Match the movement of bangs, scarf tips and leaves to the arrival of the gust. |
| Ben Frost, Alexey Stomakhin and Hiroaki Narita, [*Moana, Performing Water*](https://www.disneyanimation.com/publications/moana-performing-water/), SIGGRAPH 2017 | Separate the water shape that carries the action from the surrounding water. Compare the directed path with simulated secondary detail. |
| Marie Tollec, Charles Cunningham-Scott, Sean Jenkins and Lance Summers, [the dam sequence in *Frozen 2*](https://www.disneyanimation.com/publications/deconstructing-destruction-making--breaking-frozen-2s-dam/), SIGGRAPH 2020 | If actors react to a collapse, lock the timing and paths of the largest fragments before refining reactions. Track which parts of the animation depend on impacts. |
| Henrik D. Dahlberg of ILM, David M. Adler of Disney Animation and Jeremy Newlin of Pixar, [denoising in film production](https://disneyanimation.com/publications/machine-learning-denoising-in-feature-film-production/), SIGGRAPH 2019 | Choose a representative production shot. Compare the raw clip, denoised result and a higher-sample reference. Look for details that disappear briefly or arrive late. |
| Sunya Boonyatera, Disney/Pixar, [*USD Composition*](https://openusd.org/files/Siggraph2019_USD%20Composition.pdf), SIGGRAPH 2019 | Change a property in a shot layer and trace which layer wins. Confirm the source asset hasn't changed. Check again after opening the scene from a different location. |

## Official documentation by task

- **Scene interchange.** [OpenUSD](https://openusd.org/release/intro.html) explains layers, assets and variants. The [USD linear units reference](https://openusd.org/release/api/group___usd_geom_linear_units__group.html) documents the fallback of 0.01 meters per unit when metadata is absent. Compare [Blender's behavior](https://docs.blender.org/manual/en/5.3/files/import_export/usd.html) and [MaterialX coverage](https://materialx.org/) in a [round-trip test](../technical/interchange.md).
- **Rendering.** Check [Cycles sampling](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/sampling.html), [Open Image Denoise limitations](https://www.openimagedenoise.org/documentation.html), [GPU memory](https://docs.blender.org/manual/en/5.3/render/cycles/gpu_rendering.html) and [passes per layer](https://docs.blender.org/manual/en/latest/render/layers/passes.html). Use the [lighting and rendering guide](../technical/lighting-rendering.md) to decide what to measure.
- **Effects.** Compare [Blender's fluid cache](https://docs.blender.org/manual/en/5.3/physics/fluid/type/domain/cache.html), [Houdini Pyro fields](https://www.sidefx.com/docs/houdini/nodes/dop/pyrosolver_sparse.html) and [OpenVDB's structure](https://www.openvdb.org/documentation/doxygen/overview.html) before [distributing work that reads a cache](../technical/simulation.md).
- **Color and channels.** [OCIO configs for ACES](https://opencolorio.readthedocs.io/en/latest/configurations/aces_cg.html) list version requirements. [ACES](https://docs.acescentral.com/system-components/output-transforms/) covers output viewing conditions. [OpenEXR](https://openexr.com/en/latest/TechnicalIntroduction.html) explains channels and precision. [OIIO](https://openimageio.readthedocs.io/en/v3.2.1.1/oiiotool.html) helps inspect pixels. Try the [compositing and color exercise](../technical/compositing-color.md) to test the result.
- **Editorial and coordination.** Consult [OpenTimelineIO 0.18.1](https://opentimelineio.readthedocs.io/en/v0.18.1/) for edit structure, [Resolve training](https://www.blackmagicdesign.com/products/davinciresolve/training) for finishing, [Nuke](https://learn.foundry.com/nuke/content/comp_environment/deep/deep_compositing.html) for deep compositing, [Flamenco](https://flamenco.blender.org/usage/quickstart/) for render scheduling and [AYON](https://github.com/ynput/ayon-core) for production asset management. Identify the decisions an editor will still need to make before adding a tool.

## Keep a test record

**Proposed test, no measurements yet.** On a platform shot, a lamp seems to pulse whenever the actor turns. One hypothesis is that denoising removes a small glint. Save raw and denoised output from identical samples. Compare lamp and eye crops over consecutive frames, then play the sequence at normal speed. If the raw image already pulses, investigate occlusion, materials and sampling first.

- [ ] Name the source and version, one hypothesis, one variable to change and the observation that would rule out the hypothesis.
- [ ] Record shot ID, range, inputs, application version, device, settings and locations of the before and after evidence.
- [ ] Separate observation, interpretation and decision. Record costs actually measured and cases still untested.
- [ ] Adopt the technique only if the problem disappears at delivery size, the joins stay clean and the cost fits the budget. If results are inconclusive, retain the reference version.

These links credit ideas and methods. Check usage rights separately before including images, project examples, models or clips from any source.
