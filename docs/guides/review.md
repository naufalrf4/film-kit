# Edit, composite and check the master

Run these commands from the **film project root**. Give every output and review file a new name. The first example uses the station edit at 30 fps. The last frame of `platform` is 74 and `ticket` starts at 75. Adjust the frame numbers to suit your cut.

```sh
python -m filmkit brief --human
python -m filmkit.story --strict
python -m filmkit preview renders/previews/edit-v1.mp4
python -m filmkit.qc renders/previews/edit-v1.mp4 reviews/animatic-v1.qc.json --preview
python -m filmkit.sheet renders/previews/edit-v1.mp4 reviews/animatic-v1.png --edit --mark 74 --mark 75 --mark 79
```

Watch the entire film at playback speed. Check the reason for each cut, screen direction, eyelines, reading time and changes in mood. `preview` produces a 540-pixel-wide animatic with review markings. A Blender shot without a `proxy` gets a text card that shows only its duration. Use a still or clip covering the full source frame to judge composition. When a shot has both a `proxy` and a `plate`, the preview uses the `proxy`.

## Create an alternate cut

Save a snapshot of the current edit and copy the full manifest to `edits/short.json`. Both commands refuse to overwrite existing files.

```sh
python -m filmkit snapshot reviews/main-v1.json
python -c "with open('film.json','rb') as src, open('edits/short.json','xb') as dst: dst.write(src.read())"
```

Change the running order, frame ranges, layers or sound mix in the copy. Paths still resolve from the film project root. Keep the shot ID when the source stays the same. If both cuts refer to `config/audio.json`, copy the configuration and the mix before editing them. Point the short cut's `config.audio` at the new configuration. Recheck [story and cue timing](story.md).

```sh
python -m filmkit plan --cut short --since reviews/main-v1.json
python -m filmkit.story --cut short --strict
python -m filmkit preview renders/previews/short-v1.mp4 --cut short
python -m filmkit.sheet renders/previews/short-v1.mp4 reviews/short-v1.png --cut short
python -m filmkit.qc renders/previews/short-v1.mp4 reviews/short-v1.qc.json --preview --cut short
```

Read `visual_ranges` and `frames` for 3D work, `composite_shots` for compositing and `audio_changed` for sound. A grade-only change should require zero new 3D frames. In production, also run `python -m filmkit.gates impact --cut short`. You may need another review even when you can reuse every frame. See [render jobs](farm.md) and [revision workflows](../workflow/modes.md). Include `--cut short` consistently, including on `brief`, `finish` and reviews of this cut.

## Plates, crops and layers

**Separate example at 24 fps.** Prepare 48 PNGs numbered 00127 through 00174 at 1080 × 1920. Import them with `python -m filmkit.plates renders/frames/take-00127.png assets/plates/platform-v1 --count 48 --fps 24`. Archive the [source and permissions](assets.md). Set `config/visual.json` to the source dimensions and frame rate.

For this 4:5 edit, use the following entry in `shots` and supply a transparent `graphics/location.png`. In production, register `plate.json` and the image files in `assets/manifest.json` and list the asset IDs on the shot.

```json
{
  "id":"platform", "beat":"The station name appears as the train stops.",
  "plate":"assets/plates/platform-v1", "in":6, "out":42,
  "crop":[0,285,1080,1350],
  "grade":{"contrast":1.055,"saturation":1.085,"bloom":0.34,"radius":12,"threshold":0.58},
  "layers":[
    {"id":"location","file":"graphics/location.png","in":10,"out":38,
     "at":[64,1080],"to":[64,1048],"fade":[6,6]}
  ]
}
```

