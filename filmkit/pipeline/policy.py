"""Project-wide review policy, independent of rendering and delivery profiles."""

import json

MODES = ("quick", "creator", "studio")


def choose_mode(*, mode=None, study=False):
    """Resolve creation options before touching the destination."""
    if mode is not None and mode not in MODES:
        raise ValueError("Use mode quick, creator or studio")
    if study and mode not in (None, "quick"):
        raise ValueError("--study is an alias for --mode quick and conflicts with other modes")
    return "quick" if study else mode or "creator"


def purpose_for(mode):
    return "study" if mode == "quick" else "production"


def _settings(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid project settings in {path.name}")
    return data


def resolve_mode(root, spec):
    """Keep legacy production evidence authoritative even for a cut labelled as a study."""
    primary = _settings(root / "film.json")
    marker_path = root / ".filmkit/project.json"
    marker = _settings(marker_path)
    if marker_path.exists() and "purpose" not in marker:
        raise ValueError("Missing project purpose in .filmkit/project.json")
    recorded = (root / "reviews/authority.json").exists() or (root / "reviews/decisions").exists()
    documents = (marker, primary, spec)
    for data in documents:
        if data.get("purpose", "study") not in ("study", "production"):
            raise ValueError("Use purpose production or study")
        if "mode" in data and data["mode"] not in MODES:
            raise ValueError("Use mode quick, creator or studio")
    if not any("mode" in data for data in documents):
        production = recorded or any(data.get("purpose") == "production" for data in documents)
        return "studio" if production else "quick"

    mode = marker.get("mode")
    if not mode or primary.get("mode") != mode or spec.get("mode", mode) != mode:
        raise ValueError("Project, film and edit must agree on mode. Create a new project to switch modes")
    purpose = purpose_for(mode)
    if (
        marker.get("purpose") != purpose
        or primary.get("purpose") != purpose
        or spec.get("purpose", purpose) != purpose
    ):
        raise ValueError(f"Project mode {mode} requires purpose {purpose} in the project, film and edit")
    if recorded and mode == "quick":
        raise ValueError("Quick mode cannot reuse production review history. Create a new project")
    return mode
