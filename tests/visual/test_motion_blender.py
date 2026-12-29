"""Integrate keyframe baking and post-edit audits in an empty CPU-only Blender scene."""

import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


def probe():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from modules.blender.traffic.routes import Crossing, Route, Vehicle, queue
    from modules.blender.traffic.traffic import animate, audit_cars, follow

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_set(11)

    def empty(name, parent=None, at=(0, 0, 0)):
        obj = bpy.data.objects.new(name, None)
        scene.collection.objects.link(obj)
        obj.parent = parent
        obj.location = at
        return obj

    def model():
        root = empty("Car")
        wheels = [empty("Wheel", root, (x, y, 0.318)) for x in (-0.79, 0.79) for y in (-1.32, 1.32)]
        return root, wheels

    route = Route([(0, 45), (0, 0), (45, 0)])
    traces = queue(
        route,
        {"lead": Vehicle(12, 7, 4), "tail": Vehicle(3, 6, 3)},
        0,
        300,
        24,
        crossings=[Crossing(27, 0, 105)],
    )
    cars = []
    for samples in traces.values():
        car, tires = model()
        follow(car, tires, route, samples, body=empty("Body", car))
        cars.append(car)
    report = audit_cars(cars, 0, 300)
    assert not report["issues"], report["issues"][:2]
    assert scene.frame_current == 11
    scene.frame_set(98)
    assert abs(cars[0].location.y - 20.3) < 1e-5
    car, tires = model()
    animate(car, tires, (0, 0), 34.0, 7.0, 0.0, 0, 30, 24, variation=0.09)
    assert not audit_cars([car], 0, 30)["issues"]
    assert not math.isclose(tires[0].rotation_euler.x, tires[2].rotation_euler.x)
    scene.frame_set(6)
    tires[0].rotation_euler.x += 0.3
    tires[0].keyframe_insert("rotation_euler", frame=6)
    tires[1].location.z += 0.018
    intruder = empty("Pedestrian", at=car.location)
    report = audit_cars([car], 0, 30, pedestrians=[intruder])
    assert {i["type"] for i in report["issues"]} == {"wheel_slip", "floating", "collision"}
    print("MOTION PROBE PASSED")


class BakeTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"), "Blender required")
    def test_baked_animation_and_deliberate_slip(self):
        result = subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "-P",
                Path(__file__).resolve(),
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=90,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-1500:])
        self.assertIn("MOTION PROBE PASSED", result.stdout)


if __name__ == "__main__":
    probe()
