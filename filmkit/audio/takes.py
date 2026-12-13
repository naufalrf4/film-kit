"""Capture one sound without overwriting takes or retrying a paid request."""

import base64
import json
import math
import shutil
import subprocess
import tempfile
from contextlib import nullcontext
from pathlib import Path

from .media import probe
from .plan import digest, fingerprint


def _timed(command, output, language):
    """Keep the original provider response recoverable until the timed take is verified."""
    from .lips import markers

    response = output.parent / "response.local.json"
    with response.open("xb") as stream:
        subprocess.run(command, stdout=stream, check=True)
    data = json.loads(response.read_text())
    with output.open("xb") as stream:
        stream.write(base64.b64decode(data["audio_base64"], validate=True))
    return markers(output, data, language=language)


def record(command, *, timing_language=None):
    """The provider adapters put the destination in the last argument."""
    timed = timing_language is not None
    if timed and timing_language not in ("id", "en", "su"):
        raise ValueError("Unknown timing language")
    provider = command[0]
    target = Path(command[-1])
    if provider not in ("earshot", "elevenlabs") or target.exists() or target.is_symlink():
        raise ValueError("Expected a known provider and unused output path")
    if not shutil.which(provider):
        raise FileNotFoundError(f"Install {provider} before generating a take")
    target.parent.mkdir(parents=True, exist_ok=True)
    paid = provider == "elevenlabs"
    if timed and not paid:
        raise ValueError("Timed takes require ElevenLabs")
    if paid:
        mouth = target.with_name(target.name + ".mouth.local.json")
        if timed and (mouth.exists() or mouth.is_symlink()):
            raise ValueError(f"Previous timing file {mouth.name}. Check local history.")
        # The directory is both a per-output lock and a recovery folder after interruption.
        pending = target.with_name(target.name + ".pending")
        receipt = target.with_name(target.name + ".local.json")
        if receipt.exists() or receipt.is_symlink():
            raise ValueError(f"Previous take recorded in {receipt.name}. Check local history.")
        try:
            pending.mkdir()
        except FileExistsError:
            raise ValueError(f"Check {pending.name} and provider history before another request") from None
        # A different process may have completed between the first check and mkdir.
        if target.exists() or target.is_symlink() or receipt.exists() or receipt.is_symlink():
            pending.rmdir()
            raise ValueError("Concurrent take already finished. Check local history.")
        staging = nullcontext(pending)
    else:
        staging = tempfile.TemporaryDirectory(dir=target.parent)

    with staging as folder:
        output = Path(folder) / target.name
        try:
            if timed:
                timing = _timed(command[:-1], output, timing_language)
            else:
                subprocess.run([*command[:-1], str(output)], check=True)
            if output.is_symlink() or not output.is_file():
                raise ValueError("Missing take")
            media = probe(output, "-select_streams", "a:0", "-show_streams", "-show_format")
            seconds = float(media["format"]["duration"])
            if not media["streams"] or not 0 < seconds < math.inf:
                raise ValueError("Expected playable audio")
            if timed:
                with mouth.open("x") as stream:
                    json.dump(timing, stream, indent=2)
            target.hardlink_to(output)
            if paid:
                with receipt.open("x") as stream:
                    json.dump(
                        dict(
                            request=digest([str(x) for x in command[:-1]]),
                            sha256=fingerprint(output),
                            seconds=seconds,
                        ),
                        stream,
                    )
                if timed:
                    (pending / "response.local.json").unlink()
                output.unlink()
                pending.rmdir()
            return seconds
        except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError):
            if paid:
                raise RuntimeError(f"Take unconfirmed. Check {pending.name} and provider history.") from None
            raise
