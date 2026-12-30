# Direct the sound and place cues

Work from the film project root. Keep scene direction in `story/script.md`. On each listen, note the time, the word that needs emphasis, what the character wants and what changes in the delivery. Lock the take before animating the mouth or setting the final pauses.

## Cast the script

1. Separate narration, dialogue, reactions, breaths and exertion sounds. Give every utterance an ID. Use the same ID in the script, `lines[].id`, `story.vo[].id`, the `vo` cue and, when the mouth is visible, `speech[].cue`.
2. Copy `config/voices.example.json` to `config/voices.local.json`. Use `kind=character` and `style=natural` for characters. Narrators can use `distinctive`. Choose a different voice you have permission to use for each role. Keep age, dialect, microphone distance and energy consistent across takes. Older maps that use strings still load as `legacy` and need a casting review.
3. Give each line an `intent` and an `emotion`. Imagine the attendant wishing they could stop the train without embarrassing Rani. Ask “Was that your train?” quietly, stress “your” and wait for Rani's eyes to shift to the ticket. These notes guide the director. Only `text` goes to speech synthesis. Spell out numbers and names as they should sound. Keep the spelling for on-screen text separately.
4. Test a line that reveals the accent, consonants and a change of attitude. Match the playback levels. Listen to the end of the previous line, the test line and the other actor's response together. Does the reply come too soon? Do the emotional direction and voice still fit? For narration, play the opening, middle and closing in sequence.

```sh
python -m filmkit doctor --audio
python -m filmkit.voices config/voices.example.json
python -m filmkit.voices config/voices.local.json
```

The last two commands check the script and show IDs, roles, text lengths and a summary of each request fingerprint. They require no account. `doctor --audio` uses the Earshot CLI for a local sound check. The ElevenLabs version check does not verify credentials or account balance.

### Generate one Eleven v4 take

