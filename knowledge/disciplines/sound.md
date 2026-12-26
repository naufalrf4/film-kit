# Directing sound from dialogue to the final mix

Help the audience tell who's speaking, where an action came from and when to shift attention. Listen with your eyes closed, then check sound against picture at playback speed. Note any lost words, sudden changes of room and contacts that feel late.

## Choose a listening position first

Watch the rough cut and mark every change we need to hear. In a *spotting* session, log the shot ID, action time, leading sound, listener, cleared source, onset and end of the tail. [Disney Animation's editorial team](https://disneyanimation.com/process/editorial--sound/) describes how picture editors, music editors and mixers work together from the temporary tracks onward.

| Layer | What to listen for |
|---|---|
| Dialogue, narration and reactions | Preserve the intention of a line, the breath and the emotional turn. Decide what must remain clear when the audience can't see the lips. |
| Room tone | Record the sound of the space when nobody speaks. Use it to bridge dialogue cuts from the same room and microphone setup. See [iZotope's editing guide](https://www.izotope.com/community/blog/basics-of-room-tone-audio-editing). |
| Ambience | Distant rain, traffic and crowds establish place and time. Separate the continuous bed from occasional events. Listen through loop points for a pattern that gives the repeat away. |
| Foley | Perform movements to picture, such as a coat brushing against a seat, paper folding or a heel landing. Match weight, material, direction and microphone distance. See [Berklee on Foley work](https://www.berklee.edu/career-pathways/foley-engineer). |
| Sound effects (SFX) | Choose recordings or design sounds for machines, automatic doors and offscreen events. Build the attack, body and tail as needed. Remove layers doing the same job. |
| Music | Identify the emotional information the picture leaves open. Distinguish a radio the character hears from a score only the audience hears. Try the scene without music too. |

In [Dolby's interview on *A Quiet Place*](https://www.dolby.com/creator-lab/podcast/a-quiet-place-2019-oscars/), Erik Aadahl and Ethan Van der Ryn discuss bringing the audience into a character's experience of sound. Try listening to a train scene from outside the carriage, then from behind a closed door. Decide what information must still reach the audience.

## Direct the actors and edit the conversation

1. **Name the listener and the objective.** Try two intentions for the line “Wait a moment.” In the first take, stop a friend who's about to leave. In the second, buy time while hiding something. Note differences in breath, word stress, pace and distance to the listener. Try to convey both intentions at the same volume.
2. **Test the exchange.** Play the question and answer in sequence. Leave time for the actor to hear, think and respond. Is the answer a deliberate interruption, or does it follow a look? Use [reference dialogue for casting](https://www.disneyanimation.com/process/casting/) before locking facial animation.
3. **Match listening levels when comparing takes.** Check pronunciation, microphone position and energy on both sides of the edit. Cut in a pause or between sounds of similar shape. Apply a short crossfade to avoid clicks, then listen again to final consonants, breaths and room tone.
4. **Repair only what needs it.** Compare before and after noise reduction. If the voice sounds watery or hiss changes between words, back off the processing. For [automated dialogue replacement (ADR)](https://www.berklee.edu/career-pathways/adr-recordist), match the actor's emotion, jaw movement, distance and room to the picture. Keep the source and edit separate.
5. **Check what a replacement affects.** Put the new take into the full cut. Check lip closures, vowel onsets, hand gestures, the other actor's reply and captions. When sound leads a picture change in a *J-cut* or continues past it in an *L-cut*, make sure listeners can still identify the speaker.

## Why words disappear in a mix

With *frequency masking*, a strong sound reduces sensitivity to another sound at a nearby frequency. With *temporal masking*, a quiet sound can become hard to recognize immediately before or after a loud event. The [Open University](https://www.open.edu/openlearn/mod/oucontent/view.php?id=66030&section=3.4) explains both effects. A *transient* is a rapid change at the onset of a sound, such as the snap of a door latch. The waveform's highest peak may arrive after the listener has already recognized the snap.

**Find the interfering layer.** Play the line alone, then bring back ambience, effects and music one at a time. If the first consonant disappears only under the brakes, move a brake detail that isn't tied to picture or dip its level briefly. If steady hiss masks the line, try cutting a frequency band on the offending source. Recheck in mono. Separation that helped in stereo can disappear when the channels combine.

Ride the level by hand for individual words. A compressor reduces level differences above its threshold. Too fast an *attack* can blunt the initial impact. Too long a *release* can bury the next line. *Ducking* lowers one layer in response to a trigger signal. If music pumps between syllables, listen to the trigger and lengthen recovery gradually, or draw the level changes in an audio editor.

## Build a sense of space and motion

| Cue | Principle and practical test |
|---|---|
| Distance | For an [ideal point source in a free field](https://openstax.org/books/university-physics-volume-1/pages/17-3-sound-intensity), doubling distance leaves one quarter of the intensity, a drop of about 6 dB. Indoors, listen to the ratio of direct sound to reflections. Compare footsteps beside the microphone and at the far end of a corridor. |
| Direction and width | We use differences in arrival time, level and timbre. [Spatialization](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Web_audio_spatialization_basics) can be relative to the listener or anchored in the scene. Pan for horizontal direction. Avoid throwing dialogue from hard left to hard right at every reverse angle. |
| Occlusion | As a door closes, the [obstructed direct path](https://dev.epicgames.com/documentation/unreal-engine/sound-attenuation-in-unreal-engine) can lose energy and high-frequency detail. Vary both with the door opening. Check what still comes through vents or reaches the listener by reflection. |
| Reverberation | Time to the first reflections, reflection density and decay suggest room size and materials. [Adobe's reverb guide](https://helpx.adobe.com/audition/desktop/effects-reference/reverb-effects.html) explains the separate controls. Try a single handclap. If the tail obscures the next word, reduce the reverb level or shorten the decay. |
| Doppler shift | [Approach and recession](https://openstax.org/books/university-physics-volume-1/pages/17-7-the-doppler-effect) affect the received frequency. On a train whistle, time the pitch change to the change in distance. Pan follows direction. A recording of a real pass may already contain the Doppler shift. |

## Music, tension and release

A pulse gives us a time reference, rhythm shapes durations and accents, and tempo sets the rate of the pulse. Harmony creates expectations in context. You can sustain tension by delaying a harmonic resolution, increasing rhythmic density or holding a sound across a cut. Release can come from harmonic stability, fewer layers or sudden silence. Compare two approaches against the scene's purpose.

*Orchestration* assigns roles to instruments according to register, timbre, articulation and relative power. Leave space for dialogue. Try a single instrumental color for the character's inner life, then change the density when the character makes a decision. [Open Music Theory](https://viva.pressbooks.pub/openmusictheory/chapter/core-principles-of-orchestration/) discusses register balance. [Berklee](https://online.berklee.edu/takenote/5-film-scoring-concepts-to-know-for-your-first-movie-score/) considers where a music cue should start and end against picture.

For music cleared for this use, mark the entrance, accents that need to coincide with action, release and remaining tail. Compare two versions at matched loudness. If the score gives away the surprise, bring it in later or leave just the location sound.

## Assemble and measure the final mix

Film Kit groups signals into `vo`, `sfx`, `ambience` and `music`. A *stem* is the mix of one group across the edit. The mixer saves active stems as 32-bit float WAVs and the stereo master as 24-bit PCM at 48 kHz. Put Foley on `sfx` and retain the individual performances separately. The built-in `duck` uses `vo` to reduce `music`. Use an audio editor for EQ, reverb, occlusion and pan automation along a moving path. Save processed versions as new, cleared inputs.

**Sync example.** At 24 fps, a frame spans 2,000 samples at 48 kHz. A shot starts at edit frame 48. A door locks 18 frames into the shot, counting from zero. Contact lands at edit frame 66, or 2.75 seconds. If the transient is 35 ms into the trimmed source, start the clip at 2.715 seconds. For a shot-relative cue, set `frame` to 18 and `offset_ms` to −35. If the transient is already at the start of the trimmed source, leave that offset out. Scrub both ways across the contact, then listen at normal speed.

| Measurement | How to interpret it |
|---|---|
| LUFS and LU | LUFS expresses loudness relative to full scale. LU expresses a difference. [EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf) uses a 400 ms window for momentary loudness and three seconds for short-term loudness. Integrated loudness summarizes the program after gating out sufficiently quiet passages according to the measurement method. |
| Dynamic range and LRA | Listen to the contrast between quiet and loud passages. [Loudness Range](https://tech.ebu.ch/docs/tech/tech3342.pdf) summarizes the distribution of gated short-term loudness. Very short promos offer too little data to rely on LRA. Check local changes and peaks. |
| Sample peak and true peak | Sample peak measures stored digital values. True peak in dBTP estimates peaks in the reconstructed signal, including between samples. A sample peak limiter alone cannot guarantee a clean encode. Follow [ITU-R BS.1770](https://www.itu.int/rec/R-REC-BS.1770/en) and the recipient's specifications. |

**A broadcast example.** If the recipient specifies [EBU R 128](https://tech.ebu.ch/publications/r128) with [supplement s1, version 3, for promos and commercials](https://tech.ebu.ch/docs/r/r128s1v3_0.pdf), the reference is −23 LUFS integrated, a short-term maximum of −18 LUFS and a maximum of −1 dBTP for linear audio. Check the tolerances and distribution conditions in the requested documents. Get the applicable specifications for other destinations.

**Additional mixes.** Make a separate version for small devices only if needed. Adjust dynamic range and the dialogue-to-effects balance, then measure that version again. For multichannel delivery, verify channel order and the stereo downmix in a suitable facility. Film Kit's internal check reads the first mono or stereo track. It does not assess every channel, maximum short-term loudness or LRA.

## Acceptance checks

- [ ] At a reasonable listening level, dialogue is clear on headphones, small speakers and in mono. Ambience stays continuous, breaths sound natural and music leaves the stressed words audible.
- [ ] Check feet, lip closures, doors and reactions against picture at the beginning, middle and end. Log every deliberate offset, including sound across a cut.
- [ ] Measure the master and encode separately using the destination's method. Record actual readings, limits, tools and versions. For effects too short for meaningful LUFS measurements, use onset, duration, peak and a listening test.
- [ ] Listen to the whole encoded master. Check for truncated reverb, clicks, distortion, damaging cancellation in mono and pumping. Save stems, sources and review results for [delivery and accessibility](delivery-access.md).
