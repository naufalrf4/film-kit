"""Convert a small GeoJSON extract in WGS84 to local east/north metres."""

import argparse
import json
import math
from pathlib import Path

from .plan import fingerprint


def projection(lon, lat):
    if not -180 <= lon <= 180 or not -85 <= lat <= 85:
        raise ValueError("Invalid origin in longitude, latitude")
    angle = math.radians(lat)
    e2 = 0.00669437999014
    k = 1 - e2 * math.sin(angle) ** 2
    east = 6378137 * math.cos(angle) / math.sqrt(k)
    north = 6378137 * (1 - e2) / k**1.5

    def project(point):
        x = math.radians(point[0] - lon) * east
        y = math.radians(point[1] - lat) * north
        if not math.hypot(x, y) <= 5000:
            raise ValueError("Clip source to 5 km of origin before projection")
        return [round(x, 3), round(y, 3)]

    return project


def dimension(value):
    try:
        n = float(str(value).removesuffix("m").strip())
        return n if 0 < n <= 1000 else None
    except ValueError:
        return None


def convert(data, lon, lat):
    project = projection(lon, lat)
    result = dict(origin=[lon, lat], buildings=[], paths=[], skipped=[])
    for index, item in enumerate(data["features"]):
        props = item.get("properties") or {}
        geom = item.get("geometry") or {}
        tag = str(item.get("id", props.get("id", index)))
        kind = geom.get("type")
        coords = geom.get("coordinates", [])
        if kind == "Polygon" and len(coords) == 1 and props.get("building") not in (None, "no"):
            ring = [project(p) for p in coords[0]]
            if len(ring) >= 4 and ring[0] == ring[-1] and len(set(map(tuple, ring[:-1]))) == len(ring) - 1:
                height = dimension(props.get("height"))
                levels = dimension(props.get("building:levels"))
                result["buildings"].append(
                    dict(
                        id=tag,
                        ring=ring[:-1],
                        height=height or (levels or 2) * 3.2,
                        source="height" if height else "levels" if levels else "fallback",
                    )
                )
                continue
        if kind == "LineString" and len(coords) >= 2 and props.get("highway"):
            result["paths"].append(
                dict(
                    id=tag,
                    points=[project(p) for p in coords],
                    highway=props["highway"],
                    oneway=props.get("oneway"),
                    width=dimension(props.get("width")) or 3.1 * (dimension(props.get("lanes")) or 2),
                )
            )
            continue
        result["skipped"].append(tag)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--origin", type=float, nargs=2, required=True, metavar=("LON", "LAT"))
    args = cli.parse_args()
    result = convert(json.loads(args.source.read_text()), *args.origin)
    result["sha256"] = fingerprint(args.source)
    with args.output.open("x") as out:
        json.dump(result, out, allow_nan=False)
    print({k: len(result[k]) for k in ("buildings", "paths", "skipped")})
