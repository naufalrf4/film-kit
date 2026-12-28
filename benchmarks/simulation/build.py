"""Make a disposable rigid-body study. Pass an unused directory after --."""

import json
import random
import sys
from pathlib import Path

import bpy

kit = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(kit))
from filmkit.plan import fingerprint
from filmkit.records import put

from examples.product.form import surface
from modules.blender.lighting.studio import panel
from modules.blender.simulation import rigid


def box(name, size, location, active):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if active:
        mod = obj.modifiers.new("Rolled corners", "BEVEL")
        mod.width, mod.segments, mod.harden_normals = 0.023, 6, True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.rigidbody.object_add()
    body = obj.rigid_body
    body.type = "ACTIVE" if active else "PASSIVE"
    body.collision_shape = "BOX"
    body.use_margin = True
    body.collision_margin = 0.002
    body.restitution = 0.6
    body.friction = 0.65
    return obj


def pip_faces(cube, size):
    from mathutils import Vector

    ivory = surface("Porcelain", (0.98, 0.815, 0.55), 0.14, 0.22, coat=0.23)
    diagonal = [(-1, 1), (1, -1)]
    square = diagonal + [(-1, -1), (1, 1)]
    sets = [[(0, 0)], diagonal, [*diagonal, (0, 0)], square, [*square, (0, 0)], [*square, (-1, 0), (1, 0)]]
    axes = [(0, 0, 1), (1, 0, 0), (0, -1, 0), (0, 1, 0), (-1, 0, 0), (0, 0, -1)]
    for axis, points in zip(axes, sets, strict=True):
        normal = Vector(axis)
        rotate = normal.to_track_quat("Z", "Y")
        for x, y in points:
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=size * 0.078, depth=0.00065)
            obj = bpy.context.object
            obj.name = "Pip"
            obj.data.materials.append(ivory)
            obj.parent = cube
            obj.location = rotate @ Vector((x * size * 0.237, y * size * 0.237, size / 2 - 0.00012))
            obj.rotation_euler = rotate.to_euler()


def light(scene):
    from mathutils import Vector

    scene.world = bpy.data.worlds.new("Dusk")
    scene.world.color = (0.16, 0.19, 0.225)
    aim = (0.065, 0.20, 0.33)
    panel("Softbox", (-0.58, -0.66, 1.31), aim, (0.80, 0.95), 55, (1, 0.86, 0.67))
    panel("Edge", (0.12, 0.91, 0.92), aim, (0.85, 0.13), 30, (0.6, 0.8, 1))
    panel("Card", (0.96, -0.24, 0.49), aim, (0.17, 0.57), 8.7, (1, 0.72, 0.54))
    bpy.ops.object.camera_add(location=(1.15, -1.85, 1.24))
    cam = scene.camera = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.13
    cam.rotation_euler = (Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()


def build(root):
    if not bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
        raise ValueError("Start a new background process with factory settings")
    root.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    shot = dict(
        id="cast",
        beat="A die falls and comes to rest.",
        inputs=["cast.blend"],
        simulation="simulation.json",
        **{"in": 0, "out": 32},
    )
    spec = dict(
        version=1,
        fps=24,
        width=256,
        height=320,
        shots=[shot],
        render=dict(engine="CYCLES", device="CPU", samples=8, seed=17),
    )
    put(root, "film.json", spec)
    seed = 71
    rng = random.Random(seed)
    start, stop = -4, shot["out"]
    size = 0.28
    scene.render.fps = spec["fps"]
    scene.frame_start, scene.frame_end = 1, stop - start
    scene.frame_set(1)
    table = box("Slate", (9, 9, 0.1), (0, 0, -0.05), False)
    die = box("Die", (size,) * 3, (0, 0, 0.85), True)
    die.rotation_euler = (0.21, -0.27, 0.79 + rng.uniform(-0.01, 0.01))
    world = scene.rigidbody_world
    world.substeps_per_frame, world.solver_iterations = 12, 20
    world.point_cache.frame_start, world.point_cache.frame_end = 1, stop - start
    setup = dict(
        generator=fingerprint(Path(__file__)),
        sampler=fingerprint(Path(rigid.__file__)),
        gravity=list(scene.gravity),
        substeps=world.substeps_per_frame,
        iterations=world.solver_iterations,
        seed=seed,
        start=start,
        stop=stop,
        bodies={
            obj.name: dict(
                size=list(obj.dimensions),
                location=list(obj.location),
                rotation=list(obj.rotation_euler),
                mass=obj.rigid_body.mass,
                bounce=obj.rigid_body.restitution,
                friction=obj.rigid_body.friction,
                shape=obj.rigid_body.collision_shape,
                margin=obj.rigid_body.collision_margin,
            )
            for obj in (table, die)
        },
    )
    put(root, "setup.json", setup)
    rigid.capture(
        scene, root, spec, shot, inputs=["setup.json"], cache="poses.json", start=start, stop=stop, seed=seed
    )

    # Only these two fixture objects exist in this fresh process.
    scene.frame_set(1)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.rigidbody.objects_remove()
    bpy.ops.rigidbody.world_remove()
    scene.frame_start, scene.frame_end = 0, shot["out"] - 1
    scene.frame_set(0)
    report = rigid.bind(scene, root, spec, shot)
    table.data.materials.append(surface("Petrol suede", (0.006, 0.047, 0.050), 0, 0.66, grain=1100))
    die.data.materials.append(
        surface("Oxide lacquer", (0.56, 0.025, 0.007), 0.18, 0.225, coat=0.33, grain=1900)
    )
    pip_faces(die, size)
    light(scene)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = spec["render"]["samples"]
    scene.cycles.seed = spec["render"]["seed"]
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = spec["width"], spec["height"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "16"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.frame_set(7)
    bpy.ops.wm.save_as_mainfile(filepath=str(root / "cast.blend"))
    print("RIGID BOUND", json.dumps(report))


build(Path(sys.argv[sys.argv.index("--") + 1]).absolute())
