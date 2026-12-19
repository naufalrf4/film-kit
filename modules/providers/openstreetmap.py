"""Read small OSM map JSON snapshots. Ignore transit relations and unrelated POIs."""

from filmkit.geo import convert, projection

RAILWAYS = ("subway", "light_rail", "rail", "tram", "monorail")


def _nodes(elements):
    nodes, ambiguous = {}, set()
    for node in elements:
        if not isinstance(node, dict) or node.get("type") != "node":
            continue
        key = node.get("id")
        if type(key) not in (int, str):
            continue
        point = [node.get("lon"), node.get("lat")]
        if (
            not all(type(v) in (int, float) for v in point)
            or not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90)
            or (key in nodes and nodes[key] != point)
        ):
            ambiguous.add(key)
        nodes[key] = point
    for key in ambiguous:
        del nodes[key]
    return nodes


def _track(way, tags, nodes, project):
    key, railway, refs = way.get("id"), tags["railway"], way.get("nodes")
    if type(key) not in (int, str) or not str(key).strip() or railway not in RAILWAYS:
        raise ValueError("Missing track ID or unsupported railway")
    if not isinstance(refs, list) or len(refs) < 2 or any(type(i) not in (int, str) for i in refs):
        raise ValueError("Expected a line of node references")
    points = [project(nodes[i]) for i in refs]
    # Closed loops may repeat the first point. Never bridge missing or collapsed samples.
    closed = points[0] == points[-1]
    unique = points[:-1] if closed else points
    if len(unique) < (3 if closed else 2) or len(set(map(tuple, unique))) != len(unique):
        raise ValueError("Duplicate track vertex")
    value = tags.get("layer")
    try:
        layer = int(value) if type(value) in (int, str) else None
    except ValueError:
        layer = None

    def enabled(tag):
        value = tags.get(tag)
        return value is not None and str(value).strip().lower() not in ("", "0", "false", "no")

    return {
        "id": str(key),
        "railway": railway,
        "bridge": enabled("bridge"),
        "tunnel": enabled("tunnel"),
        "layer": layer,
        "points": points,
    }


def prepare(raw, site, *, tracks=False):
    nodes = (
        _nodes(raw["elements"])
        if tracks
        else {e["id"]: [e["lon"], e["lat"]] for e in raw["elements"] if e["type"] == "node"}
    )
    rails, rail_ids, lines = [], set(), set()
    features, anchors, water, omitted = [], [], [], []
    origin = site["origin"]
    project = projection(*origin)
    for index, e in enumerate(raw["elements"]):
        if not isinstance(e, dict) or not isinstance(e.get("tags", {}), dict):
            if tracks:
                omitted.append(f"element/{index}")
            continue
        tags = e.get("tags", {})
        if tags.get("name") == site["anchor"] and "id" in e and "type" in e:
            anchors.append(f"{e['type']}/{e['id']}")
        if e.get("type") != "way":
            continue
        rail_skipped = False
        if tracks and "railway" in tags:
            try:
                rail = _track(e, tags, nodes, project)
                path = tuple(map(tuple, rail["points"]))
                identity = (
                    rail["railway"],
                    rail["layer"],
                    rail["bridge"],
                    rail["tunnel"],
                    min(path, path[::-1]),
                )
                if rail["id"] in rail_ids or identity in lines:
                    raise ValueError("Duplicate track")
            except (ValueError, KeyError, TypeError, OverflowError):
                rail_skipped = True
                omitted.append(e.get("id", f"way/{index}"))
                if "id" not in e:
                    continue
            else:
                rails.append(rail)
                rail_ids.add(rail["id"])
                lines.add(identity)
        if not (tags.get("building") or tags.get("highway") or tags.get("natural") == "water"):
            continue
        try:
            coords = [nodes[i] for i in e["nodes"]]
            if tags.get("natural") == "water" and coords[0] == coords[-1]:
                water.append([project(p) for p in coords[:-1]])
                continue
            if tags.get("building"):
                kind = "Polygon"
            elif tags.get("highway") in {
                "motorway",
                "trunk",
                "primary",
                "secondary",
                "tertiary",
                "unclassified",
                "residential",
                "service",
                "living_street",
            }:
                kind = "LineString"
            else:
                continue
            for point in coords:
                project(point)
        except (ValueError, KeyError, TypeError, IndexError):
            if not rail_skipped:
                omitted.append(e["id"])
            continue
        geometry = {"type": kind, "coordinates": [coords] if kind == "Polygon" else coords}
        features.append({"id": e["id"], "geometry": geometry, "properties": tags})
    if not anchors:
        raise ValueError(f"Reference not found: {site['anchor']}")
    data = convert({"features": features}, *origin)
    data["skipped"].extend(omitted)
    if tracks:
        data["tracks"] = rails
    # Resolve coplanar intersections before creating Blender meshes.
    data["road_faces"] = []
    if data["paths"]:
        from shapely import LineString, constrained_delaunay_triangles, union_all

        strips = [LineString(r["points"]).buffer(r["width"] / 2, quad_segs=3) for r in data["paths"]]
        triangles = constrained_delaunay_triangles(union_all(strips))
        data["road_faces"] = [list(t.exterior.coords)[:3] for t in triangles.geoms]
    return dict(
        data,
        anchors=anchors,
        water=water,
        title=site["title"],
        attribution="© OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright",
    )
