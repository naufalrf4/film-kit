"""A car yields to a pedestrian. Build a local scene and measure every baked frame."""

import json
import sys
from pathlib import Path

import bpy

kit = Path(__file__).resolve().parents[2]
adapter, cache, output = [Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1 :]]
if output.exists() or not bpy.app.background or bpy.data.filepath:
    raise ValueError("Use a fresh Blender background process and a new output directory")
sys.path[:0] = [str(kit), str(adapter)]

from shots.delivery.actors import Actor
from shots.delivery.handfit import restore
from shots.traffic import cars
from shots.traffic.forms import light

from modules.blender.architecture.facade import finish, windows
from modules.blender.cameras.camera import dolly
from modules.blender.characters.human import audit_walk, seat_driver, walk
from modules.blender.geometry.layout import blocks
from modules.blender.materials.surface import pbr, stone, wet
from modules.blender.traffic.routes import Crossing, Route, Vehicle, queue
from modules.blender.traffic.traffic import audit_cars, follow
from modules.blender.vehicles.grip import audit_driver

FPS, STOP = 24, 112


def traffic():
    road = {"highway": "primary", "width": 3.6, "oneway": "yes", "points": [(0, -22), (0, 35)]}
    route = Route.from_path(road)
    flow = queue(
        route,
        {"lead": Vehicle(12, 6, 4.8), "tail": Vehicle(4, 5, 3.8)},
        0,
        STOP,
        FPS,
        crossings=[Crossing(19.2, 0, 82, 4)],
    )
    fleet, driver_reports = [], {}
    for key, paint in [("lead", "Indigo"), ("tail", "Ivory")]:
        car, _ = cars.vehicle(cars.model(0, paint, hero=True), None, (0, 0, 0), 0)
        # This model ships opaque front glazing. Reuse its rain-beaded side glass.
        slots = car.data.materials
        pane = slots.find("Jalan · Moving side glass")
        tint = slots.find("Jalan · Tinted rear glass")
        if min(pane, tint) < 0:
            raise ValueError("Check glass material names on this vehicle version")
        for face in car.data.polygons:
            if face.material_index == tint and face.center.y > 0.5:
                face.material_index = pane
        wheels = [w for w in car.children if w.name.startswith("Rolling alloy")]
        lamps = [
            light("Stop", (s * 0.55, -2.18, 0.69), 24, (1, 0.009, 0.004), 0.35, parent=car) for s in (-1, 1)
        ]
        for sign in (-1, 1):
            light(
                "Beam",
                (0.6 * sign, 2.22, 0.55),
                42,
                (1, 0.83, 0.68),
                0.5,
                (0.8 * sign, 7, 0),
                parent=car,
            )
        follow(car, wheels, route, flow[key], lamps=lamps)
        driver = Actor(
            cache,
            "Driver",
            female=key == "tail",
            hair="short02",
            shirt="tshirt",
            color=(0.12, 0.18, 0.23),
            detail=False,
        )
        glance = [(0, 0.0), (32, 0.16), (52, 0.02), (71, -0.11), (88, 0.0)] if key == "lead" else ()
        restore(cache, driver)
        seat_driver(driver, car, glance=glance)
        driver_reports[key] = audit_driver(driver.root, driver.meshes["Body"], 0, STOP)
        light("Dashboard", (0.46, 0.61, 1.22), 2.6, (1, 0.84, 0.66), 0.25, (0.43, 0.06, 1.25), parent=car)
        fleet.append(car)
    return fleet, driver_reports


def crossing():
    textures = {
        key: cache / "assets/traffic" / f"asphalt_02_{suffix}_2k.jpg"
        for key, suffix in (("Base Color", "diff"), ("Normal", "nor_gl"), ("Roughness", "rough"))
    }
    road = pbr("Asphalt", textures, normal_strength=0.4)
    wet(road, 0.63)
    bpy.ops.mesh.primitive_plane_add(size=120)
    ground = bpy.context.object
    ground.data.materials.append(road)
    for uv in ground.data.uv_layers.active.data:
        uv.uv *= 24
    chalk = stone("Worn marking", (0.53, 0.5, 0.43), scale=2, roughness=(0.3, 0.67))
    blocks("Crosswalk", (0.4, 3.29, 0.002), [(x * 0.74, -0.84, 0) for x in range(-5, 6)], chalk, bevel=0)
    blocks("Stop bar", (3.6, 0.18, 0.002), [(0, -2.8, 0)], chalk, bevel=0)
    blocks(
        "Centre",
        (0.1, 1.5, 0.002),
        [(1.8, 3.4 * i, 0) for i in range(-6, 3) if i not in (-1, 0)],
        chalk,
        bevel=0,
    )


def street():
    wall = stone("Basalt", (0.15, 0.13, 0.11))
    plain = stone("Plaster", (0.18, 0.21, 0.24))
    lens = finish("Amber", (1, 0.54, 0.2), glow=4)
    buildings = []
    for sign in (-1, 1):
        x = sign * 7.5
        blocks("Footway", (3.42, 70, 0.12), [(sign * 5.95, -3, 0)], wall)
        blocks("Tower", (8, 44, 51), [(sign * 11.5, -12, 0)], plain)
        ring = [(x, -34), (x, 10), (x + sign * 8, 10), (x + sign * 8, -34)]
        buildings.append({"id": sign, "height": 51, "ring": ring})
        blocks("Lamp", (0.1, 0.1, 4.2), [(sign * 4.9, y, 0.12) for y in range(-24, 4, 6)], wall)
        blocks("Streetlight", (0.56, 0.26, 0.12), [(sign * 4.9, y, 4.25) for y in range(-24, 4, 6)], lens)
        for y in range(-24, 4, 6):
            light("Top lamp", (sign * 4.9, y, 4.1), 280, (1, 0.59, 0.27), 0.42)
    blocks("Backdrop", (31, 8, 42), [(0, -37, 0)], plain)
    buildings.append({"id": 0, "height": 42, "ring": [(-15, -33), (15, -33), (15, -41), (-15, -41)]})
    windows(buildings, 41)
    light("Softbox", (-1.5, 2.5, 4.7), 380, (1, 0.85, 0.72), 3.8, (0, -1, 0.9))
    light("Rim", (3, -4.6, 3.1), 520, (0.55, 0.78, 1), 3.0, (0, -1, 1))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, STOP - 1
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 512, 288
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.4
scene.cycles.samples = 5
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.world = bpy.data.worlds.new("Dusk")
scene.world.color = (0.16, 0.25, 0.36)
dolly((3.56, 8.68, 1.12), (2.4, 8.0, 1.18), (0, -1.26, 1), 0, STOP, lens=51)
scene.camera.data.dof.use_dof = True
scene.camera.data.dof.aperture_fstop = 3.8
fleet, drivers = traffic()
actor = Actor(
    cache,
    "Pedestrian",
    female=True,
    shirt="shirt",
    color=(0.81, 0.34, 0.14),
    hair="ponytail01",
    detail=False,
)
root = walk(actor, (-2.72, -0.84), 1, 0, FPS, STOP, ground=0.003, speed=1.22, cadence=1.05)
audit = {
    "traffic": audit_cars(fleet, 0, STOP, pedestrians=(root,)),
    "character": audit_walk(root),
    **drivers,
}
output.mkdir(parents=True)
(output / "audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False))
if any(section["issues"] for section in audit.values()):
    raise ValueError("Motion audit failed. See audit.json")
crossing()
street()
scene.frame_set(48)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output / "crossing.blend"))
