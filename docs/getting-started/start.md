# Make a first cut

Choose a short exercise. **The platform** gives you a four-second animatic with timed text cards. **The compass** gives you two animated graphics and a 5.5-second MP4 without Blender. Both use Quick mode, so you can try the edit before setting up production reviews.

Run `new` from the **Film Kit source folder**, where `starter/` and `filmkit/` sit side by side. Run the rest of the commands from the **film folder** that `new` creates. If you already have a film, start there with `python -m filmkit brief --human`. Keep the hidden `.filmkit/` folder with it.

For installation commands and optional integrations, see [Set up a workstation](tools.md). To work with a filmmaking agent, see [the four skills](skills.md).

## Check the tools you need

Use [Python](https://www.python.org/downloads/) 3.11 or later. The project tools use the standard library. Run `python --version` and `python -m filmkit --help` from the source folder. If your interpreter is named `python3` or `py -3`, substitute that command throughout.

| Task | Install or make available on `PATH` | Check |
|---|---|---|
| Write a script, plan the platform edit | Python | `python -m filmkit --help` |
| Build an animatic, mix audio, encode or inspect video | [FFmpeg and FFprobe](https://ffmpeg.org/download.html) with the `libx264` encoder and `drawtext` filter | `ffmpeg -version` and `ffprobe -version` |
| Render the compass or composite an SVG title | Video tools, FFmpeg `qtrle`, `rsvg-convert`, `fc-match`, Liberation Sans and Liberation Serif | `python -m filmkit doctor --graphics`, then `python -m filmkit.graphics` inside the motion project |
| Build a 3D shot | Video tools and [Blender](https://docs.blender.org/manual/en/latest/getting_started/installing/index.html) with Cycles | `python -m filmkit doctor` |
| Synthesize local effects | Earshot CLI with `make` and `measure`, plus FFmpeg | `python -m filmkit doctor --audio` generates and measures a short test click |

Both video doctor commands check `drawtext` and `libx264`. The plain `doctor` command also looks for Blender. For a cards-only exercise, inspect `ffmpeg -filters` and `ffmpeg -encoders` directly. You can mix existing recordings without installing a synthesizer. See [audio preparation](../guides/audio.md) and [graphics requirements](../guides/graphics.md).

### Platform notes

The examples were exercised on Linux. On other systems, check the executables and run a small exercise before committing to a render.

- **Linux.** Check `command -v ffmpeg` and repeat for each tool. On Debian the graphics packages include [librsvg2-bin](https://packages.debian.org/stable/graphics/librsvg2-bin), `fontconfig` and [fonts-liberation](https://packages.debian.org/stable/fonts-liberation). Check the actual selected families with `fc-match "Liberation Sans"` and `fc-match "Liberation Serif"`.
- **macOS.** If Blender opens in Finder but the terminal cannot find it, add the directory containing its [command-line executable](https://docs.blender.org/manual/en/latest/advanced/command_line/launch/macos.html) to `PATH`. Homebrew provides [librsvg](https://formulae.brew.sh/formula/librsvg) and [Fontconfig](https://formulae.brew.sh/formula/fontconfig). Verify that Fontconfig sees the fonts you installed.
- **Windows.** In PowerShell, use `Get-Command python, ffmpeg, ffprobe` and, for 3D, `Get-Command blender`. Add the folders containing the executables to `PATH` and reopen the shell. For graphics, look for `rsvg-convert.exe` and `fc-match.exe`. [MSYS2 UCRT64](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-librsvg) is one source of the SVG tool. Run the doctor command in the same environment you will use for the film.

Save text and JSON as UTF-8. Work on a local filesystem that supports hard links so the exporter can publish complete files without replacing earlier versions. Use a fresh filename for each pass.

## 1. Start one exercise

Pick a new folder name starting with a lowercase letter. Use lowercase letters, digits and single hyphens between words.

**The platform** starts with the last train leaving. Rani watches it go, then looks down at her ticket. The word *TOMORROW* changes what her smile means.

```sh
python -m filmkit new --study ../platform-study
cd ../platform-study
python -m filmkit brief --human
```

**The compass** starts with an animated dial and compares the number of marks around a full turn. From the source folder, use this alternative if you want to see a finished graphic.

```sh
python -m filmkit new --motion --study ../compass-study
cd ../compass-study
python -m filmkit.graphics
```

For production, `python -m filmkit new ../my-film` selects **Creator** for one reviewer. Use `python -m filmkit new --mode studio ../crew-film` for a crew. Both accept `--motion`. Follow the [review workflow for your mode](../workflow/modes.md) from the start. Quick is a separate practice project.

## 2. Watch the timing

From either exercise folder, run the story check and make a preview, a contact sheet and a technical report.

```sh
python -m filmkit.story
python -m filmkit preview renders/previews/cut-01.mp4
python -m filmkit.sheet renders/previews/cut-01.mp4 reviews/cut-01.png --edit
python -m filmkit.qc renders/previews/cut-01.mp4 reviews/cut-01.qc.json --preview
```

Watch the entire clip at playback speed. The **ANIMATIC** label identifies a preview. The sheet samples frames around cuts and reveals. Check the report for frame numbers to revisit.

- On the platform, the cut falls at edit frame 75 of 120. The second card shows the entire beat at the cut. The intended reveal at frame 79 needs real pictures. Replace them with blocking footage to judge Rani's gaze, the reflection in the glass and how quickly the ticket can be read.
- On the compass, the second graphic starts at frame 60 of 132. Check that the needle settles, the question stays legible and the four bars can be compared before the cut ends. Watch on a phone at the intended display size.

## 3. Change one thing

Save the current plan. Adjust a beat or a title in the [active configuration](configuration.md), then compare the work required.

```sh
python -m filmkit snapshot reviews/before-01.json
```

After the change, run the following commands.

```sh
python -m filmkit plan --since reviews/before-01.json
python -m filmkit status
```

With no change, expect zero new render frames. A title revision can require a fresh composite even when `frames` stays at zero. Make a second preview under a new name and compare the same moment.

For a 3D shot, prioritize what fills the frame or carries the story. Check [asset rights](../guides/assets.md), [camera and scale](../guides/camera.md), [contact and motion](../guides/motion.md) and [materials and lighting](../guides/look.md). Test a [small CPU render](../guides/budget.md) before building the whole set. Compare real locations with [maps and photos](../guides/city.md). Use [Forma](../guides/forma.md) when a part needs precise dimensions. Choose a voice take before animating [visible speech](../guides/face.md). Bake simulations before dispatch.

## 4. Export the compass exercise

Run this block **only inside the Quick motion project**. The two full-frame designs provide every picture. The jobs directory stays empty.

```sh
python -m filmkit finish renders/frames exports/master/compass-01.mp4
python -m filmkit.qc exports/master/compass-01.mp4 reviews/compass-01.qc.json
```

Check the encoded file from start to finish. Look for clipped text, banding and a clean transition. Expect 540 × 960 pixels, 24 fps and 132 frames in the unchanged example. Keep the QC report with your viewing notes.

The platform project needs actual pictures before `finish`. Supply verified [Blender jobs](../guides/farm.md) or use [PNG plates](../guides/review.md#plates-crops-and-layers). For a hybrid shot, add `design.mode=overlay` and check the alpha edges over the real picture. For production, follow [Creator or Studio review](../workflow/modes.md) before rendering or exporting. See [troubleshooting](../guides/troubleshooting.md) if a check fails.