Once you have approval for the voice rights, the material to upload and the cost, run **one command for one take**. This example uses the ElevenLabs CLI and the [`eleven_v4` model](https://elevenlabs.io/docs/overview/models). Choose an unused output name. If your CLI version differs, check `elevenlabs text-to-speech convert_with_timestamps --help`.

```sh
python -m filmkit.voices config/voices.local.json --generate answer --output audio/dialogue/answer-01.mp3 --timings en
```

`--timings en` selects the spelling rules used to derive mouth cues. The other options are `id` and `su`. The script, model and voice determine the spoken language and performance. Omit the timing option for ordinary speech generation. Use a short direction such as `[relieved]` only when it suits the voice and the character's change of intent. Vary one thing per take. For v4, check slash-delimited IPA pronunciation on a test phrase. Set precise pauses on the timeline. The validator rejects `<break>` and text made up entirely of tags. See the [model and pronunciation guidance](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) and the [timestamp response format](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps).

A timed take includes `answer-01.mp3.mouth.local.json`. Keep the original recording and markers together. Check [facial animation and lip closures](face.md) against decoded audio. If you change the tempo, create new markers for the revised file. Get permission before sending private material to any other service.

**If the connection drops**, check the running process, the `.pending/` folder next to the output, the `.local.json` file and the provider's request history. Film Kit retains the timed response in that folder until verification succeeds. Recover any completed output. Hold off on another request while the charge or request status is unclear. A new output name creates a separate request. If you reach the quota, continue offline.

### When the script or cast changes

Run `python -m filmkit.story --strict` before blocking the mouth and `python -m filmkit.gates impact` after production revisions. When you use `voices` and named VO cues, Film Kit checks the `.local.json` receipt beside the recording. It contains only the request fingerprint, audio fingerprint and duration. Archive it privately with the original take. You can use an actor's raw recording without a provider receipt. Listen to it and confirm the performer and permissions directly.

- `stale_take` means the original request or audio no longer matches. Check the ID, script version, casting, take and trim. Restore the correct selection. This check never orders another take.
- `cast_role` means the role in `story.vo` differs from the role for that ID in the script. You can use a pseudonym for `voice` in continuity notes. Keep provider IDs local.
- `vo_unmeasured` appears when cue timing is missing. Declared lines without an audio source block a Creator preview or Studio sound submission. For an external master, include separate timing measurements and a listening record.
- If `intent` or `emotion` changes, review the sound and revisit animation on shots that show the line. Adjust the poses to the performance direction. Editing the notes alone leaves lip markers in place.

## Build sound around the action

Watch the clip without music. Mark contacts the audience must hear, deliberate off-screen action, changes of space and moments of silence. Choose the leading sound for each beat. Keep ambience clear of consonants. Listen to a door from the corridor and again from inside the train. Adjust its attack, spectrum and balance of direct sound to reflections for the camera position.

Start with suitable recordings you have permission to use. [Earshot](https://github.com/Leonxlnx/earshot) can create simple effects locally. The ElevenLabs effects adapter produces one MP3. Both examples print the proposed command by default. Add `--generate` only after confirming the source, permissions and usage limits.

```sh
python -m filmkit.effects earshot "short button click" audio/sfx/button-01.wav --seed 17
python -m filmkit.effects elevenlabs "One paper ticket torn slowly, close dry recording, quiet room" audio/sfx/tear-01.mp3
```

For footsteps, clear the [walk audit](motion.md) first. Prepare mono 48 kHz PCM WAV files trimmed just before each transient. The first argument after `--` names the armature carrying `filmkit_walk` data. Give each character a distinct prefix.

```sh
blender -b --factory-startup --disable-autoexec shots/platform/walk.blend --python-exit-code 1 -P .filmkit/modules/blender/tools/footsteps.py -- Visitor platform audio/steps-01.json audio/sfx/a.wav audio/sfx/b.wav --prefix visitor --gain-db -6
```

Audition the results and copy the selected `cues` entries into the mix. The helper detects when a foot plants, accounts for `in` and limits pan to ±0.7. A foot already planted at the start of the animation triggers no sound. Check for tails cut short at edits, variation between shoe soles, surface material and the camera's perspective.

## Mix at 48 kHz

Choose one source in `config/audio.json`. Use `audio` for a single master or `mix` for editable tracks. Add `voices` for a local voice script. This example assumes all referenced files exist.

```json
{"audio": null, "mix": "audio/mix.json", "voices": "config/voices.local.json"}
```

Copy `config/mix.example.json` if useful. It assumes a four-second film. Use recordings cleared for the production, register every source in the [asset manifest](assets.md) and list the source IDs in `audio_assets` in the production audio configuration. Check music permissions and attribution. Mark accents against a supplied recording or one available to you through an authorized production library.

- `frame` counts from the start of the edit, or from the first displayed frame of `shot` when specified. `offset_ms` can be negative. For an impact on frame 60 at 30 fps with a recorded onset 80 ms into the file, set `frame=60` and `offset_ms=-80`. Playback starts at 1.92 seconds.
- `trim_ms` removes time from the head of a source. `length_ms` sets the duration, including `fade_in_ms` and `fade_out_ms`. Check the transient after trimming. Cues may cross cuts as long as they stay inside the film.
- `pan` ranges from −1 to 1. Mono sources use equal-power panning. For stereo sources, listen to the left and right balance after gain changes.
- Set `gain_db` per cue. The mix uses the `vo`, `ambience`, `sfx` and `music` buses as needed. `duck` lowers the music under active VO. Global gain comes before the limiter. Compare a quiet line with and without ducking.

```sh
python -m filmkit.story
python -m filmkit mix --review cafe-01
python -m filmkit preview renders/previews/sound-01.mp4
```

The mixer prints the cache paths for the float32 stems and 24-bit stereo WAV master. `--review cafe-01` also saves a separate copy at `reviews/cafe-01.mix.wav`. Pick a new name for every revision. Listen on a phone, on headphones and in mono. Measure [LUFS, true peak and duration](listen.md) again on the MP4. Compare [sound onsets against frames](review.md#check-sound-and-motion-together) for stressed words, footsteps and reveals. Log what you heard and the picture version you played.

## Attach the reviewed audio

- **Quick** uses listening notes for practice. Record the version, time of each issue and correction.
- **Creator** submits picture and sound together after story approval. For this example, use `python -m filmkit.gates submit preview renders/previews/sound-01.mp4 --mix reviews/cafe-01.mix.wav`. If following the [Blender example](farm.md), add `--scenes reviews/v1`. For a direct `audio` source, omit `--mix`. Film Kit includes the recording automatically. For deliberate silence, set `"silent": true` in `film.json` and omit audio sources and `speech`.
- **Studio** submits `sound` separately. Include exactly one reviewed `.mix.wav` or the direct `audio` file, plus notes, relevant stems and measurements. For a silent film, include the reason and evidence for that choice.

In [both production modes](../workflow/modes.md), mix submission checks a fresh mix made from registered sources in a temporary directory. If the hashes differ, check tool versions, sources and cache. `finish` uses the reviewed copy even after you clear the cache. Check the AAC after encoding. A music-only revision needs another review and can usually reuse existing frames. Dialogue changes that drive lip movement may require fresh renders of the affected shots.
