import math
import random
import unittest

from filmkit.geo import convert
from filmkit.motion import Body, collisions, contacts, overlap, wheel_error

from modules.blender.characters.human import step
from modules.blender.traffic.routes import Crossing, Route, Vehicle, queue


def road(**kwargs):
    return {"highway": "primary", "oneway": None, "width": 6.4, "points": [[0, 0], [0, 80]], **kwargs}


class PathTest(unittest.TestCase):
    def test_projected_two_way_street(self):
        feature = {
            "properties": {"highway": "residential", "width": "6.4 m"},
            "geometry": {"type": "LineString", "coordinates": [[106.8, -6.2], [106.8, -6.199]]},
        }
        path = convert({"features": [feature]}, 106.8, -6.2)["paths"][0]
        outbound = Route.from_path(path)
        inbound = Route.from_path(path, reverse=True)
        self.assertAlmostEqual(outbound.sample(10)[0], -1.6)
        self.assertAlmostEqual(inbound.sample(10)[0], 1.6)
        self.assertAlmostEqual(outbound.sample(10)[2], 0)
        self.assertAlmostEqual(abs(inbound.sample(10)[2]), math.pi)
        self.assertAlmostEqual(Route.from_path(path, left_hand=False).sample(10)[0], 1.6)

    def test_oneway_and_invalid_geometry(self):
        self.assertEqual(Route.from_path(road(oneway="-1")).sample(5)[:2], (0.0, 75.0))
        with self.assertRaises(ValueError):
            Route.from_path(road(oneway="yes"), reverse=True)
        for bad in (
            road(oneway="reversible"),
            road(width=2),
            road(highway="footway"),
            road(points=[[0, 0], [0, 0]]),
            road(points=[[0, 0], [5, 0], [0, 0]]),
        ):
            with self.assertRaises(ValueError):
                Route.from_path(bad)
        with self.assertRaises(ValueError):
            Route.from_path(road()).sample(-0.1)

    def test_chosen_intersection_branches(self):
        north = road(points=[[0, 0], [0, 40]])
        east = road(points=[[45, 40], [0, 40]])
        turn = Route.from_chain([(north, False), (east, True)])
        self.assertEqual(len(turn.bends), 1)
        self.assertAlmostEqual(turn.sample(turn.length)[1], 41.6)
        with self.assertRaises(ValueError):
            Route.from_chain([(north, False), (east, False)])
        with self.assertRaises(ValueError):
            Route.from_chain([(north, False), (dict(east, oneway="yes"), True)])
        with self.assertRaises(ValueError):
            Route.from_chain([(north, False), (dict(east, oneway="-1"), False)])

    def test_bend_and_arc_length(self):
        route = Route([(0, 0), (0, 50), (50, 50)])
        self.assertAlmostEqual(route.length, 84 + 4 * math.pi, places=3)
        self.assertAlmostEqual(route.sample(route.length / 2)[2], -math.pi / 4, places=4)
        self.assertAlmostEqual(route.sample(route.length / 2)[3], -0.125, places=3)
        self.assertEqual(route.sample(route.length)[:2], (50.0, 50.0))
        mirror = Route([(0, 0), (0, 50), (-50, 50)])
        self.assertAlmostEqual(mirror.sample(mirror.length / 2)[3], 0.125, places=3)


