# From a line of dialogue to a facial performance

The eyes can answer before the voice does. The jaw may still be shaping the last syllable while a shift in the cheeks changes what the line means. Design those movements so you can revise each independently.

## Separate speech, expression and small movements

| Source | Controls | Decision |
|---|---|---|
| Chosen recording and sound intervals | Jaw, rounding, stretching, lip seal and tongue tip | When each part of the mouth moves and how far |
| Script, character profile, surrounding beats and acting direction | Left and right brows, cheeks, lower lids and mouth corners | What the character hides and when an expression appears, peaks and fades |
| Targets on set and shifts in attention | Gaze, quick glances, lids, blinks, head, breath and shoulders | Who the character is listening to, what distracts them and which parts of the body follow |

A *phoneme* distinguishes sounds in a language. A *viseme* is a visually distinguishable speech shape. The sounds /p/, /b/ and /m/ share a lip closure. *Coarticulation* lets the lips prepare to round before the jaw reaches the peak of the vowel /u/. [The JALI paper by Edwards et al. (SIGGRAPH 2016)](https://dgp.toronto.edu/~elf/JALISIG16.pdf) describes separate controls for the jaw and lips. Film Kit uses simple editable curves and does not implement the paper's acoustic model.

[FACS](https://www.paulekman.com/facial-action-coding-system/) describes visible facial movement in *action units*. An actor can raise an eyebrow out of suspicion or to tease someone. Establish the action, listener and change of thought first. Try a character who wants to reprimand someone, then realizes they were the one who forgot. On a calibrated rig, AU6 can drive a cheek raiser. Inspect the deformation directly. AU labels and weights from 0 to 1 give the crew a shared vocabulary. A timestamp, single blink or asymmetry cannot tell you someone's motives, truthfulness or feelings.

## Block the line in three passes

1. **Listen.** Mark breaths, important consonants, stress, vowel duration and deliberate silences. Get an emotional direction for each line. In a question, does the speaker stress the subject or the consequence? Leave a pause before a reaction to show the character listening.
2. **Pose.** Set the head silhouette and eyeline at the start, the decision and the end. Add the weight shift and direct the eyes toward the object that triggers the action. [Pejsa and colleagues on directed gaze](https://graphics.cs.wisc.edu/Papers/2016/Pej16/) discuss attention and communication. Check eye convergence from the front and the scene partner's position from the side. Let the eyelids follow the eyes. A blink can cover a change of focus. Vary the intervals between blinks.
3. **Add speech.** Find the clearest closures first, then the open vowels. If picture and sound disagree, try shifting one closure on a copy of the markers. Preserve lip contact during a smile. Slow the release of the cheeks if the thought lingers past the last word.

Try a slight lift of the inner brow just before the reply, with one side dropping first. Remove the detail if it goes unnoticed or steals the main accent. Keep glance direction independent of pelvis weight. Let the hand follow the idea, with elbow and fingers finishing at different times.

## Follow the recording

- Prefer verified phoneme intervals. In *papers*, separate the two /p/ closures and leave room for the vowel between them. For /f/ and /v/, watch the lower lip approach the upper teeth. For /θ/ and /ð/, watch the tongue tip. The minimal rig's FV and TH shapes are approximations.
- **Indonesian.** Listen for the distinction between *e pepet* (schwa) and open *e*. Check *ng* and *ny* as digraphs. In *ke samping* (“to the side”), keep the lips together through the transition from /m/ to /p/.
- **Sundanese.** Check the pronunciation of *eu* and listen to loanwords such as *online*, which may sound like *onlain*.
- Word alignment is useful for blocking. English spelling includes silent letters and diphthongs. After a speed change, generate fresh markers tied to the file actually used in playback. Test the silent listener's shots too.

## Deformation and corrections

[Blender's relative shape keys](https://docs.blender.org/manual/en/5.3/animation/shape_keys/introduction.html) can add their vertex offsets together. Jaw, smile and seal may each look right alone but turn the lips inside out or cut through the teeth when combined. Inspect the neutral pose, each extreme, pairs of controls and the strongest poses in the line. Sculpt a corrective target for a problematic combination if needed. Check modifier order, teeth, tongue, lashes, cheeks and volume at the mouth corners. Inspect subframes for interpolation and motion blur. Save each rig version separately.

**Test actual contact.** The [place of articulation of a consonant](https://pressbooks.pub/essentialsoflinguistics/chapter/2-7-classifying-consonants/) suggests what to look for in the speaker's profile. For /f/ and /v/ the lower lip approaches the upper incisors. Voicing alone may require no visible change. For /θ/ and /ð/ watch the tongue relative to the tooth edges. It needn't always project beyond the lips. Repeat with two different neighboring vowels. [*Dynamic Units of Visual Speech*](https://la.disneyresearch.com/publication/dynamic-units-of-visual-speech/) explains why transitions between sounds deserve attention in context. Film Kit uses manually measured shapes and curves.

If the lips close but the teeth seem to jump, compare the length of a lower tooth at rest and with the jaw open. If the length changes, move the deformation to the soft tissue. If it stays constant but a highlight pops, check for intersecting geometry, inspect the enamel material and watch when the light first hits the tooth. See [measurements from the coffee shop study](../case-studies/acting.md).

**Performance example.** In Sundanese, *Kang* is a familiar way to address an older man. The barista calls out “Kang?” for reassurance. Direct the actor to look at the supervisor, hold still and raise one eyebrow after shifting focus. The supervisor inhales and looks down before admitting that the order is still active. Giving both characters the same surprised face erases the contrast between their attitudes. See [implementation and calibration](../../docs/guides/face.md).

## Review criteria

- [ ] Pronunciation looks right at normal speed. Inspect at least one closure, a rounded shape, a change of gaze and the release after the line from the available angles.
- [ ] Key poses and changes of thought read without sound. With sound, reactions follow the information the character has heard.
- [ ] Check for protruding teeth or tongue, wandering pupils, detached brows, gaps at the neck, cheek pulls that break the seal and jumps in interpolation.
- [ ] Record actor, take, confidence in the timing and corrections. Have a fluent speaker check pronunciation and the director judge subtext.

Theory, FACS references and software manuals were reviewed on December 30, 2026. The coffee shop exercise, minimal controls and channel names are Film Kit choices. Mesh and curve tests verify only the rig measured.
