# Check the story and continuity

Run these commands from the root of your film project to see the shot order and timing. The station example uses two shots, `platform` and `ticket`.

```sh
python -m filmkit brief --human
python -m filmkit.story --strict
```

1. Put the scene's purpose and production constraints in `story/brief.md`. Write the action, dialogue and pauses in `story/script.md`. In `story/storyboard.md`, note what the audience knows on each side of every cut. Use the shot IDs from `film.json`.
2. Give each shot a `beat` that describes the change the audience should notice. Add the shot's purpose and visual references to `shots/ID/brief.md`. Keep the running order and timing in the edit manifest. If the ending is hard to follow, revisit [story structure](../../knowledge/disciplines/story.md) and [editing](../../knowledge/disciplines/camera-editing.md).
3. Read `count` for the total number of findings and `issues` for details of the first 12. With `--strict`, exit code 1 means the check found a possible problem. Code 2 means the input or command was invalid. Correct the cause and run the check again.

## Match the cut to the ticket

In `platform`, set `story.focus_out` to `"ticket"`. In the incoming shot, `ticket`, use this object as the value of `story`.

```json
{
  "transition": "match",
  "focus_in": "ticket",
  "direction": {"rani": "right"},
  "identity": {"rani-jacket": "red"},
  "min_frames": 25,
  "reveal": 4,
  "hold": 20
}
```

All `story` annotations are optional. Repeat direction and identity tags wherever you want the checker to compare appearances.

| Finding | What to check |
|---|---|
| `match_focus` | A `match` on the incoming shot compares its `focus_in` with the preceding shot's `focus_out`. Use `cut` for a straight cut. |
| `direction_flip` | Check a switch between `left` and `right` for the same subject in consecutive shots. Use `neutral` when screen direction is unclear, or `"transition":"reset"` when you reestablish the geography and orientation. |
| `identity_change` | Compare the subject with its last appearance. If Rani changes jackets, add `"changes":{"rani-jacket":"Rani changed clothes after the rain"}` to the shot where the change occurs. |
| `short_shot`, `reveal_outside`, `short_hold` | The duration, `out − in`, must allow time for the reveal and the hold. The `reveal` frame counts as the first frame of `hold`. Without `min_frames`, the checker flags shots shorter than a quarter of a second. |

### Three ways to count frames

- **Source frames** span `[in, out)`. Frame `out` is excluded.
- **Shot frames** start at zero on the first frame shown. Both `story.reveal` and a cue's `frame` use this count when the cue specifies a `shot`. With `in` set to 12 and `reveal` set to 4, inspect source frame 16.
- **Film frames** start at zero and include the durations of all preceding shots. At 30 fps, `platform` lasts 75 frames. The word “TOMORROW” should become legible on film frame 79, or 75 + 4. Both `issues[].frame` and review sheets for the entire film use film frames.

A timing card displays the entire beat at the cut, including “TOMORROW” at frame 75. The reveal field describes the intended action. Test the word against moving footage at frames 78 and 79. The minimum hold ends at 98. The shot brief asks for legibility through frame 119.

## Add dialogue

The station scene starts without dialogue. To try a spoken version, [copy the manifest](review.md#create-an-alternate-cut) to `edits/dialogue.json`. Set the language and voice direction for this cut. Add the following property to `story` in `ticket`.

```json
{"vo":[{"id":"answer","role":"passenger","voice":"rani-a","after_reveal":true}]}
```

- **With a [mix](audio.md)**, give the `vo` bus cue the unique ID `answer`, set `shot` to `ticket` and `frame` to 4. Point the manifest's `config.audio` at the configuration for this cut. Run `python -m filmkit.story --cut dialogue --strict`. Give the phrase that gives away the surprise its own cue. `after_reveal` checks the cue's start, including any leading silence.
- **Without a mix**, use timing measured in your editor. The example below represents a 120-frame cut at 30 fps. Save it as `reviews/dialogue-v1.json` and substitute your measurements. At 48 kHz, `start` counts samples from the start of the film and `length` is the cue length in samples. Use either `--timing` or `mix`, never both.

```json
{
  "samples": 192000,
  "cues": [
    {"id":"answer","bus":"vo","shot":"ticket","start":126400,"length":24000}
  ]
}
```

```sh
python -m filmkit.story --cut dialogue --timing reviews/dialogue-v1.json --strict
```

Sample 126400 lands exactly on frame 79. Sample 126399 triggers `vo_before_reveal`. Without timing data, `vo_unmeasured` flags lines that still need measurement. You can omit `role` and `voice` together. Use local voice aliases and keep provider IDs out of the script.

**J-cuts and L-cuts.** Set the incoming shot's `transition` to `j-cut` or `l-cut`. The cue must start before the cut and end after it. For a J-cut, assign the cue's `shot` to the incoming shot. For an L-cut, assign it to the outgoing shot. If two lines deliberately overlap, add `"overlap_with":["other-cue-id"]` to one of the `story.vo` entries. Listen through the end of both takes.

## Record what you reviewed

Play the animatic and inspect the [sync sheet](review.md#check-sound-and-motion-together). Compare when the ticket becomes legible, when the line starts and when the caption appears. At what point does the audience understand Rani's smile? Repeat the check after any change to a cue ID, the sound or the cut. The checker can compare only annotations and timing. Log your observations, shot ID, frame and location of the evidence in `story/notes.md`.

Follow the [workflow for your mode](../workflow/modes.md). Include `--cut dialogue` when reviewing the dialogue version.

- **Quick** records a practice review with `python -m filmkit review story reviews/story-v1.md` once you have written the review file.
- **Creator** uses `python -m filmkit.gates submit story` after reviewer registration. Inspect the submitted copies of the brief, script and beats. The filmmaker records a decision before reviewing the preview.
- **Studio** starts with `python -m filmkit.gates status development` and follows the [stage approvals](../workflow/stages.md). Attach the exact script version you reviewed.