1. **Source.** Plate numbering starts at zero after import. This shot uses frames 6 through 41, a total of 36. Give each shot one picture source, either `plate`, Blender `inputs` or [standalone graphics](graphics.md). `finish` checks the hashes of the frames you use.
2. **Crop.** Specify x, y, width and height in pixels from the top left. Keep the source dimensions in the film configuration. Use the same even crop dimensions throughout the cut. The crop position can vary. A `base` design already uses the output dimensions and cannot take a `crop`.
3. **Color.** Grading runs after cropping, in 16-bit RGB on display-referred images. Neutral contrast and saturation are both 1. `bloom` blends blurred highlights into the image before graphics. Both `bloom` and `threshold` range from 0 to 1. `radius` uses output pixels. Watch skin, highlights, halos, repeating patterns and shadows in motion.
4. **Layers.** Layer `in` and `out` use source frame numbers. The example layer begins four frames into the shot and lasts 28 frames. Use a transparent PNG or a clip with straight alpha. Match the clip's frame rate to the film and its frame count to the layer duration. `at` and `to` position the top-left corner in pixels after cropping. `fade` sets the fade-in and fade-out lengths. Leave at least one frame at full opacity.
5. **Stacking order.** Later layers cover earlier ones. A design with `design.mode` set to `overlay` sits on top. Check edges against light and dark backgrounds. Put post-production artwork in `layers` or `design`. `finish` rejects a nonempty global `graphics` file list.

## Inspect motion and fine detail

```sh
python -m filmkit.crops renders/previews/edit-v1.mp4 reviews/ratios-v1.png --mark 79 --ratio 4:5 --ratio 1:1
python -m filmkit.compare renders/previews/edit-v1.mp4 renders/previews/edit-v2.mp4 reviews/ticket-v2.png --mark 79 --crop 20 200 480 420
python -m filmkit.temporal renders/previews/platform-motion-v1.mp4
python -m filmkit.sheet renders/previews/edit-v1.mp4 reviews/lips-v1.png --sequence 24 60 --crop 133 410 254 175
```

Run `compare` once you have a second version with identical dimensions, frame rate and frame count. For `temporal`, use a clip of a single moving shot. Frame numbers start at zero in the file you open.

| Tool | How to read the output |
|---|---|
| `sheet` | Up to eight frames, including the first, last and up to six `--mark` selections. Use `--edit` for the main edit or `--cut` for a named cut. Check `unsampled` and make extra sheets for any shots you missed. |
| `sheet --sequence` | Shows every frame in a run of 1 to 36 frames. The example shows frames 24 through 59, read left to right and top to bottom. The optional `--crop` takes x, y, width and height from the top left. `image_in_cell` records the image position and dimensions. The sheet scales the longest side down to 300 pixels if necessary and places numbers outside the image. |
| `crops` | Compares the full picture with center crops. Select one to four frames and one to three distinct ratios, all different from the source. Recheck the composite at delivery resolution. |
| `compare` | OLD, NEW and DIFF columns compare one to four frames. `--reference assets/references/ticket.png` places a reference on the left. Lens or timing differences can dominate the diff. `cached: true` only indicates reuse of an earlier result. |
| `temporal` | A 90 × 160 luminance sample helps locate possible freezes and jumps in brightness. Exit code 1 means you should inspect the original clip. |

Start with a compact sheet. Then use `--sequence` to isolate the problem area and time range. Leave off `--edit`, `--cut` and `--mark` in sequence mode. Check fast changes at eyelid edges, foot contacts, hairlines and jaw contours, or count the frames a number stays legible. Motion can look convincing on a sheet and still feel rushed in playback. Return to the clip with sound before deciding.

## Check sound and motion together

In the station cut with audio, check the frame where the writing becomes legible. To isolate one sound, prepare a stem spanning the entire edit from time zero, including the leading silence.

```sh
python -m filmkit.sync renders/previews/edit-v1.mp4 reviews/sync-v1.png --frame 79
python -m filmkit.sync renders/previews/edit-v1.mp4 reviews/dialogue-v1.png --frame 79 --stem audio/voiceover/stem-v1.wav --crop 20 200 480 420
```

The orange number marks the target among up to eight consecutive frames. Match the waveform to a touch, foot plant or mouth movement. The square-root scale makes quiet sounds easier to see. Listen again since another source may account for the peak. `sync` requires a constant integer frame rate, a difference of at most 1 ms at the start of the audio and at most one frame at the end.

### Compare the candidate audio with the reviewed WAV

Two files can have identical durations and different transient timing. From the film project root, compare one delivery candidate with a PCM WAV that spans the edit. Add `--cut short` for the alternate cut.

