"""Normalise timed phones, ElevenLabs characters, or a provisional word breakdown."""

import re
from math import isfinite
from unicodedata import normalize

# These are visual families on a small rig, not a pronunciation dictionary.
FAMILIES = {
    "MBP": "m b p",
    "FV": "f v",
    "A": "aa ae a ɑ æ ʌ ɐ",
    "E": "eh e ɛ",
    "I": "ih iy i ɪ j y",
    "O": "ao o ɔ ɒ",
    "U": "uh uw u ʊ w",
    "EU": "ah ax er ə ɜ ɚ ɝ ɤ ɨ",
    "L": "l n d t r ɹ ɾ t̪ d̪",
    "TH": "th dh θ ð",
    "S": "s z sh zh ch jh ʃ ʒ tʃ dʒ ɕ",
    "K": "k h g ɡ hh ng ŋ ɲ x ʔ",
    "REST": "sp sil pau spn",
}
PHONES = {phone: (group,) for group, phones in FAMILIES.items() for phone in phones.split()}
for symbols, shapes in (
    ("ay aɪ ai", ("A", "I")),
    ("ey eɪ", ("E", "I")),
    ("ow oʊ", ("O", "U")),
    ("aw aʊ au", ("A", "U")),
    ("oy ɔɪ", ("O", "I")),
):
    PHONES.update({symbol: shapes for symbol in symbols.split()})
LETTERS = {
    c: family
    for family, letters in {
        "MBP": "mbp",
        "FV": "fv",
        "A": "a",
        "E": "e",
        "I": "iy",
        "O": "o",
        "U": "uw",
        "L": "lndtr",
        "S": "szcjx",
        "K": "khgq",
    }.items()
    for c in letters
}
PAIRS = {
    "id": {"ng": "K", "ny": "K", "sy": "S", "kh": "K"},
    "en": {"th": "TH", "sh": "S", "ch": "S", "ph": "FV", "ng": "K", "ee": "I", "oo": "U"},
    "su": {"ng": "K", "ny": "K", "sy": "S", "kh": "K", "eu": "EU"},
}


def _rows(source, key):
    prior = -1
    for row in source:
        token, start, end = row[key], row["start"], row["end"]
        if (
            not isinstance(token, str)
            or any(
                type(v) not in (int, float) or not isfinite(v) or not 0 <= v <= 86400 for v in (start, end)
            )
            or start < prior
            or end < start
        ):
            raise ValueError("Expected ordered timings in seconds")
        prior = start
        yield token, round(start * 1000), round(end * 1000)


def _spelling(rows, language):
    letters = []
    tag = False
    for token, start, end in rows:
        if not token:
            continue
        for i, char in enumerate(token):
            if char == "[":
                tag = True
            if tag:
                tag = char != "]"
                continue
            if char.isdecimal():
                raise ValueError("Spell out spoken numbers or supply timed phones before marking speech")
            x = normalize("NFD", char.lower())[0]
            a = start + round((end - start) * i / len(token))
            b = start + round((end - start) * (i + 1) / len(token))
            letters.append((x, a, b))
    if tag:
        raise ValueError("Unclosed acting direction")
    i = 0
    while i < len(letters):
        char, start, end = letters[i]
        i += 1
        if char not in LETTERS or end <= start:
            continue
        shape = LETTERS[char]
        if i < len(letters):
            nxt, after, last = letters[i]
            pair = PAIRS[language].get(char + nxt)
            if pair and abs(after - end) <= 8:
                shape = pair
                i += 1
                end = last
        yield shape, start, end


def segments(data, language):
    """Prefer real phone spans. Use the caller's language only for written forms."""
    if language not in PAIRS or not isinstance(data, dict):
        raise ValueError("Expected alignment data and language id, en or su")
    if data.get("phones"):
        units = []
        for phone, a, b in _rows(data["phones"], "phone"):
            token = phone.strip().lower()
            key = re.sub(r"[012ˈˌː]", "", token)
            if token in ("ah1", "ah2"):
                key = "ʌ"
            if key not in PHONES or b <= a or units and a < units[-1][2]:
                raise ValueError(f"Unknown or overlapping phone {phone!r}")
            shapes = PHONES[key]
            if b - a < len(shapes):
                raise ValueError("Phone too short to time its components in milliseconds")
            for i, shape in enumerate(shapes):
                units.append(
                    (shape, a + round((b - a) * i / len(shapes)), a + round((b - a) * (i + 1) / len(shapes)))
                )
        return "phones", units
    # Original text can collapse an entire spoken number into a single digit.
    source = data.get("normalized_alignment") or data.get("alignment") or data
    if not isinstance(source, dict):
        raise ValueError("Expected a timing object")
    if source.get("characters"):
        if "character_start_times_seconds" in source:
            rows = (
                dict(text=c, start=a, end=b)
                for c, a, b in zip(
                    source["characters"],
                    source["character_start_times_seconds"],
                    source["character_end_times_seconds"],
                    strict=True,
                )
            )
        else:
            rows = source["characters"]
        return "characters", list(_spelling(_rows(rows, "text"), language))
    if source.get("words"):
        # Break between words so adjacent letters never fuse across a word boundary.
        rows = (row for word, a, b in _rows(source["words"], "text") for row in ((word, a, b), (" ", b, b)))
        return "words", list(_spelling(rows, language))
    raise ValueError("Provide timed phones, character alignment or timed words")
