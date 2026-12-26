# Motion design for titles, data and 3D overlays

After one viewing, can someone repeat a line or explain a relationship? This exercise asks “Where is north?” and compares the number of marks in one turn of a compass. Prepare two reference frames, a timing plan and a short clip. The [graphics guide](../../docs/guides/graphics.md) covers commands and the design format.

## Decide what moves and what stays fixed

Give each movement a job. Letters arriving in sequence create emphasis. A turning needle directs the eye. Bar length shows a comparison. As the bars grow, keep the baseline and category order fixed so viewers have a reference. If motion just repeats an obvious point, try a still version.

A *keyframe* stores a value at a given time. *Timing* sets when an action starts and ends. *Spacing* is the distance traveled from one frame to the next. At a constant frame rate, a run of successively closer marks indicates deceleration. See [Adobe's motion path examples](https://helpx.adobe.com/after-effects/desktop/animate-in-after-effects/speed-between-keyframes/speed.html). An [easing curve](https://www.w3.org/TR/css-easing-1/) controls how much of the change happens at each point in time. Halfway through the duration, the needle might already have traveled three quarters of its path. *Stagger* offsets the start times of multiple elements. A *hold* gives viewers time to read a stable image.

**Type in motion.** In [*The Kinetic Typography Engine*](https://www.cs.cmu.edu/~johnny/academic/KT_Engine_UIST2002.pdf), Lee, Forlizzi and Hudson discuss how text size, tempo and movement can convey vocal stress and draw attention. Try two readings of the same line. For hesitation, pause before the last word. For a warning, reveal the entire phrase at once. Ask the target audience how they interpret each version.

**Changing charts.** [Heer and Robertson](https://idl.uw.edu/papers/animated-transitions) tested chart transitions in two experiments. Some transitions helped people follow the changes. In one example, points in a scatterplot moved into position before changing shape to form bars. Apply this idea when two properties change together. Try sorting categories first, then compare with a version that changes order and values at once. Ask which category changed most.

## Plan the sequence

1. **Write the answer you hope to hear.** On the compass, a smaller angle between marks means more marks per turn. Verify data, labels and units. For maps, check the [coordinate origin and orientation](environment-gis.md).
2. **Design the opening and closing frames as stills.** Use [shape and color hierarchy](art-direction.md) to distinguish the title, content and annotations. Draw the phone interface boundaries and caption area. Test the longest name, widest number and actual font weight.
3. **Choose a cue.** Mark a stressed syllable, a beat or a mechanical sound on the [soundtrack](sound.md). Should the movement begin, reach its target or come to rest on that cue? For an eight-frame move that arrives at frame 30, start at 22.
4. **Test the rhythm.** Separate the entrance, main change, reading hold and exit. Compare versions with and without secondary motion. If the needle steals attention as a number appears, settle it earlier.
5. **Adapt the composition.** In portrait, place the title above the dial. In widescreen, align the title on the left with the center of the dial on the right. Test 9:16, 4:5, 1:1 and 16:9 as required. Recheck [where the eye travels across cuts](camera-editing.md).

## The compass edit

Together, `utara` and `indeks` run for 132 frames at 24 fps. Their IDs retain the Indonesian names for north and index. The chart values come from dividing a circle. Edit frames start at zero.

| Frames | Action | What to check |
|---|---|---|
| 0–22 | “Where is” enters word by word. The six characters of “north?” start arriving in sequence at frame 8. | The last word gets the emphasis while the question still reads as one sentence. |
| 23–51 | All letters are fully visible. The needle settles at frame 38. | Viewers still have time to read once the needle stops. |
| 52–59 | A dark field rises to fill the screen. | The final color matches the chart background. |
| 60–93 | The counter reaches 360° at frame 80. Bars grow from a common baseline. | Viewers understand that the changing number is part of the transition. |
| 94–131 | All bars reach their final values. | Viewers can compare 360° ÷ 5° = 72 marks with 360° ÷ 30° = 12 marks. |

**Calculate the hold.** With whole-frame spacing and duration, the final unit becomes fully visible at `start + (count − 1) × stagger + duration`. Here that's `8 + 5 × 1 + 10 = 23`. The transition begins 29 frames later, giving about 1.21 seconds at full visibility. If that isn't enough reading time, reduce the stagger, reveal whole words or start the transition later.

## Refine the motion

| Symptom | Try this |
|---|---|
| Movement feels stiff or bounces too much | Try a small move in the opposite direction before the action (*anticipation*), then travel just past the target (*overshoot*) and return. Compare with a single deceleration. Reserve bounce for the needle or an icon so data values stay accurate. |
| Joined letters split apart or numbers shift | Animate whole words. Right-align number columns and test the important digits. Anchor units for easy comparison. |
| A path grows from the wrong end | Check point order and path length. A *trim* reveals part of a stroke through [SVG dash and gap patterns](https://www.w3.org/TR/SVG2/painting.html#StrokeDashing). A *morph* moves corresponding points. Match starting points, node counts and order before changing shape. |
| A title disappears into a metallic reflection | Add a backing shape or move the title. Use a clip for hard boundaries and [masks](https://www.w3.org/TR/css-masking-1/) for local transparency. Check [alpha edges](../technical/compositing-color.md) over dark and light backgrounds. |
| A label floats during a camera move | Parent the icon and text together. For 2.5D parallax, move the background less than nearby objects. A label fixed to a 3D object needs a camera-projected position or a separate track. |

## Review at delivery size

- [ ] Play the clip once, muted, at phone size. Record viewers' answers and what they missed. Repeat with sound to check cues and reading time.
- [ ] Compare units, labels, baseline and final values with the source. Distinguish categories with text or shape as well as color, following [WCAG 1.4.1](https://www.w3.org/TR/WCAG22/#use-of-color).
- [ ] Inspect the brightest and darkest backgrounds, cuts, letter edges, captions and screen boundaries. Provide a reduced-motion version if movement makes the information hard to follow. Avoid flashes. See [WCAG 2.3.1](https://www.w3.org/TR/WCAG22/#three-flashes-or-below-threshold) and [accessibility checks](delivery-access.md).
- [ ] Record design version, fonts, permissions, aspect ratios, frames checked and the reviewer's decision.

For this exercise, viewers should be able to explain the relationship after one play. Final data must match the source. Required text must stay legible at each target ratio without covering action or captions. Match cues to the edit and soundtrack. Save the clip with the findings and the reason for choosing this version.
