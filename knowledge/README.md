# Film Kit field guide

Start with a decision you need to make on one shot. Run `python -m filmkit knowledge "Indonesian lip sync"` from the kit or a film project. By default the command returns up to two matches. Add `--read` for excerpts, or use `--limit 1 --read --budget 1800` to focus on one topic. The budget counts characters. If the results miss the point, try naming the symptom you see or hear.

Pick a comparison you can make with the camera, timing and inputs held steady. Check the result before adding another technique. Each article distinguishes published research and software documentation from production advice, practice exercises and observations from specific tests.

| Guide | Search terms | Production question |
|---|---|---|
| [Perception and film history](fundamentals/perception.md) | gestalt perception psychology color photography physics history film parallax scale silhouette | Where does the eye go, and what breaks the silhouette? |
| [Screenwriting and structure](disciplines/story.md) | development story premise script screenwriting screenplay beat arc pacing comedy subtext suspense payoff | What changes for the character and the audience? |
| [Showing change on screen](story.md) | breakdown teaching transformation demonstration reveal before after ornament alpine street wheels | How can the audience see what caused a change? |
| [Directing actors and staging action](disciplines/staging.md) | director directing blocking staging cast psychology reaction eyeline eye trace acting attention | Who affects whom, and how does the space show it? |
| [Camera and editing](disciplines/camera-editing.md) | layout camera lens angle sensor aperture fov focus framing editing editorial cut continuity montage shutter | Why put the camera here, move it now or cut on this frame? |
| [Art direction](disciplines/art-direction.md) | art direction design identity references props clothing costume palette character culture | Which shapes and colors tell us where we are? |
| [Cities and landscapes](disciplines/environment-gis.md) | gis map osm location culture city landmark architecture urban landscape contours traffic crowd | Which details are measured, observed or inferred? |
| [Modeling and topology](disciplines/modeling.md) | geometry modeling sculpt topology uv displacement mesh form forma lod instancing | Will the shape hold up from this camera as it deforms? |
| [Rigging and animation](disciplines/rig-animation.md) | rig rigging movement animation body weight shoulders fingers walking running anatomy mocap ik fk skinning hands feet foot contact gait | Where is the support, and when does the weight shift? |
| [Facial performance](disciplines/facial-performance.md) | face facial acting expression emotion eyes lips lipsync lip sync facs Indonesian English Sundanese viseme phoneme jaw tongue | Can we read the thought before the line ends? |
| [Materials and textures](disciplines/shading.md) | lookdev shader shading pbr texture material mapping fabric hair skin glass asphalt normal roughness | What explains this surface's response to light? |
| [Lighting and rendering](technical/lighting-rendering.md) | lighting sky atmosphere clouds render vram cycles noise denoise optix exposure path tracing | How can we keep light direction, contrast and cost under control? |
| [Effects and simulation](technical/simulation.md) | fx vfx rigid body simulation cloth liquid fluid smoke fire rain wind particles cache openvdb | Which effects need simulation, and when should we bake them? |
| [Compositing and color](technical/compositing-color.md) | compositing alpha premultiplied grading color ocio aces cryptomatte linear exr aov bloom | Where does each transform happen, and what can we still recover? |
| [Motion design and typography](disciplines/motion-design.md) | motion design 2d graphics title typography font overlay diagram data remotion svg | When does a word, number or line make the idea clearer? |
| [Sound and music](disciplines/sound.md) | sound music foley sfx vo narration dialogue voice dubbing ambience audio elevenlabs lufs earshot mix | What can the character hear, and what masks it? |
| [Delivery and accessibility](disciplines/delivery-access.md) | delivery accessibility captions credits licensing rights archive subtitles master dubbing distribution | Can people use, preserve and deliver this version? |
| [Interchange and production tools](technical/interchange.md) | usd interchange materialx otio flamenco ayon houdini blender oiio retargeting resolve nuke | When does another tool earn its place? |
| [Production principles](production/doctrine.md) | principles doctrine guidelines exception artistic technical risk production override | Which constraints still apply when the style changes? |
| [Roles and authority](agents/operating-model.md) | agent coordinator roles authority escalation delegation producer approval | Who owns the next decision? |
| [Review criteria](quality/rubrics.md) | qa qc evidence review clipping flicker freeze inspection evaluation | What caused the problem, who sees it and how do we verify the fix? |
| [Coffee shop performance study](case-studies/acting.md) | coffee shop acting profile mask gesture case study benchmark | What did the first close-up miss? |
| [Rehearsal and render tests](workflows/rehearsal.md) | practice rehearsal workflow getting started starter resume hybrid cache quick | How can we test a change before committing to a long render? |
| [Industry references](references/industry.md) | research sources references industry standards siggraph library | Which source supports this decision? |

For commands and review procedures, see [Getting started](../docs/getting-started/start.md), [Studio production stages](../docs/workflow/stages.md) and [Archiving a film](../docs/workflow/archive.md).
