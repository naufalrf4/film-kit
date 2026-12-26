# Telling a story through action

Turn a premise into a scene actors can play, a camera can capture and an editor can cut. Test whether viewers understand why the character acts, what failure would cost and what the final choice means.

## Who wants what, and why now?

The order in which events happen can differ from the order in which the audience learns about them. A character may have known what a letter said since breakfast. We might first see it near the end. A three-act structure helps you check the setup, mounting pressure and resolution. Give each part as much time as this story needs. See the [narrative chapter in the University of Arkansas's *Moving Pictures*](https://uark.pressbooks.pub/movingpictures/chapter/narrative/).

*Motivation* explains why the goal matters. *Conflict* arises when a character's efforts clash with another person, the situation or their own impulses. The *stakes* are what they stand to lose. A *beat* marks a change in intention, information or relationship. To assess a character's *arc*, compare two choices made under similar pressure. A character can stand firm while the audience's understanding changes.

| Story beat | Question for the writer | Evidence on screen |
|---|---|---|
| Opening and setup | What must we know for the next event to matter? | A whistle sounds. The traveler reaches for a bag. The edge of a ticket shows in one hand. |
| Escalation | Which option has just disappeared? | The doors close. The last carriage rolls away. |
| Climax | Which choice decides the outcome? | The traveler stops running and unfolds the ticket. |
| Payoff and consequence | Which clue now means something different? | The word TOMORROW explains the smile. The grip on the bag slackens. |

In [Pixar's synopsis of *Piper*](https://www.pixar.com/piper), a hungry hatchling has to find food in sand washed by waves. The setting holds both the goal and the obstacle. Look for a similar connection between what your character needs and the space they must cross.

## From premise to screenplay

1. Write one sentence naming the character, goal, obstacle and risk. For each scene, track what the character and the audience know going in and coming out.
2. Write the scene heading and the action we can see or hear. Add speaker names and dialogue where needed. The [Academy's sample screenplay](https://www.oscars.org/sites/oscars/files/scriptsample.pdf) shows how to separate these elements. Keep lens and coverage decisions in the shot list.
3. Find an action that reveals the *subtext*, the intention beneath the words. Someone says “We've still got time” while hiding a watch from a friend. Does the gesture help us read the intention? See [NYFA on how actors interpret subtext](https://www.nyfa.edu/student-resources/the-importance-of-subtext-for-actors/).
4. Storyboard the action. Give each shot a stable ID and describe what changes in its `beat` field in `film.json`. Cut an animatic. Watch it without dialogue, then with sound. Identify what the movement, written text and audio each tell us.

## Timing and meaning

**Comedy and drama.** Set up an expectation, let it become plausible, then overturn it with one detail. Compare ending on the detail with holding for the reaction. In drama, protect the time it takes the character to change their mind. Repeated beats with no new consequence can usually go.

**Suspense and surprise.** For suspense, let the audience see the departure board before the traveler does. For surprise, withhold that information until the last action. The [Yale National Initiative](https://teachers.yale.edu/curriculum/units/2015/4/1/6) explores the distinction through Hitchcock's interviews with Truffaut. Mark when the picture, narration, sound effects or text first give the answer away.

**A scene without dialogue.** As the [BFI notes about *Modern Times* (1936)](https://www.bfi.org.uk/film/4cdccc6d-f143-506d-a2b1-4c34605cb088/modern-times), Chaplin kept using intertitles while introducing sound effects and human voices. Stage a scene using only changes in distance, gaze and hand movement. Add back one sound. If it changes the audience's guess, decide how early to let them hear it.

**Symbols and visual metaphors.** A folded ticket can come to stand for hesitation if the character folds it shut each time a choice arises. Cutting from a closing door to a clenched hand can connect an external obstacle to a state of mind. Try removing the repetition or the cut. Keep it if it adds meaning while leaving the action clear.

## Platform exercise

> **EXT. TRAIN PLATFORM – LATE AFTERNOON**
>
> A whistle. Rani hoists her bag. The last train pulls away.
>
> Rani stops. She smooths the ticket with her thumb. A small smile.
>
> Under the fold, one word. TOMORROW.

For an Indonesian translation, print *BESOK* on the ticket. At 30 fps the `platform` shot lasts 75 frames. On `ticket`, `story.reveal` is 4 and `hold` is 20. The word first appears at edit frame 79. The planned reading window spans frames 79–98, about 0.67 seconds. Test that duration on the intended screen. If viewers see the word on the first frame, change the finger pose or cut point. Moving an annotation alone leaves the image untouched.

If the same obstacle keeps returning, give each failure a consequence. If the ending feels arbitrary, plant a clue earlier. If the narration describes what we can already see, mute the line and listen to the rhythm again.

## Review the cut

- [ ] A first-time viewer can describe the goal, obstacle and decisive choice in their own words.
- [ ] With dialogue muted, gestures and props convey the information assigned to them.
- [ ] The review distinguishes the planned reveal frame from the first frame where the clue can actually be seen or heard. Recheck it after [editing](camera-editing.md).

Accept the scene when a new viewer can follow the chain of events, recognize what changed at the end and read the clue in time without coaching. Record any interpretation you deliberately leave open.