```sh
python -m filmkit.sync exports/master/film-01.mp4 reviews/sync-01.json --reference reviews/cafe-01.mix.wav
```

Read `container_offset_ms` for the difference in stream timestamps. `windows` reports decoded audio correlation per channel in windows of up to two seconds that never cross a cut. A positive `delay_ms` means the candidate sounds late. `near_zero` means the measured difference is at most one millisecond. For `shift`, inspect the area around the reported starting frame. Treat `ambiguous`, `low_match`, `one_silent`, `no_signal` and `too_short` as inconclusive.

The tool [decodes locally with FFmpeg](https://ffmpeg.org/ffmpeg.html) at 4 kHz, removes the mean and applies energy-normalized [cross-correlation](https://numpy.org/doc/stable/reference/generated/numpy.correlate.html). It searches up to the shortest of two frames, one third of the window or 250 ms. This gives a timing resolution of 0.25 ms for dialogue. Repeating signals, silence, high frequencies and transients split at a window boundary can yield weak evidence. Compare the original WAV with picture, check LUFS and inspect lip contacts separately.

## Get approval before export

Check `python -m filmkit status`. Follow the [workflow for your mode](../workflow/modes.md) on the same version of the cut. Only the assigned human reviewer can record their decision.

- **Quick (`study`).** After recording the story and audio reviews, use `python -m filmkit review animatic renders/previews/edit-v1.mp4` to log the video you watched. The eight-stage checklist is for practice. Keep evidence outside the cache.
- **Creator.** After story approval, submit a preview with actual imagery and your chosen sound or deliberate silence. Use the MP4 and its matching `.preview.json`. Beat cards are for timing tests only. Check `python -m filmkit.gates status preview`. The filmmaker's approval allows production rendering and, once all frames are present and verified, `finish`.
- **Studio.** Run `python -m filmkit.gates status compositing/ticket`, then check `editorial` and `sound`. Review each shot's composite in a test clip and native-resolution crops. At each stage, attach the clip, full cut or mix you actually reviewed. Confirm that editorial and sound both show `accepted` before running `finish`. Check the [Blender job evidence](farm.md) and follow the [Studio procedure](../workflow/stages.md).

## Master and QC

Once you have permission to make the master and the sources are ready, run these commands in the film project. `renders/frames` is the parent directory for Blender jobs. The argument is required even for an edit made entirely of plates or graphics. In Creator mode, `submit delivery` runs QC automatically. Use the separate QC command below to check a candidate earlier.

```sh
python -m filmkit finish renders/frames exports/master/film-v1.mp4
python -m filmkit.qc exports/master/film-v1.mp4 reviews/film-v1.qc.json
python -m filmkit.sheet exports/master/film-v1.mp4 reviews/master-v1.png --edit
```

**Format limits.** The SDR workflow uses H.264 via `libx264`, CRF 15, the `medium` preset, 8-bit `yuv420p` and a BT.709 matrix. Audio, when present, targets 256 kbps AAC. Both picture and sound use lossy compression. When joining shots, [FFmpeg copies the video stream](https://ffmpeg.org/ffmpeg.html#Streamcopy) without encoding it again. Retain the original images, stems and uncompressed WAV. Plan a separate [color workflow](../../knowledge/technical/compositing-color.md) for EXR, HDR or interchange with other editors.

Check the encoded file against the [QC rubrics](../../knowledge/quality/rubrics.md).

| Check | Evidence and decisions |
|---|---|
| Technical | Match dimensions, frame rate, frame count, pixel format, color and audio channels to the delivery requirements. The timing tolerance for each frame is one container timebase tick or 1 ms, whichever is greater. When audio is expected, the start, end and duration may each differ by at most one frame. |
| Visual | `still` flags a decoded frame identical to its predecessor. `subtle`, `exposure`, `color_shift` and `flicker` use 96 × 54 RGB samples. `local_flash` looks for brief changes in a 12 × 9 grid. Comparisons restart at every cut. Inspect both sides of each cut yourself, including contacts, alpha edges, text and highlights. |
| Artistic | `artistic: HUMAN_REVIEW_REQUIRED` calls for a viewer. Watch the whole film with sound, replay it muted, then listen without picture. Note when attention shifts, key information becomes legible or a reaction feels late. |

If the film has sound, run `python -m filmkit.listen master exports/master/film-v1.mp4 --strict` and recheck sync on the master. Listen to dialogue, effects, silence and the mono fold-down. Use the recipient's limits when [measuring audio](listen.md).

`technical_ok: true` means the checker found no `HIGH` or `CRITICAL` issues. Review `MEDIUM` findings as well. QC exit code 1 calls for corrective action. Record the version, shot ID, frame, symptom, impact, action and retest result. Numeric ranges in `findings` exclude `stop`. To locate an issue in the source shot, use `in + film frame − first film frame of the shot`.

For `local_flash`, `frame` refers to the edited timeline. `cell` is a zero-based `[column, row]` from the top left. The human-readable message counts from one. Inspect the preceding, flagged and following frames at native size. The checker reports the strongest area when its mean brightness differs from both neighboring frames by at least 24 on a 255-point scale and the neighbors closely match in average brightness and pixel pattern. Fast motion, reflections and changing digits can trigger false alarms. Small flashes inside a cell, sustained motion and flashes at shot boundaries can escape detection. Use a dedicated accessibility tool if delivery requires photosensitivity testing.

## SDR delivery profile

New projects include `"delivery": {"profile": "srgb-h264"}` in `config/visual.json`. Older projects without a profile keep their original behavior. Save a snapshot before adding the profile. In Studio mode, adding it reopens compositing and editorial review. Changes to audio limits affect sound and delivery. In Creator mode, check the impact of both changes on `preview` and `delivery`.

- Confirm that all plates, layers and Blender outputs are display-referred sRGB. Selecting the profile declares that untagged sources are already sRGB. When building new clips, Film Kit checks the color primaries and transfer tags it can read in every source PNG and layer stream. Check ICC profiles, OCIO settings and any source changes yourself. Convert log, HDR or linear footage in a color application before import. [Setparams](https://ffmpeg.org/ffmpeg-filters.html#setparams-1) only sets metadata.
- Each shot gets one H.264 encode with 8-bit 4:2:0 sampling, a BT.709 [conversion matrix](https://ffmpeg.org/ffmpeg-filters.html#scale) and primaries, sRGB transfer and limited range. Joining the clips avoids a second video encode. Keep 16-bit PNGs and [EXR passes](farm.md) for revisions. This social delivery master is lossy. Built-in grading and overlays operate in display space. Use a separate scene-linear compositor to combine light contributions or finish in HDR.
- If present, verify stereo AAC at 48 kHz. Add `"target_lufs": -18` and `"peak_db": -1` inside `delivery` only if the recipient specifies those values. They are example program targets. Film Kit does not normalize the mix automatically. After encoding, QC checks loudness within ±1 LU and true peak in dBTP.
- Check the file in the target player. Request separate specifications if the recipient needs a Rec.709 transfer function, separate mono tracks, multichannel audio, embedded captions or an intraframe mezzanine.

## Handoff

- [ ] Verify credits, asset sources and permissions. Check [captions, transcripts and audio description](../../knowledge/disciplines/delivery-access.md) against the recipient's requirements. Review speaker identification, important sounds and gaps for description using the [WAI guidance](https://www.w3.org/WAI/media/av/planning/). Test in the target player. `finish` does not generate accessibility tracks automatically.
- [ ] In **Creator**, run `python -m filmkit.gates submit delivery exports/master/film-v1.mp4 --jobs renders/frames`. Keep `film-v1.master.json` and the automatic `film-v1.qc.json` report beside the MP4. The filmmaker reviews the result before recording a decision.
- [ ] In **Studio**, check `python -m filmkit.gates status delivery`. Attach one `exports/master/film-v1.mp4`, its matching `exports/master/film-v1.master.json` from `finish` and one `reviews/film-v1.qc.json` from a full check without `--preview`. Include review notes and accessibility evidence. An external editor's master lacks this internal provenance record.
- [ ] Review technical quality, continuity and creative impact on the same version. After production `delivery` approval, prepare the [archive and recovery test](../workflow/archive.md). Pay particular attention to alternate cuts, accessibility files and sources outside the automatic inventory.