class QueueTest(unittest.TestCase):
    def test_yield_and_restart(self):
        route = Route.from_path(road())
        cars = {"tail": Vehicle(4, 9, 5), "lead": Vehicle(13, 8, 7)}
        flow = queue(route, cars, 0, 480, 24, crossings=[Crossing(35, 0, 172)])
        head = flow["lead"]
        self.assertEqual(len(head), 480)
        self.assertAlmostEqual(head[143].distance, 32.7)
        self.assertAlmostEqual(head[143].speed, 0)
        self.assertAlmostEqual(head[172].distance, 32.7)
        self.assertGreater(head[173].speed, 0)
        self.assertAlmostEqual(head[-1].distance + 2.3, route.length)
        for a, b in zip(head, flow["tail"]):
            self.assertGreaterEqual(a.distance - b.distance, 6.6 - 1e-7)
            for s in (a, b):
                self.assertLessEqual(s.acceleration, 1.8 + 1e-8)
                self.assertGreaterEqual(s.acceleration, -3.0 - 1e-8)

    def test_seeded_queues(self):
        rng = random.Random(42)
        lane = Route.from_path(road())
        for _ in range(24):
            cars = {str(i): Vehicle(4 + 8 * i, rng.uniform(3, 11)) for i in range(4)}
            line = Crossing(rng.uniform(40, 55), 0, rng.randrange(100, 230))
            fps = rng.choice([12, 24, 25, 30, 60])
            traces = queue(lane, cars, 0, 18 * fps, fps, crossings=[line])
            for lead, tail in zip(list(traces.values()), list(traces.values())[1:]):
                for a, b in zip(lead, tail):
                    self.assertGreaterEqual(a.distance - b.distance, 6.6 - 1e-7)
                    if a.frame < line.stop:
                        self.assertLessEqual(a.distance + 2.3, line.distance + 1e-7)

    def test_slow_before_bend(self):
        route = Route([(0, 0), (0, 50), (50, 50)])
        path = queue(route, {"car": Vehicle(5.0, 11.0, 7.0)}, 0, 480, 24)["car"]
        start, end, radius = route.bends[0]
        self.assertGreater(max(p.speed for p in path), 10.0)
        self.assertLessEqual(max(p.speed**2 / radius for p in path if start <= p.distance <= end), 2.1 + 1e-7)
        self.assertTrue(any(p.acceleration < 0 and p.distance < start for p in path))

    def test_signal_too_late(self):
        route = Route.from_path(road())
        for p in (8.0, 13.0):
            with self.assertRaises(ValueError):
                queue(route, {"a": Vehicle(7, 12, 10)}, 0, 60, 24, crossings=[Crossing(p, 0, 45)])
        with self.assertRaises(ValueError):
            queue(route, {"a": Vehicle(3, 12), "b": Vehicle(7, 10)}, 0, 30, 24)


class PhysicalTest(unittest.TestCase):
    def test_walk_drifts(self):
        for cadence in (1.0, 1.03, 1.21):
            samples = []
            for frame in range(120):
                t = frame / 24
                feet = {}
                for index in range(2):
                    y, z, _, planted = step(t * cadence + index * 0.5, 1.19 / cadence)
                    feet[str(index)] = (0.0, y - t * 1.19, z, planted)
                samples.append((frame, feet))
            result = contacts(samples, 0.0)
            self.assertFalse(result["issues"])
        slip = [
            (i, {"left": (0.002 * i, 0.0, 0.02, True), "right": (0.0, 0.3, -0.03, False)}) for i in range(8)
        ]
        result = contacts(slip, 0.0)
        self.assertAlmostEqual(result["max_slip_m"], 0.014)
        self.assertEqual({v["type"] for v in result["issues"]}, {"foot_slip", "floating", "penetration"})
        with self.assertRaises(ValueError):
            contacts([slip[0], slip[2]], 0.0)

    def test_wheel_roll(self):
        start = (0.0, 0.0, 0.0)
        self.assertAlmostEqual(wheel_error(start, (0.0, 0.6, -2.0), 0.3), 0.0)
        self.assertAlmostEqual(wheel_error(start, (0.0, 0.6, 2.0), 0.3), 1.2)
        with self.assertRaises(ValueError):
            wheel_error(start, start, 0.0)

    def test_oriented_collision_and_broadphase(self):
        a = Body(0, 0, 0, 2.0, 4.0)
        b = Body(2, 0, 0, 2.0, 4.0)
        self.assertFalse(overlap(a, b))
        self.assertTrue(overlap(a, Body(2, 0, math.pi / 2, 2.0, 4.0)))
        rng = random.Random(27)
        bodies = {
            str(i): Body(
                rng.uniform(-20, 20),
                rng.uniform(-20, 20),
                rng.uniform(-4, 4),
                rng.uniform(0.3, 2.6),
                rng.uniform(0.4, 12.0),
            )
            for i in range(200)
        }
        expected = {(i, j) for i, a in bodies.items() for j, b in bodies.items() if i < j and overlap(a, b)}
        self.assertEqual(set(collisions(bodies)), expected)
