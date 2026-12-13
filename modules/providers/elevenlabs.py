"""Build CLI requests. The take recorder owns the output lock and paid-request recovery."""


def sound(text, target):
    return [
        "elevenlabs",
        "text-to-sound-effects",
        "convert",
        "--text",
        text,
        "--output-format",
        "mp3_44100_128",
        "--output",
        str(target),
    ]


def speech(take, target, timing_language):
    return [
        "elevenlabs",
        "text-to-speech",
        "convert_with_timestamps" if timing_language is not None else "convert",
        "--model-id",
        take["model"],
        "--voice-id",
        take["voice"],
        "--text",
        take["text"],
        "--output-format",
        "mp3_44100_128",
        *(["--format", "json"] if timing_language is not None else ["--output"]),
        str(target),
    ]
