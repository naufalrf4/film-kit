---
name: film-audio
description: Direct narration and character dialogue, compare voice takes, spot Foley and effects, align mouth cues or review an animation mix. Use for sound planning, ElevenLabs or local Earshot workflows, lip-sync problems, timing and listening checks.
---

# Direct the soundtrack

Start with the scene, the selected edit and the available recordings. Identify the information the audience should hear first. If the request is a plan, deliver a cue sheet and the choices it tests. Generation, remote processing and publication each require permission for that action.

## Cast a scene, then direct the line

1. Separate the storyteller, the people in the room and all offscreen voices. A narrator can have a distinctive sound. For characters, choose natural voices that fit age, location, dialect, relationships and circumstance. Keep a different licensed voice for each role.
2. Keep an anchor take for each speaker. Note distance, register, habitual pace and pronunciation. Compare the opening, middle and end of the cut back to back at matched levels. Listen for a narrator who sounds like a different person after a scene change.
3. For each cue, write who is listening, what the speaker wants, what they are hiding and which word changes the other person's mind. Mark the breath, emphasis and response. Derive emotional intent from the script and direction. Alignment describes timing.
4. Try one dramatic variable per take. For an attendant asking “Was that your train?”, test the difference between offering help quietly and checking a ticket while holding up the queue. Keep the words and microphone perspective fixed. Listen across the cut before choosing.
5. Preserve idioms and code-switches. Check names, numbers, stress and register with a fluent speaker. Record pronunciation separately from the spelling intended for captions. Keep a line uncertain if no appropriate listener is available.

## Choose a recording path

Use an approved existing take when it carries the performance. For a new recording, capture room tone, clean handles on both sides and a consistent microphone position. Keep the dry recording intact.

In Film Kit, read `docs/guides/audio.md`. Check the example locally with `python -m filmkit.voices config/voices.example.json`. Put the real casting map in a private file. Only the line text goes to the synthesizer. Translate the playable direction into punctuation and, when supported, a restrained tag. With Eleven v4, avoid SSML breaks and place exact gaps in the edit. Confirm current model, language, voice availability and terms before requesting a take. Spend credits only within an authorized limit.

On a timeout, inspect the process, pending request, local receipt, provider history and existing output before retrying. A renamed destination can cause a second charge. Stop at quota. Continue offline with the existing audio when useful.

## Lock speech before picture detail

Use one ID from script to mix to mouth animation. Preserve the exact take and its timing file. Prefer verified phones, then character alignment, then word estimates. Check closures and releases against decoded audio. Inspect the speaker and the listener on the cut. A pause belongs to the person thinking, even if another character is talking.

In Film Kit, see `docs/guides/face.md` for markers and the rig. `--timings en`, `id` and `su` choose spelling rules for mouth cues. They do not select the spoken language. After a take change, verify cues, breaths, captions, reaction timing, mouth shapes and any graphics following speech.

## Spot and mix

Use [the spotting exercise](references/spotting.md) to build perspective and test a transition. Track onset and decay separately. Choose an ambience that can continue under a cut. Add specific Foley to explain motion or weight. Test the scene without music before choosing a cue you have permission to use. Preserve the space around a reveal.

Listen to dialogue alone, the full mix, a mono fold-down and the encoded output. Match the delivery specification for integrated loudness, true peak, channel count and sync. A loudness reading cannot confirm intelligibility, intent or emotional continuity.

Return the selected takes, cue sheet, unprocessed originals, listening notes, file paths and unresolved timing or rights issues. Distinguish what you measured from what you actually heard. Let the director judge the performance.
