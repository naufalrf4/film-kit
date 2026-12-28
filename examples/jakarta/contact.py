"""Use after opening a saved benchmark scene. Exit nonzero on a physical QA flag."""

import json
import sys
from pathlib import Path

import bpy

kit = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(kit)]
from modules.blender.characters.human import audit_walk
from modules.blender.traffic.traffic import audit_cars
from modules.blender.vehicles.grip import audit_driver

scene = bpy.context.scene
people = [obj for obj in scene.objects if "filmkit_walk" in obj]
vehicles = [obj for obj in scene.objects if "filmkit_vehicle" in obj]
if len(people) != 2 or len(vehicles) != 63:
    raise ValueError("Expected two walkers and 63 cars")
reports = {root.name: audit_walk(root, ground=0.151) for root in people}
reports["traffic"] = audit_cars(vehicles, 0, 48, pedestrians=people)
drivers = [obj for obj in scene.objects if obj.name.startswith("Driver") and obj.type == "ARMATURE"]
if not drivers:
    raise ValueError("Missing drivers")
for driver in drivers:
    skin = next(child for child in driver.children if " • Body" in child.name)
    reports[driver.name] = audit_driver(driver, skin, 0, 48)
print("FILMKIT_QA " + json.dumps(reports))
if any(entry["issues"] for entry in reports.values()):
    raise ValueError("Check FILMKIT_QA for contact errors")
