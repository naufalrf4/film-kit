"""Offline OSM transit fixtures, independent of external maps or an active account."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from filmkit.geo import projection
from filmkit.osm import prepare

SITE = {"title": "Station", "origin": [106.8, -6.2], "anchor": "Platform"}


def way(key, refs, railway="subway", **tags):
    return {"type": "way", "id": key, "nodes": refs, "tags": {"railway": railway, **tags}}


def snapshot(*elements):
    nodes = [
        {"type": "node", "id": 1, "lon": 106.8, "lat": -6.2, "tags": {"name": "Platform"}},
        {"type": "node", "id": 2, "lon": 106.801, "lat": -6.2},
        {"type": "node", "id": 3, "lon": 106.8, "lat": -6.201},
    ]
    return {"elements": nodes + list(elements)}


class TransitTest(unittest.TestCase):
    def test_default_has_original_schema_and_no_rail_in_roads(self):
        data = prepare(snapshot(way(12, [1, 2])), SITE)
        self.assertEqual(
            list(data),
            [
                "origin",
                "buildings",
                "paths",
                "skipped",
                "road_faces",
                "anchors",
                "water",
                "title",
                "attribution",
            ],
        )
        self.assertEqual(data["anchors"], ["node/1"])
        self.assertEqual(data["paths"], [])
        self.assertEqual(data["skipped"], [])

    def test_supported_lines_preserve_order_and_dimensions(self):
        data = prepare(
            snapshot(
                way(10, [2, 1], bridge="viaduct", layer="3"),
                way(11, [1, 2], "light_rail", tunnel="yes", layer="-1"),
                way(12, [1, 2], "rail", bridge="no", tunnel="false", layer="unknown"),
                way(13, [1, 2], "tram", layer=0),
                way(14, [1, 2, 3, 1], "monorail"),
            ),
            SITE,
            tracks=True,
        )
        rails = data["tracks"]
        self.assertEqual([r["railway"] for r in rails], ["subway", "light_rail", "rail", "tram", "monorail"])
        project = projection(*SITE["origin"])
        self.assertEqual(
            rails[0],
            {
                "id": "10",
                "railway": "subway",
                "layer": 3,
                "bridge": True,
                "tunnel": False,
                "points": [project([106.801, -6.2]), [0.0, 0.0]],
            },
        )
        self.assertEqual([r["layer"] for r in rails], [3, -1, None, 0, None])
        self.assertEqual([r["tunnel"] for r in rails], [False, True, False, False, False])
        self.assertFalse(rails[2]["bridge"])
        self.assertEqual(data["skipped"], [])

    def test_omit_invalid_geometry_without_joining_across_gaps(self):
        data = prepare(
            snapshot(
                {"type": "node", "id": 4, "lon": 106.8},
                {"type": "node", "id": 5, "lon": 106.8, "lat": -7.2},
                {"type": "node", "id": 6, "lon": "106.8", "lat": -6.2},
                {"type": "node", "id": 7, "lon": float("nan"), "lat": -6.2},
                {"type": "node", "id": 8, "lon": 106.8, "lat": -6.2},
                {"type": "node", "id": 8, "lon": 106.9, "lat": -6.2},
                {"type": "way", "id": 30, "tags": {"railway": "rail"}},
                way(31, [1, 4, 2]),
                way(32, [1, 5]),
                way(33, [1, 6]),
                way(34, [1, 7]),
                way(35, [1, 8]),
                way(36, [1, 999, 2]),
                way(37, [1]),
                way(38, [1, 2, 2]),
                way(39, [1, 2, 1]),
                way(40, []),
                way(41, [1, 2], "platform"),
                way(42, None, highway="residential"),
                way(43, [1, {}]),
                way(44, [1, 2, 3]),
            ),
            SITE,
            tracks=True,
        )
        self.assertEqual(data["skipped"], list(range(30, 44)))
        self.assertEqual([r["id"] for r in data["tracks"]], ["44"])

    def test_duplicate_way_or_reversed_line_but_keep_stacked_tracks(self):
        data = prepare(
            snapshot(way(10, [1, 2]), way(10, [1, 3]), way(11, [2, 1]), way(12, [1, 2], layer=-1)),
            SITE,
            tracks=True,
        )
        self.assertEqual(data["skipped"], [10, 11])
        self.assertEqual([r["id"] for r in data["tracks"]], ["10", "12"])

    def test_cli_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sites = root / "sites.json"
            sites.write_text(json.dumps({"station": SITE}))
            source = root / "raw.json"
            source.write_text(json.dumps(snapshot(way(12, [1, 2]))))
            results = []
            for args in ([], ["--tracks"]):
                target = root / str(len(results))
                subprocess.run(
                    [sys.executable, "-m", "filmkit.osm", sites, "station", source, target, *args],
                    check=True,
                    capture_output=True,
                )
                results.append(json.loads(target.read_text()))
            self.assertEqual(results[1].pop("tracks")[0]["id"], "12")
            self.assertEqual(results[0], results[1])
