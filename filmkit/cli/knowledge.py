"""Route a production question using the public index alone, then open only selected pages."""

import re
from pathlib import Path

ROW = re.compile(r"^\| \[([^\]]+)\]\(([a-z0-9/-]+\.md)\) \| ([^|]+) \| ([^|]+) \|$", re.M)


# Keep queries from Indonesian-language projects useful with the English index.
ALIASES = {
    "bibir": "lips",
    "ekspresi": "expression",
    "sunda": "sundanese",
    "wajah": "face",
    "indonesia": "indonesian",
    "inggris": "english",
    "fonem": "phoneme",
    "mata": "eyes",
    "kamera": "camera",
    "lensa": "lens",
    "sudut": "angle",
    "fokus": "focus",
    "suara": "sound",
    "musik": "music",
    "dialog": "dialogue",
    "narator": "narration",
    "judul": "title",
    "grafik": "graphics",
    "tipografi": "typography",
    "warna": "color",
    "peta": "map",
    "lokasi": "location",
    "kota": "city",
    "keramaian": "crowd",
    "tangan": "hands",
    "bahu": "shoulders",
    "gerak": "movement",
    "kaki": "feet",
    "produser": "producer",
    "wewenang": "authority",
    "profil": "profile",
    "kedai": "coffee",
    "cerita": "story",
    "naskah": "screenplay",
    "sutradara": "director",
    "karakter": "character",
    "tekstur": "texture",
    "langit": "sky",
    "lampu": "lighting",
    "baju": "clothing",
    "simulasi": "simulation",
    "lisensi": "licensing",
    "arsip": "archive",
    "latihan": "rehearsal",
}


def _words(text):
    return set(re.findall(r"\w+", text.casefold()))


def select(root, query, *, limit=2, budget=3000, read=False):
    """Share one text budget across hits. Do not scan private assets or unrelated documents."""
    if not 1 <= limit <= 4 or not 256 <= budget <= 12000:
        raise ValueError("Set a limit of 1–4 guides and a budget of 256–12000 characters")
    terms = {ALIASES.get(word, word) for word in _words(query)}
    base = (root / "knowledge").resolve()
    rows = ROW.findall((base / "README.md").read_text(encoding="utf-8"))
    scored = []
    for title, path, tags, question in rows:
        hits = terms & _words(title + " " + tags)
        if hits:
            scored.append((len(hits), title, path, question))
    ranked = sorted(scored, key=lambda row: -row[0])[:limit]
    if not ranked:
        return "No match. Try a search term from knowledge/README.md."
    lines = []
    for _, title, path, question in ranked:
        source = base / path
        if not source.is_file() or source.resolve() != source:
            raise ValueError(f"Missing or linked guide: {path}")
        header = f"knowledge/{path} · {title}\n{question}"
        if read:
            doc = source.read_text(encoding="utf-8")
            sections = re.split(r"(?=^## )", doc, flags=re.M)

            def score(section):
                first = section.partition("\n")[0]
                return 2 * len(terms & _words(first)) + len(terms & _words(section))

            section = max(sections, key=score)
            header += "\n" + section.strip()
        size = budget // len(ranked) - 2
        lines.append(header if len(header) <= size else header[: size - 1].rstrip() + "…")
    return "\n\n".join(lines)


def library():
    source = Path(__file__).resolve().parents[2]
    return source.parent if source.name == ".filmkit" else source
