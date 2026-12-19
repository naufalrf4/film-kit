import unittest

from filmkit.geo import convert, projection


class GeoTest(unittest.TestCase):
    def test_city(self):
        for x, y in [(106.82, -6.19), (110.82, -7.57)]:
            p = projection(x, y)
            self.assertEqual(p([x, y]), [0, 0])
            self.assertAlmostEqual(p([x + 0.001, y])[0], 110, delta=1)
            self.assertRaises(ValueError, p, [x + 1, y])
            ring = [[x, y], [x + 0.001, y], [x, y + 0.001], [x, y]]
            item = dict(
                properties={"building": "yes", "building:levels": "3"},
                geometry=dict(type="Polygon", coordinates=[ring]),
            )
            scene = convert(dict(features=[item]), x, y)
            self.assertAlmostEqual(scene["buildings"][0]["height"], 9.6)
            item["geometry"]["coordinates"].append(ring)
            self.assertEqual(convert(dict(features=[item]), x, y)["skipped"], ["0"])
