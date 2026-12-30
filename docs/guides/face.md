# Animate a face from the recorded take to a portable scene

Start with [acting direction](../../knowledge/disciplines/facial-performance.md) and the [sound plan](audio.md). Choose one line and the other actor's reaction. Decide who holds the audience's attention before, during and after the line. If the scene's intent is unclear when you watch the blocking muted, refine the blocking before polishing the face.

## Prepare the recording and mouth markers

Work with an isolated recording of one speaker. Match the visible mouth to **the take used in the mix**, including trims, edits across cuts and tempo changes. A voice may continue while the mouth is off screen. List only visible speakers in `speech`. An off-screen narrator needs only an audio cue.

```sh
python -m filmkit.lips marks audio/dialogue/answer-01.mp3 audio/dialogue/answer-01.alignment.local.json audio/dialogue/answer-01.mouth.local.json --language en
```

If `voices --timings` already produced markers, use them directly. `marks` reads local JSON with times in **seconds from the start of the original recording**. The example shows the format of two measured segments. Match your own timing to the recording's transients and pronunciation.

```json
{"phones":[{"phone":"m","start":0.10,"end":0.19},{"phone":"a","start":0.19,"end":0.36}]}
```

The tool prefers **measured phonemes** in `phones`. Next it looks for character times in `normalized_alignment`, falling back to `alignment` if the normalized form is absent. Its last option is `words` with `text`, `start` and `end`. [ElevenLabs TTS](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps) provides character timestamps. [Forced alignment](https://elevenlabs.io/docs/overview/capabilities/forced-alignment) can align a transcript with a recording. Dividing a word's duration among its sounds produces estimates. Label them accordingly.

- Spell out numbers as the speaker says them. For example, “at 8” might sound like “at eight.” When creating new markers, any remaining decimal digits outside bracketed directions stop conversion so the tool cannot silently drop part of the line. Use timed phonemes or a word transcript with the numbers spelled out for the same recording. Correcting markers requires no new synthesis. Existing markers stay in use until you select a revision.
- For Indonesian (`id`), check `ng`, `ny` and the unstressed schwa often written `e`. For Sundanese (`su`), check `eu` and dialect variants. For English (`en`), check silent letters, stress, diphthongs, contractions and loanwords. Correct pronunciation with phonemes or manual markers based on what you hear. Spelling alone cannot resolve those differences.
- Each entry in `marks` is an ordered `[source_ms, shape]` pair. Available shape families include `REST`, `MBP`, `FV`, `A`, `E`, `I`, `O`, `U`, `EU`, `L`, `TH`, `S`, `K` and `BREATH`. Save changes in a new version and retain `take_sha256`. Measure again if the audio changes. Raw responses may contain the entire recording and text. Keep them private.
- The rig's initial choices include anticipation, a hold on bilabial closure and lip rounding before a vowel. Inspect the frames on either side of the release. For fast dialogue, preserve the most distinctive shapes and simplify transitions. Avoid a jaw that pumps on every letter. [JALI](https://dgp.toronto.edu/~elf/JALISIG16.pdf) provides context for separating jaw and lip motion.

## Connect the role, voice and subtext

This example uses `platform`, a 75-frame shot starting at zero. Add this object to the `cues` array in `audio/mix.json`. Adjust its placement to the script.

```json
{"id":"answer","bus":"vo","file":"audio/dialogue/answer-01.mp3","shot":"platform","frame":6}
```

Merge the following properties into the shot, preserving any existing `story` fields. `actions` maps selected action unit (AU) labels to rig controls. The curve weights are specific to the face used for calibration. Here `AU6.L` is the actor's left side. Test skin, eyelids, teeth and supporting geometry at both ends of the range.

```json
{
  "acting":{"passenger":"Reassure the attendant without making them feel guilty."},
  "story":{"vo":[{"id":"answer","role":"passenger","voice":"rani-a"}]},
  "speech":[{"role":"passenger","cue":"answer","file":"audio/dialogue/answer-01.mouth.local.json","intensity":0.92}],
  "expressions":{"passenger":{
    "subtext":"I just realized I misread the date.",
    "actions":{"AU6.L":"cheek_l","AU6.R":"cheek_r"},
    "curves":{
      "AU6.L":[[0,0],[20,0.08],[30,0.26],[56,0.04]],
      "AU6.R":[[0,0],[22,0.06],[32,0.21],[56,0.04]]
    }
  }}
}
```

Acting curves use **source frames** within `[in,out)`. Cues use displayed frames relative to the start of a shot or edit. `intensity` controls articulation in the range 0.5 to 1.4. The script, subtext and director shape the emotion. In story annotations, `voice` is a continuity alias, separate from the provider ID. Run `python -m filmkit.story` and `python -m filmkit.lips check platform`. Check the active frame count and hash whenever you change takes. Time gaze shifts and blinks to changes of thought. Give the listener time to take in the news.

## Apply the performance to a copy of the rig

In the Blender scene-building script, provide an `actor` for each role. Like `Biped`, the rig needs a `root` attribute and a `keys` list of shape key collections. Use separate shape key data for each actor. Call this function once in a fresh scene after configuring the camera and frame rate.

```python
from filmkit.lips import tracks
from modules.blender.characters.speech import bake, direct

def direct_cast(root, spec, shot, scene, actors):
    if shot.get("expressions"):
        direct(scene, shot, actors)
    if shot.get("speech"):
        timing = tracks(root, spec, shot)
        speakers = {role: actors[role] for role in timing["speakers"]}
        absent = bake(scene, timing, speakers)
        if any(absent.values()):
            raise ValueError(f"Complete the rig and start from a fresh copy. {absent}")
```

`mouth` opens the jaw. `round_lips`, `spread` and `seal` shape the lips. `tip` lifts the tongue tip. For calibrated controls with different names, pass a mapping such as `names={"passenger":{"mouth":"JawOpen"}}` to `bake`. Keep speech channels separate from eyebrows, gaze and blinks. Use dedicated channels for cheek movement and expression. Build the forward and downward travel of the teeth, lower lip contact with the upper teeth, jaw width and tongue movement into the asset. Test lip compression, smiling, blinking and a tilted head in combination. If the skin folds incorrectly, sculpt a corrective shape for that combination.

## When teeth or tongue are visible

For consonants in close-up, first observe what the performer actually shows. The lower teeth follow the mandible. Translate or rotate the entire tooth island as a rigid object. Avoid weighting individual tooth tips according to lip height. Preserve differences between performers in how their lower lip and tongue tip make contact.

For a rig with **contact shapes already sculpted**, add `"contacts": true` to the relevant `speech` entry. Run `python -m filmkit.lips check platform` to see `contact_frames` for each speaker. If a peak is missing, inspect the source markers. A mid-syllable trim or quick transition can leave only the approach or release. Keep the recording's duration intact.

| Marker | Relative corrective shape | What to inspect |
|---|---|---|
| `FV` | `labiodental` | Lower lip approaching the edge of the upper incisors |
| `TH` | `interdental` | Tongue tip or blade approaching the teeth as the actor pronounces /θ/ or /ð/ |

Map local control names through `names`. These channels are required only when the corresponding marker appears in a cue with contacts enabled. Their weights return to zero during other cues. The original five curves stay unchanged. If a requested corrective is missing, the process stops before writing speech keys. Test movement of the lower teeth, cheeks, jaw and lip corners at the emotional peak. Review again after changing intensity.

If the lower teeth are rigidly bound to a dedicated bone, call `mandible` after body animation and `bake` on the same character. This example uses a separate `barista` role. The response is specific to that rig and uses the bone's **local** axis and angles in radians. Measure the axis and opening limits in profile. Check that the `mouth` shape on the tooth mesh does not apply the motion twice.

```python
from modules.blender.characters.speech import mandible

def read_letter(actor, timing):
    def hinge(weights):
        x = min(1.0, weights.get("interdental", 0.0) / 0.42)
        return 0.157 * weights["mouth"] + 0.042 * x*x*(3 - 2*x)

    mandible(actor, timing, "barista", bone="mandible", axis=(1, 0, 0), angle=hinge, substeps=4)
```

`substeps=4` reads the baked curves at three additional positions between each pair of frames. If the controls use aliases, pass the same per-role `names` mapping as for `bake`. The default of 1 evaluates once per frame. With a nonlinear response, rotating the bone from an interpolated contact value can differ from interpolating two endpoint angles. Check the tongue shape as it retracts.

Prepare a dedicated neutral bone before binding the rig. The helper checks proposed angles throughout the shot before writing them. If the bone is locked, already animated or constrained, work on a rig copy or use the artist's original control. List the scene-building script and its dependencies in `inputs` so the planner can see calibration changes.

## Recheck the saved scene

For each speaker, measure a central pair of lip vertices and, where available, pairs on the left and right. Take indices from the cage before the wardrobe mask. The numbers below belong to one study rig. Choose points for your character's topology. Verify their positions before reusing any indices from another rig.

```sh
blender -b --factory-startup --disable-autoexec reviews/v1/platform/portable.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/inspect_face.py -- platform passenger "Rani Body" reviews/v1/platform/rani-02.face.json --pair 474 493 --pair 472 487 --pair 7836 7850
```

For a shot with contact correctives, add the following measurements to the same invocation. This separate `quote` example uses names and tolerances calibrated for one asset. Create vertex groups on the contact areas. Each group must include at least one complete face with every vertex weighted at 0.5 or higher. The two regions must be disjoint, driven by the same armature and keep their topology.

```sh
blender -b --factory-startup --disable-autoexec shots/quote/portable.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/inspect_face.py -- quote barista "Pedestrian • Body" reviews/quote-03.face.json --pair 474 493 --pair 472 487 --pair 7836 7850 --rigid-span "Pedestrian • Teeth" 2359 2400 --contact labiodental "Pedestrian • Body" "Lower lip" "Pedestrian • Teeth" "Upper incisors" 0.70 --contact interdental "Pedestrian • Tongue" Blade "Pedestrian • Teeth" "Upper incisors" 0.25 --separate "Pedestrian • Teeth" "Lower row" "Pedestrian • Tongue" Blade --separate "Pedestrian • Teeth" "Upper row" "Pedestrian • Body" "Oral region" --substeps 4
```

- `--rigid-span` tracks the length of a segment against the rest mesh. Record several pairs on the same object to detect changes in other directions. The default tolerance is 0.1 mm.
- `--contact` takes a distance in **millimeters**. The report uses **meters**. Review every `contact_intersection` and `contact_gap` on the flagged frames. `upper_bound_m` is an upper bound on the gap between surfaces based on point-to-triangle distances in both directions. Two edges may be closer. The check can miss coincident surfaces, an object entirely inside another mesh, subframe motion and regions outside the groups.
- `--separate` checks two regions that must stay clear of each other. Include opposing surfaces, such as lower teeth that must clear the tongue as it rises to the upper teeth. `--substeps 4` checks geometry every quarter frame from the first frame to the last whole frame. A 72-frame shot yields 285 samples. The report distinguishes `frames` from `geometry_samples`. Motion outside the shot and between sample positions remains unmeasured. Increase the density to 16 if necessary, then watch with the intended shutter settings.
- The inspector checks triangle intersections at every frame. When contact weight reaches 0.9, it also measures the gap. If you request a check and no sampled peak occurs, `unsampled_contact` prompts you to inspect the markers. For Creator previews and Studio FX review, the report must cover every peak actually sampled. Older projects retain the five-channel default.

For aliased controls, pass `--names` with a mapping file for one role. For an alternate cut, add `--cut short`. The inspector requires a mesh parented directly to the armature, a `head` bone and the top of the resting face aligned with rig +Z. It temporarily disables masks in that process, restores them and leaves the scene unsaved. Other modifiers that change vertex counts require a dedicated verification cage. Recheck the masked result using the [material and wardrobe opening audit](look.md).

To create a shape on the study rig, call `add_expression(mesh, "lift_left")` from `modules.blender.characters.speech`. It requires a single-user mesh with relative shape keys and a Basis, registers the channel and sets its initial weight to zero. Sculpt the delta from Basis, test the maximum weight and return to neutral. In the Blender build used for the study, `from_mix=False` determines the source geometry but can still leave a weight of 1.0. Avoid clearing every shape. Some shapes define identity or correct anatomy.

The scene inspector records `neutral_controls`. For registered acting channels and study rig controls without curves, the absolute peak at every frame must be at most 0.001. `undirected_expression` reports the first frame over that limit. If the actor holds an expression throughout the shot, declare the value at the start and end in `expressions`. Inspect unregistered custom controls separately. Artist-authored identity and corrective shapes remain untouched.

Review `active_frames`, `closures`, `gap_m`, `landmarks`, `issues` and `missing`. Default human rig limits are 2 mm for closure, 35 mm for opening and 0.5 mm for penetration. Calibrate those thresholds before applying them to another face. The inspector reads articulation on every frame and expressions at the directed keys. It cannot measure all soft tissue or determine the cause of an emotion.

Prepare one `.face.json` report per speaking role from **the exact portable scene** used for `.materials.json`. In Creator, keep the reports with the `.blend` in `shots/ID/` or use `--scenes reviews/v1` when submitting a preview with the example layout above. Use a new evidence folder for each revision to avoid submitting older versions. In Studio, submit reports at `animation/ID` and include the portable scene checks at `fx/ID`. Quick is for practice. See the [workflow for each mode](../workflow/modes.md).

Use fresh names after changes. Watch close-up, profile and three-quarter views, then check at delivery size. Listen at normal speed first, then compare a crop to the waveform. Log the timestamp, intent, shape change, impact and action. Inspect lips, eyelids, cheeks, jaw joints and tooth penetration. Only a human reviewer can accept the performance.
