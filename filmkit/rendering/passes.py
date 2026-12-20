"""Export one local Cycles EXR test frame and its receipt, outside the PNG workflow."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from .plan import fingerprint

TOOL = Path(__file__).resolve().parents[2] / "modules/blender/tools/pass_frame.py"


def _reader(required):
    try:
        import OpenImageIO
    except ImportError as exc:
        if required:
            raise RuntimeError(
                "Channel verification requires the optional OpenImageIO Python module"
            ) from exc
        return None
    return OpenImageIO


def _expected(settings):
    passes = {"Combined": "RGBA", "Depth": "Z", "Normal": "XYZ"}
    if settings["vector"]:
        passes["Vector"] = "XYZW"
    for kind in ("CryptoObject", "CryptoMaterial"):
        for index in range((settings["cryptomatte_depth"] + 1) // 2):
            passes[f"{kind}{index:02}"] = "rgba"
    return {f"{settings['layer']}.{name}.{c}" for name, channels in passes.items() for c in channels}


def _inspect(path, settings, reader):
    if reader is None:
        with path.open("rb") as stream:
            if stream.read(4) != bytes.fromhex("76 2f 31 01"):
                raise ValueError("Expected the OpenEXR file signature")
        return dict(status="unverified", reason="OpenImageIO unavailable")
    image = reader.ImageInput.open(str(path))
    if image is None:
        raise ValueError(f"Unreadable EXR: {reader.geterror()}")
    channels, manifests = [], {}
    try:
        if image.format_name() != "openexr":
            raise ValueError("Expected an OpenEXR frame")
        header = image.spec()
        count = header.get_int_attribute("oiio:subimages", 1)
        color = header.get_string_attribute("oiio:ColorSpace")
        for part in range(count):
            if not image.seek_subimage(part, 0):
                raise ValueError(f"Missing EXR part {part}")
            spec = image.spec()
            types = spec.channelformats or (spec.format,)
            if (
                [spec.width, spec.height] != settings["resolution"]
                or spec.get_string_attribute("compression") != "zip"
                or any(t != reader.TypeFloat for t in types)
            ):
                raise ValueError(f"Expected full-size ZIP float32 channels in EXR part {part}")
            channels.extend(spec.channelnames)
            for attr in spec.extra_attribs:
                if attr.name.startswith("cryptomatte/") and attr.name.endswith("/name"):
                    key = attr.name.removesuffix("name")
                    manifest = json.loads(spec.get_string_attribute(key + "manifest"))
                    if not isinstance(manifest, dict):
                        raise ValueError(f"Invalid Cryptomatte manifest for {attr.value}")
                    manifests[attr.value] = len(manifest)

            # Parse every compressed block without keeping a full frame in memory.
            end = spec.y + spec.height
            for y in range(spec.y, end, 64):
                data = image.read_scanlines(part, 0, y, min(y + 64, end), spec.z, 0, spec.nchannels)
                if data is None:
                    raise ValueError(f"Unreadable EXR part {part}: {image.geterror()}")
    finally:
        image.close()

    missing = _expected(settings).difference(channels)
    if missing:
        raise ValueError(f"Missing EXR channels: {sorted(missing)}")
    if not settings["vector"] and any(c.startswith(f"{settings['layer']}.Vector.") for c in channels):
        raise ValueError("Unexpected Vector pass with native motion blur")
    for kind in ("CryptoObject", "CryptoMaterial"):
        if f"{settings['layer']}.{kind}" not in manifests:
            raise ValueError(f"Missing Cryptomatte metadata for {kind}")
    return dict(
        status="verified",
        openimageio=reader.VERSION_STRING,
        parts=count,
        channels=channels,
        manifest_entries=manifests,
        color_space=color,
    )


def export(blend, frame, output, *, require_vector=False, require_verification=False):
    """Publish a new directory only after Blender and any requested checks succeed."""
    blend, output = Path(blend).absolute(), Path(output).absolute()
    if blend.suffix.lower() != ".blend" or not blend.is_file() or blend.is_symlink():
        raise ValueError("Expected a local .blend file")
    if type(frame) is not int or frame < 0:
        raise ValueError("Expected a nonnegative integer frame")
    if output.exists() or output.is_symlink():
        raise FileExistsError("Choose an unused output directory")
    reader = _reader(require_verification)
    source_hash = fingerprint(blend)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "passes"
        command = [
            "blender",
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "-t",
            "2",
            blend,
            "--python-exit-code",
            "1",
            "-P",
            TOOL,
            "--",
            str(frame),
            staged,
        ]
        if require_vector:
            command.append("--require-vector")
        result = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
        )
        if result.returncode:
            raise RuntimeError(f"Blender pass export failed\n{result.stdout[-1800:]}")
        meta = staged / "settings.json"
        settings = json.loads(meta.read_text(encoding="utf-8"))
        if settings["frame"] != frame or fingerprint(blend) != source_hash:
            raise ValueError("Frame mismatch or source changed during pass export")
        image = staged / "frame.exr"
        if not image.is_file() or not image.stat().st_size:
            raise ValueError("No EXR frame produced")
        report = dict(
            version=1,
            scene_sha256=source_hash,
            file=image.name,
            sha256=fingerprint(image),
            settings=settings,
            verification=_inspect(image, settings, reader),
        )
        with (staged / "receipt.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        meta.unlink()
        staged.rename(output)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("blend", type=Path)
    cli.add_argument("frame", type=int)
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--require-vector", action="store_true", help="Fail before rendering if native blur is active"
    )
    cli.add_argument("--require-verification", action="store_true", help="Require OpenImageIO channel checks")
    args = cli.parse_args()
    try:
        print(json.dumps(export(**vars(args)), indent=2, ensure_ascii=False))
    except (OSError, RuntimeError, ValueError) as exc:
        cli.error(str(exc))
