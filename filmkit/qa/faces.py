"""Check submitted face measurements against the shot's actual local timebase."""

from math import isfinite

from .lips import contact_frames
from .plan import digest


def _valid_patch(probe, frames):
    patches = probe.get("patches")
    peaks = probe.get("peaks")
    limit = probe.get("max_m")
    if (
        type(limit) not in (int, float)
        or not 0 < limit < float("inf")
        or not isinstance(patches, list)
        or len(patches) != 2
        or any(
            not isinstance(p, list) or len(p) != 2 or any(not isinstance(n, str) or not n.strip() for n in p)
            for p in patches
        )
        or patches[0] == patches[1]
        or not isinstance(peaks, list)
        or len(peaks) != len(frames)
    ):
        return False
    for item, frame in zip(peaks, frames, strict=True):
        if not isinstance(item, dict) or type(item.get("frame")) is not int or item["frame"] != frame:
            return False
        gap = item.get("upper_bound_m")
        if type(gap) not in (int, float) or not isfinite(gap) or not 0 <= gap <= limit:
            return False
    return True


def _check_contacts(track, report):
    expected = contact_frames(track, report["role"])
    measured = report.get("contacts", [])
    seen = set()
    if not isinstance(measured, list):
        raise ValueError("Expected a list of contact patches")
    for item in measured:
        channel = item.get("channel") if isinstance(item, dict) else None
        if (
            not isinstance(channel, str)
            or channel not in expected
            or not _valid_patch(item, expected[channel])
        ):
            raise ValueError("Recheck calibrated contact patches, frame numbers and distances")
        seen.add(channel)
    if seen != expected.keys():
        raise ValueError("Include --contact probes for all requested peaks on this face")


def validate_faces(shot, controls, reports, *, scene=None):
    """A portable scene needs the evaluated deformation, acting keys and requested contacts."""
    track = controls["speech"]
    roles = set(track["speakers"])
    signature = digest(track)
    if (
        len(reports) != len(roles)
        or roles != {r.get("role") for r in reports}
        or any(
            r.get("issues") != []
            or r.get("missing") != []
            or not r.get("gap_m")
            or r.get("track") != signature
            or r.get("frames") != shot["out"] - shot["in"]
            for r in reports
        )
    ):
        raise ValueError("Provide a clean landmark and control audit for each speaking role")
    if scene is None:
        return
    direction = digest(controls["expressions"]) if "expressions" in controls else None
    if len({r.get("rig") for r in reports}) != len(roles) or any(
        not r.get("rig")
        or not r.get("mesh")
        or not r.get("landmarks")
        or not isinstance(r.get("neutral_controls"), dict)
        or any(
            type(peak) not in (int, float) or not 0 <= peak <= 0.001
            for peak in r["neutral_controls"].values()
        )
        or r.get("scene_sha256") != scene
        or r.get("shot") != shot["id"]
        or r.get("expressions") != direction
        or type(r.get("active_frames")) is not int
        or not 0 < r["active_frames"] <= r["frames"]
        for r in reports
    ):
        raise ValueError("Reopen the portable scene and audit each speaking rig and its acting keys")
    for report in reports:
        _check_contacts(track, report)
