"""An explicit display-referred delivery contract. No transform is inferred from a filename."""

VIDEO = {
    "codec_name": "h264",
    "pix_fmt": "yuv420p",
    "color_space": "bt709",
    "color_transfer": "iec61966-2-1",
    "color_primaries": "bt709",
    "color_range": "tv",
}
AUDIO = {"codec_name": "aac", "channels": 2, "sample_rate": "48000"}
# FFmpeg's scale filter can propagate unknown source tags over output flags.
COLOR_FILTER = (
    "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
    "setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709"
)


def delivery(spec):
    """Untagged legacy projects retain their existing review and encoding behaviour."""
    if "delivery" not in spec:
        return {}
    settings = spec["delivery"]
    if (
        not isinstance(settings, dict)
        or settings.get("profile") != "srgb-h264"
        or settings.keys() - {"profile", "target_lufs", "peak_db"}
    ):
        raise ValueError("Expected delivery profile srgb-h264 and optional target_lufs or peak_db")
    for key, minimum in (("target_lufs", -70), ("peak_db", -120)):
        if key in settings and (type(settings[key]) not in (int, float) or not minimum <= settings[key] <= 0):
            raise ValueError(f"Invalid delivery.{key}")
    render = spec.get("render", {})
    color = render.get("color", {}) if isinstance(render, dict) else None
    if not isinstance(color, dict) or color.get("display", "sRGB") != "sRGB":
        raise ValueError("The srgb-h264 delivery profile expects an sRGB display transform")
    return settings


def check_source(tags, label="source"):
    """This profile declares any untagged source to be display sRGB. Never overwrite explicit conflicts."""
    for key in ("color_primaries", "color_transfer"):
        value = tags.get(key)
        if value not in (None, "unknown", "unspecified", VIDEO[key]):
            raise ValueError(f"Convert to display sRGB before finishing {label} ({key}={value})")


def verify_stream(stream, expected):
    for key, value in expected.items():
        if stream.get(key) != value:
            raise ValueError(f"Unexpected delivery {key} {stream.get(key)!r}, expected {value!r}")
