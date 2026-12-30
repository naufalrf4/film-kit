<div align="center">

<img src="assets/banner.svg" alt="Film Kit. Rani checks her ticket as the last train leaves at sunset." width="100%">

<br/>
<br/>

<img src="assets/logo.svg" alt="Film Kit monogram" width="88" height="88">

# Film Kit

**A starter kit for making animated shorts with Python, Blender and FFmpeg.**<br/>
Keep shots, voice cues and titles on one timeline. Reuse finished frames when the edit changes.

[![Python 3.11 or newer](https://img.shields.io/badge/Python-3.11%2B-276985?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-267366?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/download.html)
[![Blender](https://img.shields.io/badge/Blender-B84B26?logo=blender&logoColor=white)](https://www.blender.org/download/)
[![MIT license](https://img.shields.io/badge/MIT-254456)](LICENSE)

[**Gallery**](#gallery) · [**Install**](#install) · [**Quick start**](#quick-start) · [**Workflow**](#workflow) · [**Skills**](#skills) · [**Guides**](#guides)

</div>

## Gallery

<p align="center">
  <a href="benchmarks/README.md#build-the-siar-radio"><img src="assets/stills/siar.webp" alt="Siar radio with a green enamel case, brass knobs and a lit tuning dial" width="32%"></a>
  <a href="examples/transit/README.md"><img src="assets/stills/platform.webp" alt="A train approaching a covered platform in the synthetic Blok M station study" width="32%"></a>
  <a href="examples/motion/README.md"><img src="assets/stills/compass.webp" alt="Where is north? A red needle settles over a cream compass rose" width="32%"></a>
</p>

| Study | What to look for | Start with |
|---|---|---|
| [Siar](benchmarks/README.md#build-the-siar-radio) | Follow the focus from the dial to the brushed metal controls. | Blender and two Noto fonts |
| [Blok M](examples/transit/README.md) | Watch the wheels as the train brakes. The camera keeps moving after the train stops. | Blender, Noto Sans and the included synthetic set |
| [Compass](examples/motion/README.md) | Time the lettering to the needle, then compare the marks around a full turn. | The 2D tools below |

All three stills come from the included examples. See [frame settings and credits](assets/README.md) to reproduce them. Each new project includes the engine, editable shot notes, guides and four filmmaking skills. Bring your own artwork and performances for your film.

<br/>

## Install

Use [Git](https://git-scm.com/downloads) and [Python 3.11 or later](https://www.python.org/downloads/). The core runs from the checkout with the Python standard library. No package installation, account or API key is needed to plan a film.

```sh
git clone https://github.com/naufalrf4/film-kit.git
cd film-kit
python --version
python -m filmkit --help
```

If your interpreter is called `python3` or `py -3`, use that command throughout. Install the tools for the exercise you want to try and make sure the terminal can find them.

| Exercise | Install and verify |
|---|---|
| Preview and sound | [FFmpeg and FFprobe](https://ffmpeg.org/download.html) with `drawtext` and `libx264`. Check `ffmpeg -version` and `ffprobe -version`. |
| Motion graphics | Add `qtrle`, librsvg, Fontconfig, Liberation Sans and Liberation Serif. Run `python -m filmkit doctor --graphics`. |
| 3D | Add [Blender](https://www.blender.org/download/) with Cycles to the video tools. Run `python -m filmkit doctor`. The courtyard runs on CPU. |

See [setup by operating system](docs/getting-started/start.md#platform-notes) for Linux, macOS and Windows. The examples were tested on Linux with Blender 5.3. [Optional tools](docs/getting-started/tools.md) cover sound, maps, EXR inspection, precision modeling and remote workers. Start locally with the tools you have.

## Quick start

Run each exercise from the **Film Kit checkout**. Give each film a new folder. Once you enter that folder, run the film commands there.

### Export a 5.5-second animation

With the 2D tools installed, make a silent portrait animation and a sheet of frames around the cut.

```sh
python -m filmkit doctor --graphics
python -m filmkit new --study --motion ../compass-study
cd ../compass-study
python -m filmkit.graphics
python -m filmkit preview renders/previews/cut-01.mp4
python -m filmkit.sheet renders/previews/cut-01.mp4 reviews/cut-01.png --edit
```

Open `renders/previews/cut-01.mp4`. Can you read the question before the wipe? Does the second shot make the numbers easier to compare? Check the graphics findings and adjust the [design files](docs/guides/graphics.md) if needed. Then export the exercise.

```sh
python -m filmkit finish renders/frames exports/master/compass-01.mp4
python -m filmkit.qc exports/master/compass-01.mp4 reviews/compass-01.qc.json
```

The unchanged example produces **132 frames at 24 fps, 540 × 960**. Open `exports/master/compass-01.mp4` and compare it with the preview. Use a fresh name for the next export.

### Cut the station scene

Rani watches the last train pull away. She checks her ticket and smiles. **Why?**

You have four seconds to tell the story. Cut from the platform to the ticket. Decide when the word *TOMORROW* should come into focus. Try putting the rustle of paper just before the cut and see how it changes the pause.

Start in the checkout with Python and the video tools.

```sh
python -m filmkit new --study ../platform-study
cd ../platform-study
python -m filmkit brief --human
python -m filmkit.story --strict
python -m filmkit preview renders/previews/platform-01.mp4
```

The first preview uses **timing cards**. The second card displays the whole beat at frame 75. Replace the cards with rough footage to judge Rani's reaction and the planned reveal at frame 79. Follow [the first-cut exercise](docs/getting-started/start.md) to compare revisions.

### Test a Blender render

From the checkout, run a one-second CPU exercise with a procedural set and synthetic ambience. No external models or recordings are needed.

```sh
python -m filmkit doctor
python benchmarks/rehearse.py ../courtyard-study
```

Open `../courtyard-study/final.mp4`. The [rehearsal](benchmarks/README.md#start-with-the-courtyard) runs the same job twice and changes the grade. In `report.json`, look for `reused: 12` and `regrade_frames: 0`. Those twelve pictures should survive the grade change.

<br/>

## Workflow

Choose a review process when you create a project. Add `--motion` to any mode for a graphics starter. Picture quality comes from the [project settings](docs/getting-started/configuration.md).

| Mode | Reviews and project command |
|---|---|
| Quick | A practice checklist for experiments.<br/>`python -m filmkit new --study ../short-study` |
| Creator | One filmmaker reviews the story, preview and delivery candidate. This is the default.<br/>`python -m filmkit new ../my-film` |
| Studio | Technical, continuity and creative reviews across [13 stages](docs/workflow/stages.md).<br/>`python -m filmkit new --mode studio ../crew-film` |

For Creator, enter `../my-film` and run `python -m filmkit.gates setup --creator "Ayu"` with your own name. Use `python -m filmkit brief --human` to find the next step. Follow [the review guide](docs/workflow/modes.md) from the first submission through export.

1. **Write and board.** Set the audience, premise and shot order in `film.json`. Put the script and boards in `story/`. Keep the same shot IDs in the edit, the recording notes and `shots/`.
2. **Build the cut.** Combine Blender scenes, imported PNG sequences and editable graphics. Listen to the selected take before animating the mouth. Check the cut at playback speed.
3. **Revise one decision.** Save `python -m filmkit snapshot reviews/before-01.json` before editing. Run `python -m filmkit plan --since reviews/before-01.json` afterward. A new title or mix can leave expensive picture frames reusable.
4. **Deliver and recover.** Review the actual encode, confirm credits and rights, then [restore the archive](docs/workflow/archive.md) to a different folder. Keep the hidden `.filmkit/` directory with the project.

## Skills

Each skill is a working guide you can read yourself or give to an agent. Start with a specific shot and a question. The [skill setup guide](docs/getting-started/skills.md) shows how to use them from a film folder, install a selected skill and hand off a revision.

| Skill | Try this direction |
|---|---|
| [Film Director](skills/film-director/SKILL.md) | “Keep the scene at four seconds. Give me two ways to make Rani's smile feel earned without dialogue.” |
| [Film Lookdev](skills/film-lookdev/SKILL.md) | “The train feels like a model. Test camera height and scale before changing the materials.” |
| [Film Motion](skills/film-motion/SKILL.md) | “Check the first readable frame of the question in all four crops. Show where the wipe begins to cover it.” |
| [Film Audio](skills/film-audio/SKILL.md) | “Spot the paper, whistle and breath. Compare two cue timings while keeping the picture locked.” |

Search the [24 field guides](knowledge/README.md) from the checkout or a film directory. The command reads the local index and returns a short excerpt.

```sh
python -m filmkit knowledge "camera continuity" --limit 1 --read
```

## Guides

| When you are working on | Read |
|---|---|
| The first day | [Tools](docs/getting-started/tools.md) · [First cut](docs/getting-started/start.md) · [Configuration](docs/getting-started/configuration.md) · [Troubleshooting](docs/guides/troubleshooting.md) |
| Story and performance | [Story](docs/guides/story.md) · [Camera](docs/guides/camera.md) · [Body motion](docs/guides/motion.md) · [Facial acting](docs/guides/face.md) |
| The world on screen | [Assets](docs/guides/assets.md) · [Maps](docs/guides/city.md) · [Forma](docs/guides/forma.md) · [Materials and light](docs/guides/look.md) |
| Sound and graphics | [Recording and mixing](docs/guides/audio.md) · [Listening](docs/guides/listen.md) · [2D design](docs/guides/graphics.md) |
| Rendering and finishing | [Budget](docs/guides/budget.md) · [Workers](docs/guides/farm.md) · [Review](docs/guides/review.md) · [Recovery](docs/workflow/archive.md) |
| Learning the code | [Three-week reading plan](docs/development/reading-plan.md) · [Architecture](docs/development/architecture.md) · [Tests and contributions](docs/development/testing.md) · [Local results](docs/development/report.md) |

Browse [all examples](examples/README.md) and [benchmarks](benchmarks/README.md). Local review records assume a trusted team. Watch the finished film and clear the assets for your intended use before release.

## License

[MIT](LICENSE) covers the original Film Kit code and documentation. The [artwork credits and third-party notices](assets/README.md) identify the sources and licenses that travel with the kit.
