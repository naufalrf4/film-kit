# Spot the station sequence

## Work in two clocks

Use the program frame rate and the source recording's time origin. In the station example, program frame 75 is 2.5 seconds at 30 fps. The planned reveal is at frame 79, about 2.633 seconds. Use a proxy for this check. The starter card discloses the whole beat as soon as the insert begins. At 48 kHz those two picture boundaries fall at samples 120,000 and 126,400. Preserve the untrimmed source and keep offsets in the cue sheet. For other frame rates, calculate each boundary from the absolute position to avoid cumulative rounding.

This is one possible sound design for the silent performance. The cue names below are planning notes.

| Cue | Intended onset | Perspective and purpose | Verify |
|---|---|---|---|
| Platform air | First picture | A steady distant street bed and a light canopy reflection locate the station. | No obvious loop or abrupt ambience change at frame 75. |
| Departure whistle | On the departing train | Let it move away with the train. Carry the tail over the insert. | Its pitch and level leave room for the ticket. |
| Paper | Just before the insert | Bring the friction close as Rani lifts her hand. Try 80 ms early as a first comparison. | The audible attack belongs to the visible gesture. A cue can contain silent lead-in. |
| Breath | After the date is legible | A short release of tension can replace a line. | It should feel like the same actor, with no early giveaway. |

For voice-heavy work, add columns for line ID, character, anchor take, selected take, intention, source trim, shot offset, accent, response and caption text. Ask which sound can be removed before adding another layer.

## Choose and position effects

- Favor a recording that already has the right scale and surface. For a bench, one creak at weight transfer may be more persuasive than constant movement noise.
- Try Earshot locally for a controllable transient. Run `python -m filmkit doctor --audio` first. `python -m filmkit.effects earshot "small mechanical switch click" audio/sfx/switch-01.wav --seed 17` prints a proposal. Review the proposed execution in `docs/guides/audio.md` before committing resources.
- Compare the dry source to the scene. Use level, direct-to-reverberant balance, filtering and timing to place it in space. Panning alone cannot distinguish a sound behind glass from a sound beside the camera.
- For a licensed score, locate the accent by ear and line it up with the picture. Verify the impact at playback speed. Keep a version without music for comparison.

## Listen and document

For a project with a configured cue sheet and approved source files, use a new review name.

```sh
python -m filmkit.story
python -m filmkit mix --review station-01
python -m filmkit.listen master reviews/station-01.mix.wav
```

If the mix pumps, solo the trigger and the bed, then inspect overlapping regions. If speech is thin in mono, check phase and stereo processing before adding level. For sync drift, compare an early and a late transient. A constant offset suggests trimming or start time. Growing error suggests the wrong rate or time stretch. Check the decoder and actual encoded output.

In Creator, attach the reviewed WAV with `--mix` to a preview submission. Studio needs sound evidence at its sound stage. For a direct program, supply its actual file. Quick has no production authority. Record the filename, timestamp, listener, playback system, measurement, cause, proposed change and what remains unheard. See `docs/guides/listen.md` for measurement limits.
