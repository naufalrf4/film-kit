# Set up a workstation

Choose a first result before installing anything. The platform preview needs Python and two video commands. The compass adds font and SVG tools. A 3D shot needs Blender. You can write, plan and check a script offline before installing either renderer.

## Check the source folder

If you downloaded a ZIP, extract it first. Open the directory that contains `filmkit/`, `starter/` and `examples/`. With a Git checkout, run the following from its root.

```sh
python --version
python -m filmkit --help
python -S scripts/check.py fast --strict
```

Use [Python 3.11 or later](https://www.python.org/downloads/). The standard library is enough for the core. On systems with multiple interpreters, check `python -c "import sys; print(sys.executable)"`. Substitute `python3` or a specific launcher such as `py -3.12` consistently. The source uses UTF-8.

`new` makes a self-contained film directory. It needs an unused destination with a lowercase name such as `my-short`. Keep the source folder available for creating more projects. Inside a generated film, skip the source test command and use `python -m filmkit brief --human` instead.

## Video and graphics

Install a build of [FFmpeg](https://ffmpeg.org/download.html) that includes FFprobe. Make sure both are on the search path in the same shell. The preview uses `drawtext` and delivery uses `libx264`. The graphics layer additionally needs `qtrle`, [librsvg](https://gnome.pages.gitlab.gnome.org/librsvg/) and [Fontconfig](https://fontconfig.pages.freedesktop.org/fontconfig/fontconfig-user.html).

```sh
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -filters
ffmpeg -hide_banner -encoders
```

Check the filter list for `drawtext` and the encoder list for `libx264`. To try the compass, install [Liberation Sans and Liberation Serif](https://github.com/liberationfonts/liberation-fonts), including the bold serif face. Check the actual files the renderer finds.

```sh
rsvg-convert --version
fc-match "Liberation Sans"
fc-match "Liberation Serif:style=Bold"
python -m filmkit doctor --graphics
```

A different family in the output means the system substituted a font. Install the missing face, refresh the font cache and test again. Then run `python -m filmkit.graphics` inside a [motion project](../guides/graphics.md). That check evaluates the actual design and its text.

### Linux

On Ubuntu 24.04, the following packages cover the video and compass exercises. Use your distribution's package manager on other systems. Check the Python version separately on older distributions.

```sh
sudo apt-get update
sudo apt-get install git python3 ffmpeg fontconfig fonts-liberation2 librsvg2-bin
```

Run `python3 -m filmkit doctor --graphics`. For a Blender project, use a [Blender release](https://www.blender.org/download/) compatible with your scene. If you unpacked a standalone build, add the folder containing the `blender` executable to your search path.

### macOS

Install Python, FFmpeg, the fonts and the relevant applications. If you already use Homebrew, it supplies [librsvg](https://formulae.brew.sh/formula/librsvg) and [Fontconfig](https://formulae.brew.sh/formula/fontconfig). Check that the installed FFmpeg build provides the required filters and encoders.

```sh
brew install ffmpeg librsvg fontconfig
```

Install the font files with Font Book, then repeat the `fc-match` checks. For a standard Blender installation, make the executable visible in the current terminal session.

```sh
export PATH="/Applications/Blender.app/Contents/MacOS:$PATH"
blender --version
```

### Windows

Use [Python for Windows](https://www.python.org/downloads/windows/), FFmpeg with FFprobe and the [Blender installer](https://www.blender.org/download/). Add the directories containing the executables to your user `Path` and reopen PowerShell. The following commands report what the shell resolves.

```powershell
Get-Command py, ffmpeg, ffprobe
py -3 --version
py -3 -m filmkit --help
Get-Command blender
py -3 -m filmkit doctor
```

For graphics, check [MSYS2 UCRT64 librsvg](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-librsvg) and its Fontconfig tools. Verify `Get-Command rsvg-convert, fc-match` and the fonts in the same shell. If using WSL, keep the project and all command-line tools in that environment. Examples using Bash arrays, `mktemp` or here-documents require Bash.

## Blender and storage

Run `python -m filmkit doctor`. It checks Python, FFmpeg, FFprobe, Blender and the required video features. Complete the [three-frame CPU exercise](../guides/budget.md) to check actual rendering and restart. The local studies used Blender 5.3.0 with Cycles. Use the same build across a job and its workers. Try CPU first if CUDA or OptiX is unavailable.

Choose a local filesystem that supports hard links. Leave space for source assets, frames, a review copy and a separate recovery copy. Measure a few representative frames before reserving the full batch. Keep approved inputs and reviews outside temporary storage.

## Optional tools by task

| Task | What to prepare | First check |
|---|---|---|
| Speak or mix existing takes | Cleared recordings, FFmpeg and the [cue sheet](../guides/audio.md) | Run `python -m filmkit.voices config/voices.example.json` in a film to validate the example without ordering audio. |
| Generate local effects | [Earshot](https://github.com/Leonxlnx/earshot) with the `make` and `measure` commands | `python -m filmkit doctor --audio` creates and measures a temporary click. [Semantic matching](../guides/listen.md) needs extra local models. |
| Request a new voice take | An authorized voice, the ElevenLabs CLI, credentials outside the project and a spending limit | Check `elevenlabs --version` and [prepare one line](../guides/audio.md#generate-one-eleven-v4-take). Generation may upload text and spend credits. |
| Model a location | For local GeoJSON use the core tools. For OSM geometry use Shapely 2.1.2 and compatible GEOS. | Follow the [map exercise](../guides/city.md) with an approved local extract. |
| Inspect EXR channels | OpenImageIO and its Python bindings in the interpreter running the check | `python -c "import OpenImageIO as oiio; print(oiio.VERSION_STRING)"` |
| Build a dimensioned part | A compatible [Forma](../guides/forma.md) setup, or the procedural Blender version of the study | Compare the imported dimensions and silhouette before attaching the finished material. |
| Send work to another host | Permission to transfer assets, matching Blender and Python, SSH and rsync or an eligible provisioned runtime | [Package a local job](../guides/farm.md) and check its first frame before any transfer. |

For optional Python packages, keep a separate environment. The example below installs only the map dependency. It needs network access unless the package is cached.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install shapely==2.1.2
python -c "import shapely; print(shapely.__version__, shapely.geos_version_string)"
```

On Windows use `.venv\Scripts\Activate.ps1` in PowerShell in place of the second line, or call `.venv\Scripts\python.exe` directly. Keep provider secrets out of the environment folder, the edit and Git. When a tool check fails, use [troubleshooting](../guides/troubleshooting.md) before starting a long job.

Proceed to [Make a first cut](start.md), [configure your film](configuration.md) or [work with the filmmaking skills](skills.md).
