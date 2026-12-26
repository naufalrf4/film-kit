# Animating weight, intention and contact

A passenger spots a train, picks up a bag and turns. Can we read the decision before the first line of dialogue? Build controls that preserve contact, measure the weight transfer and check the resulting movement on skin, clothing and props.

## From skeleton to skin

The *control rig* gives an animator handles for posing a character. The deformation skeleton moves the skin. A *constraint* restricts or connects transforms, for example to keep a palm on the handle of a bag. Decide whether each control acts in local or world space and which object leads at each point in the action. [Disney Animation](https://disneyanimation.com/process/rigging/) describes how modelers, riggers and animators work together.

- **Forward kinematics (FK)** carries rotations down the chain. Rotate the shoulder, elbow and wrist to swing a free arm.
- **Inverse kinematics (IK)** solves joint rotations from a target at the end of the chain. Place a foot target on a step and use a [pole target](https://docs.blender.org/manual/en/5.0/animation/constraints/tracking/ik_solver.html) to guide the knee. To switch between IK and FK, match both controls' world-space poses on the switch frame. Check position and speed on both sides of the transition.
- **Skinning** binds mesh vertices to bones. Use [weight painting](https://docs.blender.org/manual/en/latest/modeling/meshes/properties/vertex_groups/vertex_weights.html) to distribute influence around a joint and normalize deformation weights. Test combined rotations. If the elbow loses volume at a particular angle, check [edge flow](modeling.md), pivot and weights before building a corrective shape that activates in that pose.

## Anatomy, balance and style

On footage you have permission to use, mark the pelvis, rib cage, shoulder line, elbows, knees and direction of the feet. When the hand reaches overhead, watch the shoulder blade and shoulder move with the arm. When the actor carries a bag on one side, check torso lean and changes in step width. Use the proportions of the intended performer.

**Biomechanics.** In a nearly uniform gravitational field, the center of gravity is close to the center of mass. For the body and bag together, take the mass-weighted average of their individual centers of mass. When someone stands still supported only by the floor, the vertical projection of that combined center must fall within the base of support for balance. In walking, momentum and the next foot placement matter too. The pelvis control is only a proxy. [OpenStax covers static stability](https://openstax.org/books/college-physics-2e/pages/9-3-stability). [Lee and Farley](https://pubmed.ncbi.nlm.nih.gov/9866878/) compare center-of-mass paths in walking and running.

| Action | Sequence to observe | Fault to look for |
|---|---|---|
| Walk | Accept weight, carry the pelvis over the supporting foot and push off the toes. | The sole slides or the heel stays locked for the whole step. |
| Run | The foot presses into the ground, the body lowers and rebounds. Check the flight phase in the reference. | A sped-up walk with no change in support. |
| Jump | Bend, push, leave the ground, travel through the air and absorb the landing. | The center of mass hangs at exactly the same height for several frames. |
| Lift | Form the grip, take up slack in the strap and transfer weight before moving the bag. | The bag lifts before the fingers touch the handle. |
| Sit | The pelvis moves toward the chair, the torso counterbalances and the seat takes the load. | The pelvis floats or the coat passes through the chair. |
| Turn | Find the cue for the glance, rotate the chest and pelvis, then release the foot that needs to move. | The knees twist while both soles stay planted. |
| Hand off | Show both grips briefly, transfer control and release the first hand. | The prop jumps when its parent changes. |

## Twelve principles in one action

Apply the [12 principles of animation](https://www.animationmentor.com/blog/tutorial-12-principles-of-animation/) to the passenger about to miss the train. Judge each choice through the shot camera.

| Principle | A choice for the shot |
|---|---|
| 1. Squash and stretch | Compress the soft contents of the bag as the strap pulls tight. Preserve bone lengths and rigid shapes. |
| 2. Anticipation | The eyes move to the door before the body turns. |
| 3. Staging | Separate hand, strap and torso in silhouette. |
| 4. Straight ahead action and pose to pose | Block the contact poses first, then animate the end of the strap in sequence. |
| 5. Follow through and overlapping action | The shoulders follow the turning pelvis. The strap keeps swinging after the shoulders stop. |
| 6. Slow in and slow out | Reduce the spacing between poses as the hand nears the handle. Keep the jolt when the strap snaps taut. |
| 7. Arcs | Trace the wrist and elbow so changes in direction follow the joints. |
| 8. Secondary action | Let the thumb straighten the strap while the character watches the door. |
| 9. Timing | Give the character longer to overcome the bag's weight so we feel the effort. |
| 10. Exaggeration | Increase the lean until we can read the direction of the pull from a distance. |
| 11. Solid drawing | Check volume, perspective, line of action and balance from two angles. |
| 12. Appeal | Give the passenger a distinctive grip, a moment of hesitation or a purposeful stride. |

## From reference to performance

1. Lock the instants of decision, contact, loading and release. Check held poses with interpolation off. Play the action muted to judge body language. Consider what the gesture means to this character in this cultural setting.
2. For motion capture, retain the performer's consent, source, recording rate and original data. To retarget the motion, align rest poses, axes, scale and joint chains. Decide whether translation comes from the clip or a separate root path. [Epic Games demonstrates mapping chains between different skeletons](https://dev.epicgames.com/documentation/en-us/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine).
3. Repair marker loss and jitter without smoothing away foot strikes. Use separate layers for base motion, contact corrections, gaze and small movements such as breathing. If a hand drifts, mute one layer at a time. Check how additive layers affect the base pose.
4. Use the [Facial Action Coding System (FACS)](https://www.paulekman.com/facial-action-coding-system/) to describe visible facial movements in *action units*. Map them to controls or blendshapes that offset the neutral pose. Separate expression, jaw and lip sync. Listen to the final dialogue as you check lip closures for /p/, /b/ and /m/.
5. Test the costume in a seated pose and at full reach. Check seams, cuffs, straps and skin along the collar. Compare with the body mask on and off. A mask that hides skin under clothing can leave a hole when the neck turns.

[Disney's character effects team](https://disneyanimation.com/process/technical-animation/) combines rigs, sculpting and simulation for follow-through. Start with controls and corrective shapes. If muscles, skin or cloth need to keep sliding relative to the skeleton, test [soft tissue simulation](https://media.disneyanimation.com/uploads/production/publication_asset/134/asset/flesh_final_2016_04_22_10_00.pdf) or [cloth collisions](https://docs.blender.org/manual/en/5.3/physics/cloth/settings/collisions.html) on one demanding movement. Lock the driving motion and [bake the result](../technical/simulation.md) before distributing frames.

## Bag lift exercise

At 24 fps, try frames 0–7 for the glance, 8–15 for the reach, 16–19 for taking up slack, 20–31 for the lift and 32–47 for the turn. At frame 16, the hand follows the stationary handle. When the handle starts following the hand, preserve its world transform to avoid a pop at the switch. See this [prop control example](https://www.animationmentor.com/blog/tutorial-animating-character-prop-interaction/). Adjust the timing to your footage.

**Film Kit limits.** `modules.blender.characters.rig.play_action` puts an already compatible bone action on a nonlinear animation (NLA) track and adjusts its rate. Retarget the skeleton first. `modules.blender.characters.human.audit_walk` measures cumulative sole drift during stance against a flat plane. It requires at least one foot on the ground at every frame. For running with a flight phase or jumping, mark takeoff and landing separately. On stairs, measure each foot against its own tread. The sole audit does not check cloth, fingers or seat contact.

## Review the movement

- [ ] Check the trigger, contact, full load and release from the main camera and the side. Inspect the frames between them.
- [ ] Watch the action muted, with dialogue and with the final costume layers.
- [ ] Log frame, duration and amount of drift or penetration relative to the contacted object, including moving props.

Viewers should recognize the decision and the relative weight of the bag without explanation. During each intended contact, shoes and hands stay on their surfaces within the shot's tolerance. Reject visible control pops, broken joints, volume loss, cloth intersections and expressions that contradict the delivery unintentionally.

Distinguish biomechanical observations from acting choices and software features. Keep the take name, time range, reference pose, bone map, rig version and comparison footage. The principles guide the review. The clip has to show that the motion and timing work.
