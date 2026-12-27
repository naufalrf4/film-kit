---
name: film-lookdev
description: Plan and inspect cinematic Blender shots, from camera blocking and material response to character motion, facial acting, lighting continuity and render cost. Use for a realism pass, a shot diagnosis or a representative Cycles benchmark.
---

# Develop a shot through the camera

Decide which image or motion needs to change. Note the shot ID, current version, frame range, delivery crop, time of day, intended point of attention and locked choices. Use the camera and renderer already in the project. Work on a copy of a reviewed scene. If only a still or a brief is available, state what it can establish.

## Choose the cheapest decisive comparison

| Question | First evidence to obtain |
|---|---|
| Does the landmark read correctly? | Match the reference camera, then compare a neutral silhouette and its large negative spaces. |
| Why does a face look stiff? | Play the line at speed, then compare the same frames with speech, expression and secondary movement isolated. |
| Why does it look miniature? | Check measured scale, camera elevation, horizon, foreground occlusion and the size of a familiar object. |
| Does the wet street belong to the scene? | Inspect a glancing angle and a moving reflection. Trace it to an actual source and check the dry edges. |
| Can the shot finish on this machine? | Benchmark a normal batch and a worst-case batch with the actual quality settings and recording method. |

For a new environment use [the layer review](references/layers.md). For a failure go straight to [the symptom checks](references/checks.md). Preserve the same lens, motion, exposure and timing across a comparison unless one is the item being tested.

## Establish the camera and space

1. Compare references at known angles. Separate surveyed dimensions, photographic estimates and invented detail. Note use rights, location, season and local construction. A mapped footprint alone cannot establish building height or façade detail.
2. Choose position and height for perspective. Check the sensor fit, focal length, image aspect and field of view. Place an object of known size on the ground. Inspect the horizon, silhouette and foreground overlaps at the start, turn and end of the move.
3. Block the actor's path, gaze target, hands and contacts in space. Review an unlit playblast in both directions across the edit. Physically impossible footing or a bad eyeline usually survives a lighting pass.
4. Approve the staging before spending time on fine topology or maps. Keep a separate inspection camera for details. If a reflection reveals something behind camera, include that object in the review.

## Direct movement and facial performance

Block key poses, the transfer of weight and the change of intention. Check the supporting foot in world space. Track the pelvis, chest, head and wrist arcs through turns. Inspect several in-between frames for constraint snaps or elbow flips. Introduce overlap only where the actor's momentum and intent justify it.

For speech, use the selected take and screenplay. Shape a readable rest pose. Verify jaw clearance, teeth and tongue contacts during closures and releases. Blend expression from the director's notes and add gaze, lid motion and asymmetry separately. Watch once at full speed, then inspect close-up, profile and three-quarter views. A blink that hides the decision needs retiming. A clipped consonant needs a mouth or cue correction. Keep the actor's identity stable through both fixes.

## Review the light and surface together

Look at the rendered image under the intended view transform. Test a neutral light first if the surface response is ambiguous. Check camera-visible surfaces even when a material slot is absent. Trace missing or flat detail back through geometry, normals, coordinates, texture resolution, color space and shader connections. Decide whether the material makes visual sense in this light.

Use the smallest readable thumbnail for hierarchy, a lossless crop for detail and the actual clip for motion. Check the brightest and darkest frames, a moving specular highlight and the cut to the adjacent shot. Mark anything still unseen or unresolved.

## Work in Film Kit

Read `docs/guides/look.md` for the camera audit, `motion.md` in the same folder for bodies and vehicles, or `face.md` for evaluated mouth surfaces. Use `docs/guides/budget.md` for bench and resume checks. Keep separate evidence folders per revision. Confirm current authorization in `docs/workflow/modes.md` before a production batch. Quick is a rehearsal. Creator requires preview approval. Studio uses the shot's FX review.

Return the compared frames, settings, cause, proposed correction, observed result, remaining risk and measured cost. Leave creative approval with the director and resource changes with the producer.
