import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def check_listener():
    from .listen import listener

    tool, env = listener()
    try:
        result = subprocess.run(
            [tool, "doctor", "--json"], capture_output=True, env=env, check=True, text=True, timeout=60
        )
        data = json.loads(result.stdout)
        if (
            data["extras"]["listen"]
            and data["models_cached"].get(data["clap_model"])
            and data["models_cached"].get(data["ast_model"])
        ):
            return "Earshot listen ready offline (CLAP, AST)"
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    return "Earshot listen unavailable offline. See docs/guides/listen.md"


def check(audio, graphics=False):
    if audio:
        subprocess.run(["earshot", "--version"], check=True)
        with tempfile.TemporaryDirectory() as tmp:
            click = str(Path(tmp) / "click.wav")
            subprocess.run(["earshot", "make", "short button click", "--seed", "17", "-o", click], check=True)
            subprocess.run(["earshot", "measure", click, "--light"], check=True)
        print(check_listener())
        if shutil.which("elevenlabs"):
            subprocess.run(["elevenlabs", "--version"], check=True)
        else:
            print("Optional ElevenLabs CLI missing")
        return
    print(sys.version.split()[0])
    if graphics:
        from .graphics import doctor

        print(json.dumps(doctor(), indent=2))
    for tool in ("ffmpeg", "ffprobe") if graphics else ("ffmpeg", "ffprobe", "blender"):
        flag = "--version" if tool == "blender" else "-version"
        print(subprocess.check_output([tool, flag], text=True).splitlines()[0])
    if "drawtext" not in subprocess.check_output(["ffmpeg", "-hide_banner", "-filters"], text=True):
        raise ValueError("FFmpeg requires drawtext")
    if "libx264" not in subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True):
        raise ValueError("FFmpeg requires libx264")
    return
