# Modeling for the closest camera

Establish proportions from reference, decide which details need geometry and check that the model still reads when you turn, bend or shrink it on screen. A rigid prop and the hand that holds it make a good test pair. Errors in scale show up quickly.

## Read the form from several angles

A silhouette reveals mass and negative space. A black shape against a light background is enough to judge whether the thumb separates from the handle. Raking light brings out the volume inside the outline. [Disney Animation's modeling team](https://disneyanimation.com/process/modeling/) describes checking forms from different angles and working with rigging, animation and simulation.

| Scale of form | Compass | Hand |
|---|---|---|
| Primary masses | Body diameter and thickness | Block of the palm, sweep of the fingers, wrist angle |
| Secondary structures | Bezel lip, opening, needle pivot | Base of the thumb, finger segments, knuckle volume |
| Surface detail | Lathe marks and fine scratches | Skin folds at joints and nail edges |

Mark known dimensions. Compare finger segment lengths and palm width in photographs of similar poses. Perspective can enlarge the nearest finger. Match the camera before changing the anatomy. For a stylized character, keep a shared proportion sheet with front, side and three-quarter views.

## Topology and the finished surface

A *mesh* stores vertices, edges and faces. *Topology* describes how they connect. An *edge loop* follows the form through a series of edges. At a *pole*, the number of edges meeting at a vertex differs from the surrounding pattern. An interior vertex in a regular quad grid has four incident edges. Move changes in edge flow away from tight folds if they disturb deformation.

[Catmull–Clark subdivision](https://opensubdiv.org/docs/subdivision_surfaces.html) generates a smooth surface from a control mesh. The result can move away from the original cage. Check the finished diameter. Use support loops or crease weights to preserve the profile. A *bevel* gives an edge physical width to catch highlights. Editing the normals alone leaves the silhouette unchanged.

**Estimate the size on screen.** For two lengths at the same depth and parallel to the image plane, multiply the object's screen width by the ratio of detail width to object width. If 96 mm occupies 384 pixels, a 0.25 mm groove gets about one pixel. At an oblique angle it may project to much less. Check for shimmer in motion before adding geometry.

## From blockout to an animated model

1. **Block out the masses.** Set units, up axis and pivot. Add a scale reference. Overlay the silhouette on the reference image. Test both the nearest camera and widest angle.
2. **Build the hard surfaces.** Establish profile and thickness, cut openings, then bevel to scale. Check for overlapping faces, reversed normals and gaps between parts. On a closed solid, each edge should border two consistently oriented faces. Thin cloth may intentionally have open edges.
3. **Sculpt the organic forms.** Start with the major masses. Check bony landmarks close to the skin and soft tissue that changes shape during a grip. Keep the dense sculpt. Use *retopology* to build a mesh for animation and project it onto the sculpt. Allow room for folds at the elbow, base of the thumb and finger joints.
4. **Bend before detailing.** Use a [temporary rig](rig-animation.md) to test an open hand, half grip and full grip. The outside of a bend should stretch evenly and the inside should fold without intersecting. Lock vertex order before building corrective shapes.
5. **Unwrap the UVs.** Put seams in sheltered areas and flatten the faces into texture coordinates U and V. Inspect a checker pattern in motion. Bake sculpt detail into texture maps for the lighter mesh. Set the projection distance so the index finger doesn't pick up the surface of the middle finger.

In Film Kit, use a [normal or bump map](shading.md) for relief that affects the lighting alone. The normal points perpendicular to the surface, and the tangent follows the U direction in the tangent plane. Preserve UVs, tangent basis and triangulation when transferring a bake. For relief that changes the outline, use displacement on sufficiently dense geometry. Keep the source model before applying modifiers.

## Repeated geometry and levels of detail

In Geometry Nodes, place points by distance or angle, choose variants with stable IDs and use [Instance on Points](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/instances.html). Instances share geometry. Realize them only where copies require local edits. Measure the cost after conversion.

Choose a *level of detail* (LOD) for the largest projected size over the shot. Simplify flat areas on background copies. [Garland and Heckbert](https://publications.ri.cmu.edu/surface-simplification-using-quadric-error-metrics) describe simplification based on geometric error. Inspect reflected edges, UV seams and joint regions yourself. If a transition is visible, keep the same LOD for the whole shot. Record memory use and render time before and after.

## The Meridian test

In a Film Kit test with Forma 0.4.6, revolving an open profile produced a disk that still passed a watertightness test. Repeating the starting point at the end of the profile produced a ring with one through-hole, a surface of genus 1. Blender checks confirmed the 96 × 96 × 9.7 mm bounds and the profile landmarks, including a 41 mm inner radius. Check mesh integrity and intended shape separately.

| Symptom | Diagnostic test | Correction |
|---|---|---|
| A highlight pinches at a corner | Rotate the light around the untextured model. | Check support loop spacing, poles and normals. |
| The wrist collapses | Compare the rest mesh, weighted mesh and corrective shape. | Fix edge flow or weights before sculpting a correction. |
| The outline jumps as the camera approaches | Compare the full model and LOD from the same camera. | Preserve silhouette edges or keep the full model for that shot. |

## Review the model

- [ ] Record reference dimensions, units, axes, pivot, thickness, openings and agreed tolerances.
- [ ] Compare silhouettes, wireframes, UV checkers, extreme poses and the view from the nearest camera.
- [ ] Include the most demanding movement and reflections in a clip at delivery size.

Pass the model when dimensions stay within tolerance after all modifiers, grips and moving parts work across the intended poses and no distracting contour changes, bad folds or LOD pops interrupt the action. Save the first failing frame for any condition still open.

Check subdivision rules against OpenSubdiv and normal and tangent interchange against the [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#meshes). To repeat the Meridian test, use the recipe in the source kit and log the exporter version, GLB hash and dimensions after import. The result applies to the tested profile and version.
