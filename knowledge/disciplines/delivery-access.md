# Accessibility, delivery and recovery

Make the story understandable when a viewer cannot see the picture or hear the soundtrack. Match the recipient's specifications, document the origin of every asset and restore the approved version from a separate copy. Start planning while you can still change the script.

## Find information carried by just one channel

Watch the film muted, then listen without picture. Note when you lose a character's reason for acting, a speaker's identity, important text or a change of location. For each gap, decide whether the script can make it clearer, captions can convey it or audio description needs room in the dialogue. Update these notes after each edit. [W3C WAI](https://www.w3.org/WAI/media/av/planning/) explains the benefits of planning for access early.

| Deliverable | Purpose | Review test |
|---|---|---|
| Translated subtitles | Make the conversation understandable in another language. | Review meaning, forms of address, place names, numbers and comic timing with a speaker of the target language. |
| Captions or subtitles for the deaf and hard of hearing (SDH) | Convey speech, speaker identity and meaningful sounds. | Mute the film. Can viewers tell who calls from offscreen and why the actor turns? |
| Audio description | Convey actions, expressions, text and changes of place that the soundtrack leaves out. | Listen without picture. Check that the description preserves surprises and leaves dialogue and decisive sounds clear. |
| [Descriptive transcript](https://www.w3.org/WAI/media/av/transcripts/) | Present dialogue, sound and visual information as text people can revisit or access with assistive technology. | Structure the text by speaker and event order. Try navigating it with a screen reader. |

For prerecorded synchronized media, [WCAG 2.2](https://www.w3.org/TR/WCAG22/) distinguishes several criteria. At Level A, [1.2.2](https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded.html) addresses captions and [1.2.3](https://www.w3.org/WAI/WCAG22/Understanding/audio-description-or-media-alternative-prerecorded.html) allows audio description or a complete alternative for time-based media. Check the exceptions for media clearly labeled as an alternative to text. At Level AA, [1.2.5](https://www.w3.org/WAI/WCAG22/Understanding/audio-description-prerecorded.html) requires audio description. When the main soundtrack already conveys all important visual information, no additional description is needed. A page conformance review must also cover the player and other applicable criteria.

## Write and test captions

1. **Lock the picture and sound version.** Work from the dialogue actually heard in the delivery language. Correct automatic captions by listening again to names, negations, numbers, dialect and overlapping voices. [WAI describes common automated transcription errors](https://www.w3.org/WAI/media/av/captions/).
2. **Choose what to include.** Identify an unclear speaker without revealing an identity prematurely. Describe sounds that change our understanding of the scene, including their source when relevant. Use a cue such as `[latch clicks outside]` only when a listener already has that information. See [DCMP's guidance on sound effects](https://dcmp.org/learn/602-captioning-key---sound-effects-and-music).
3. **Break at phrases.** Put line breaks at [natural pauses](https://dcmp.org/learn/597-captioning-key---text). Keep full names together and numbers with their units. Avoid showing the answer before the question finishes when the pause carries meaning.
4. **Calculate reading load.** Divide the recipient's character count by the duration in seconds. Check reading speed, line length, line count and timing gaps against the destination's rules. If a cue is too fast, look for room to extend it. Shorten the wording only if you can preserve its meaning.
5. **Test the destination player.** Check reflow on phones, widescreen displays and vertical versions. Keep captions clear of mouths, map text, speaker labels, credits and player controls. Viewers can switch closed captions on or off. Open captions are part of the picture. Prevent duplicate displays and retain a clean master.

**A recipient-specific example.** [Netflix's Indonesian timed text guide](https://partnerhelp.netflixstudios.com/hc/en-us/articles/216009727-Indonesian-Timed-Text-Style-Guide) specifies 42 characters per line. General subtitle limits are 17 characters per second for adults and 13 for children. SDH limits are 20 and 17 respectively. The [counting method](https://partnerhelp.netflixstudios.com/hc/en-us/articles/115001352212-How-is-reading-speed-measured-Do-punctuation-and-spaces-count) includes spaces and punctuation. Use these numbers only for profiles that call for them.

**Timing exercise.** At 24 fps, the edit interval `[24,54)` lasts 1.25 seconds. The first English cue has 21 characters, or 16.8 characters per second. Repeat the calculation with your own translation and apply the limits for that language and audience. The sound of the lock starts at frame 66. [WebVTT](https://www.w3.org/TR/webvtt1/) measures time from the start of the media.

```text
WEBVTT

00:00:01.000 --> 00:00:02.250
Just a moment, ma’am.

00:00:02.750 --> 00:00:04.000
[door locks]
```

Use the second cue if listeners can already identify the lock. If all they hear is a click from an unknown source, describe the click alone. In [this account of captioning *Stranger Things*](https://www.netflix.com/tudum/articles/stranger-things-season-4-captions), caption writer Jeff T. and quality checker Karli Webster discuss choosing words for unusual sounds. Ask a second reviewer to explain the action using captions alone and compare their account with what listeners hear.

## Audio description and legibility

Lead with who does what and which changes affect the next event. “The mother slips a ticket into her child's pocket” describes the action. If we see only the hand movement, leave the motive open. Read essential text, including arrow directions or station names. Keep terms and character names consistent throughout. Follow [DCMP's writing guidance](https://dcmp.org/learn/617).

Map pauses in the dialogue and time a natural reading. If the gap after a door click is too short, move a detail that won't spoil the reveal to an earlier pause. Consider integrating description into the narration from the start or making an [extended description version](https://www.w3.org/WAI/media/av/description/) that pauses the picture. A new duration requires revised captions, timing markers and mix. Listen to the entire [final mix](sound.md) with description.

### Check the display and controls

- Test titles and captions over the brightest and darkest backgrounds. Under [WCAG 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), the minimum contrast ratios are 4.5:1 for ordinary text and 3:1 for large text as defined there. Add a backing panel if contrast changes during a camera move. Distinguish map routes by shape or label as well as color.
- Check the finished version for flashes from rapid cuts, lightning and contrast changes. [WCAG 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) limits flashes to three in any one-second period unless the flashing falls below the general and red flash thresholds. When in doubt, reduce the effect or run an appropriate analysis. A contact sheet cannot check these thresholds.
- Test an [accessible player](https://www.w3.org/WAI/media/av/player/) with a keyboard and screen reader. Verify visible focus, clear language labels, track switching and usable play, pause and volume controls. Log the devices tested and any user tests still outstanding.

## Prepare for the destination

Record the approved version, recipient, language and purpose of each file. Film Kit's standard path produces an SDR MP4. Prepare captions, described versions, transcripts or specialist packages separately as requested. Check which tracks the recipient can actually select in their player.

| Destination | Agree on and verify |
|---|---|
| Online video | Container, codec, resolution, orientation, frame rate, progressive or interlaced scanning, primaries, transfer curve, matrix and color range. [YouTube's example](https://support.google.com/youtube/answer/1722171?hl=en) supports MP4 with H.264 and 48 kHz AAC-LC audio, recommends BT.709 for SDR and calls for the source frame rate. [Basic SubRip](https://support.google.com/youtube/answer/2734698?hl=en) uses UTF-8 text and does not preserve styling. |
| Editor or broadcaster | Starting timecode, exact frame rate including fractional rates, handles, textless master, version number, codec, bit depth, channel order, loudness target and peak limits. Supply required language mixes and stems. Confirm the recipient's supported [TTML](https://www.w3.org/TR/ttml2/) profile. Changing 23.976 to 24 requires an explicit timing decision. |
| Cinema or institutional screening | If the recipient requests a Digital Cinema Package (DCP), use a facility equipped to package and test it. For multiple languages or versions, check whether the recipient wants IMF. The [Library of Congress](https://www.loc.gov/preservation/resources/rfs/moving.html) distinguishes requirements for motion picture film and file-based video. |

For every version, inspect the start, middle, end and joins. Check duration, frame count, language tags, channel layout, sync, color shifts and credits. Play the final encode all the way through. If the distributor transcodes it, check again once the destination version is available and the owner authorizes access.

## Document origins, rights and restrictions

*Provenance* records an asset's origin and changes. In `assets/SOURCES.md`, connect asset and shot IDs to creators, rights holders, sources, acquisition dates, versions, checksums, permissions, modifications, territories, expiration dates and credit instructions. Restrict access to confidential permission records. Check permission to share raw sources separately from permission to use them in the film.

- For [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), give appropriate credit, link to the license and indicate changes. Check the conditions of [each CC license](https://creativecommons.org/cc-licenses/). The [Creative Commons FAQ](https://creativecommons.org/faq/) treats synchronizing music to moving images as an adaptation. An ND license alone is insufficient to share that synchronization.
- For music, check rights to the composition and the specific recording separately. Also check performances, voices, photographs of people, fonts, textures, location data and recorded conversations. Hold unclear assets out of public packages until you have evidence or a cleared replacement.
- For maps based on OpenStreetMap, follow the [OSMF film attribution guidance](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines). If a map fills most of the screen, the usual approach is a readable credit in a corner of the map as well as in the closing credits or description. Include [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and the copyright page address in the closing credits or description. Check any separate map tile provider terms.
- When a recipient uses [Content Credentials](https://c2pa.org/faqs/), inspect the history available in the delivered file. Keep evidence of licenses and consent separately for the audit.

## Archive the film and rehearse recovery

1. **Separate sources, master and viewing copies.** Preserve cleared originals, the edit, code, software versions, color configuration, visual references, stems, captions, descriptions and decisions. Keep the master independent of disposable caches. For archives that accept it, [FFV1 version 3](https://www.rfc-editor.org/rfc/rfc9043.html) in Matroska is one of the [Library of Congress options](https://www.loc.gov/preservation/resources/rfs/moving.html). Transcoding a compressed MP4 to a lossless format cannot recover discarded detail.
2. **Build an inventory.** Record each file's relative path, size and SHA-256. [BagIt](https://www.rfc-editor.org/rfc/rfc8493.html) offers a package structure if required. Keep copies in separate authorized locations with different exposure to damage. Limit access to personal and licensed material. Use the [NDSA Levels](https://www.ndsa.org/publications/levels-of-digital-preservation/) to assess storage resilience.
3. **Practice recovery.** Restore to an empty location, verify the inventory and checksums and open the edit independently of the original machine. Play the master and test a shot that depends on textures, audio and captions. If a checksum differs, isolate the damaged copy and locate a good one. For deliberate migration, retain a change log and [new checksums](https://www.dpconline.org/handbook/technical-solutions-and-tools/fixity-and-checksums).
4. **Distinguish recovery from restoration.** Recovery finds an intact copy of a missing version. Restoration addresses damage to the content and requires evidence for each intervention. Retain raw sources, a frame-by-frame repair map, comparisons and uncertainties. Follow [FIAF principles](https://www.fiafnet.org/pages/E-Resources/Digital-Statement-part-III.html). For *The Farmer's Wife*, [BFI archivist Kieron Webb](https://www.bfi.org.uk/features/restoring-hitchcock-2-reconstructing-intertitles) describes scanning reels from a second print when scratches on the first were hard to repair without artifacts.

## Acceptance checks

- [ ] Captions and descriptions match the correct edit and language. Essential information comes through without picture or without sound. Identify any tests you couldn't complete.
- [ ] Picture, sound, text and player behavior meet the recipient's specifications. Reviewers have watched and heard the encode. Each finding has a time reference and a decision.
- [ ] Asset rights and credits cover the version and distribution territory. No restricted file travels without permission.
- [ ] The archive can be recovered elsewhere. Log the test date, version identity, file checks and any dependencies still unavailable.
