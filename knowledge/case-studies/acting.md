# Five camera angles in a coffee shop

A short exchange can expose problems in pronunciation, eyelines, facial deformation and staging. This study tested each of those separately. The findings come from two test rigs on one set, reviewed on December 30, 2026.

## What a profile or a hand gesture can reveal

A frontal view can show a convincing lip seal while hiding teeth that poke through the lips in profile. A *tangent* occurs when two edges, here a lamp and a face, line up in the image. They look stuck together even if they're far apart on set. A clothing mask can hide skin the camera needs to see. Check the silhouette through the shot camera and measure contact in object space.

| Edit frames, zero-based at 24 fps | Performance direction | What to watch and hear |
|---|---|---|
| 0–31 · frontal, 72 mm | The barista calls out once, looking for reassurance. | The eyes and inner brows respond before the mouth finishes the line. Let the two sides move at slightly different times. |
| 32–123 · push-in, 72 mm | The supervisor holds a breath before admitting they forgot. | Give the exhale its own beat. Check /p/ and /m/ near frames 94 and 101. Listen for errors in the pronunciation of loanwords. |
| 124–169 · 83° profile, 65 mm | Test an Indonesian phrase containing *samping* (“side”). | At frames 147–151, check the /mp/ closure, clearance around the teeth and any background edge crossing the nose. |
| 170–221 · 39° three-quarter view, 62 mm | Deliver an English line with natural stress. | Compare the two /p/ closures at frames 187–188 and 191–192. Watch the neck as the chin lifts. |
| 222–267 · medium shot, 48 mm | Repeat the line at 1.2× speed and add a hand gesture. | Both /p/ sounds land earlier. A blink or glance should leave the weight on the supporting foot. Let the fingers follow the wrist. |

Only the first two shots form a continuous scene. The last three isolate articulation. The profile test borrowed a narrator's voice to check contact. Cast a natural conversational voice for the actual dialogue.

## Findings and fixes

- **HIGH · frame 191.** The clothing mask cut away the front of the neck. A follow-up on revision 9 found that 7 of 2,142 rays passed through a gap to a surface behind the collar. The largest depth difference was about 188 mm. After the fix, a 4,700-ray collar test found no gaps. Protect the neck region before applying the mask. Repeat the inspection from the same camera whenever the collar or topology changes.
- **HIGH · frames 253–258.** An interpolated glance control also drove the pelvis. The feet stayed planted, but the body snapped back about 13 mm. Separate the curves. Compare the pelvis path with and without the glance, then watch the silhouette at playback speed.
- **MEDIUM · frame 147.** The lamp met the edge of the face in profile. Move the source on set while holding the camera angle and duration. Check the nose against the wall throughout the head turn.
- **MEDIUM · frame 241.** The fingers spread too far apart. Vary the bend across the joints, let the upper arm lead the wrist and check the distance to the face before choosing the accent pose.

## What the fixes missed

Revision 12 used a revised neck mask, hair strands and finger curls for the 130 frames featuring the character in a collar. The other character's 138 frames were reused. Tests at three pairs of lip landmarks in all five packaged scenes found no penetration beyond tolerance. Check frames 191–193 for contact and release on the second consonant. The hairline and shoulders still looked stiff. At frame 241 the hand opened more naturally, but the director still needed to judge its timing against the faster dialogue.

**CRITICAL · a control test at frame 23.** Direct the same call with two intentions. In one version the barista feels relieved that a friend showed up. In the other, the barista suspects the shop is still taking orders. Lock the recording, camera position, breath, gaze and lighting. When the suspicious version smiled too, a second inspection found a new, unanimated shape key at weight 1.0. Three shots in revision 12 shared this error. The lip contact tests had all passed. Check neutral shapes and compare contrasting performances alongside articulation measurements.

After setting new expression shapes to zero, the mouth corners rose in the relieved version and fell in the suspicious one at frame 23. The left brow rose higher in the suspicious take. Play the takes side by side without labels, then listen again. Can viewers read the change in attitude **before** anyone explains it? If they see only happiness and anger, revisit the eyeline to the other actor and the timing of the reaction. A pixel difference establishes only that the images differ.

## Retest the mechanics

In a hair study, frame 12 exposed an elongated tooth. One segment stretched from 9.33 to 18.34 mm. Shape weights based on height pulled the tip and root of the same tooth apart. More bounce light made the problem easier to see. On a working copy, bind the 16 disconnected tooth islands to the jaw joint, then test a phrase that calls for two kinds of contact.

A 72-frame study used a different sentence from [LibriSpeech dev-clean, 2277-149896-0016](https://www.openslr.org/12/), Vassil Panayotov et al., 2014, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Placement, mix and phonetic markers were adjusted. The speaker wants to persuade the listener while concealing doubt. Set that intention before choosing curves. Check /f/ at frames 8–9, 35 and 50–51, /θ/ at 32, /ð/ at 21 and 57, and /m/ at 38–39. Judge the line at normal speed.

In one iteration the vertices appeared to be about 0.14 mm apart, yet their triangles intersected. On the corrected rig, the measured tooth segment changed by less than 0.00017 mm. The sampled surfaces gave upper bounds of 0.58 mm for lip-to-tooth distance and 0.10 mm for tongue-to-tooth distance. These figures describe one speaker and one utterance. Repeat the test with the production rig and lens.

**Follow the tongue on the way back.** At frame 32 the tongue approached the upper teeth. By frame 33 it had withdrawn. At frame 32.5 the jaw had already closed far enough for the lower incisors to cut through the tongue. Pulling the whole tongue inward would lose the articulation. Key the angle from the recorded curve between the two frames. Use a profile or three-quarter crop to read the release. Check the cheeks as the lips spread. See the [contact and separation tests](../../docs/guides/face.md).

## Compare two takes

Lock audio, camera and starting pose. Change one control and use the same crop for both versions. Watch at least three frames on either side of the target and compare again with the sound off. Match sample counts for lighting comparisons. The 16- and 24-sample reels in this study had different noise levels, so pixel differences could not isolate acting changes.

```sh
python -m filmkit.sync acting.mp4 reviews/mp.png --frame 148 --crop 106 100 402 464
python -m filmkit.compare before.mp4 acting.mp4 reviews/profile.png --mark 147
```

**Acceptance criteria.** Viewers can tell listening from answering. Key consonants read clearly, pauses create no phantom syllables, the neck stays intact and the gesture supports the spoken emphasis. Ask a fluent speaker and the director to watch the clips in context. Distances between lip landmarks alone cannot establish surface contact or convey a character's feelings.

**Study credits.** Blender 5.3, Cycles OptiX, 600 × 750, 268 frames. English phonemes were marked by hand on an excerpt from [LibriSpeech dev-clean, 2277-149896-0004](https://www.openslr.org/12/), Vassil Panayotov et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), trimmed and retimed for the test. Indonesian and Sundanese takes used character timestamps with manual corrections. See [facial performance](../disciplines/facial-performance.md) for the method and rig limitations.
