"""Original stainless commuter cab, facing -Y. Local origin is at rail level below the coupler."""

from math import atan, cos, pi, radians, sin, sqrt

import bpy
from form import bezel, dial, mesh, print_on, surface
from mathutils import Vector

# (height, half-beam, nose depth). Tapered apron and roof are part of the same loft.
_SECTIONS = (
    (0.33, 1.092, 0.45),
    (0.43, 1.173, 0.354),
    (0.64, 1.283, 0.26),
    (0.83, 1.334, 0.193),
    (1.08, 1.395, 0.147),
    (1.33, 1.424, 0.122),
    (1.54, 1.424, 0.12),
    (1.78, 1.424, 0.132),
    (2.05, 1.424, 0.158),
    (2.4, 1.424, 0.203),
    (2.75, 1.424, 0.265),
    (2.95, 1.424, 0.311),
    (3.06, 1.42, 0.345),
    (3.24, 1.394, 0.421),
    (3.35, 1.352, 0.484),
    (3.44, 1.284, 0.572),
    (3.51, 1.165, 0.682),
    (3.548, 0.992, 0.8),
    (3.56, 0.83, 0.94),
)
_DEPTH = 1.09
_STEPS = 64


def _nose(x, z):
    for (base, w0, y0), (top, w1, y1) in zip(_SECTIONS, _SECTIONS[1:]):
        if base <= z <= top:
            t = (z - base) / (top - base)
            w, y = w0 + t * (w1 - w0), y0 + t * (y1 - y0)
            return y + _DEPTH * (1 - sqrt(1 - (x / w) ** 2))
    raise ValueError("Panel is outside the cab profile")


def _shell(mats):
    vertices, faces, indices = [], [], []
    for row, (z, w, y) in enumerate(_SECTIONS):
        for i in range(_STEPS + 1):
            angle = pi * (i / _STEPS - 0.5)
            vertices.append((w * sin(angle), y + _DEPTH * (1 - cos(angle)), z))
        # Under the passenger deck the body rises clear of the bogies.
        end = 19.49 if z >= 0.83 else 1.87
        vertices.extend(((w, end, z), (-w, end, z)))
        if not row:
            continue
        size = _STEPS + 3
        for i in range(size):
            a, b = (row - 1) * size + i, (row - 1) * size + (i + 1) % size
            faces.append((a, b, b + size, a + size))
            if i < _STEPS:
                indices.append(0 if z < 1.78 else 1)
            else:
                indices.append(3 if z <= 0.83 else 2)
    faces.extend([tuple(reversed(range(size))), tuple(range(len(vertices) - size, len(vertices)))])
    indices.extend([3, 2])
    shell = mesh("Rolled cab shell", (0, 0, 0), vertices, faces, mats[0])
    for mat in mats[1:]:
        shell.data.materials.append(mat)
    shell.data.polygons.foreach_set("material_index", indices)
    for i, polygon in enumerate(shell.data.polygons[:-2]):
        polygon.use_smooth = i % size < _STEPS
    return shell


def _patch(name, x, z, w, h, radius, setback, mat):
    """Rounded patch tessellated onto the doubly curved nose, including narrow seals."""
    coords, faces = [], []
    half = w / 2 - radius
    profile = [-(half + radius * cos(i * pi / 12)) for i in range(6)]
    steps = max(2, round(w / 0.036))
    profile += [-half + 2 * half * i / steps for i in range(steps + 1)]
    profile += [half + radius * sin(i * pi / 12) for i in range(1, 7)]
    rows = max(2, round(h / 0.052))
    for column, u in enumerate(profile):
        extent = h / 2 - radius + sqrt(max(0, radius**2 - max(0, abs(u) - half) ** 2))
        for row in range(rows + 1):
            v = z + extent * (2 * row / rows - 1)
            n = len(coords)
            coords.append((x + u, _nose(x + u, v) - setback, v))
            if column and row:
                faces.append((n - rows - 2, n - 1, n, n - rows - 1))
    obj = mesh(name, (0, 0, 0), coords, faces, mat)
    obj.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    return obj


def _tube(name, points, radius, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth, data.bevel_resolution = radius, 2
    data.use_fill_caps = True
    path = data.splines.new("POLY")
    path.points.add(len(points) - 1)
    for p, xyz in zip(path.points, points):
        p.co = (*xyz, 1)
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _rail_mark(mat, z, width):
    verts, faces = [], []
    for i in range(_STEPS + 1):
        angle = pi * (i / _STEPS - 0.5)
        x = 1.424 * sin(angle)
        for level in (z, z + width):
            v = level + 0.397 * (1 - cos(angle))
            verts.append((x, _nose(x, v) - 0.012, v))
        k = 2 * i
        if k:
            faces.append((k - 2, k, k + 1, k - 1))
    return mesh("Swept stripe", (0, 0, 0), verts, faces, mat)


def _cab(font, black, gasket, glass, alloy, blue, amber, lamp):
    _rail_mark(blue, 1.348, 0.062)
    _rail_mark(alloy, 1.322, 0.012)
    for sign in (-1, 1):
        for name, margin, depth, mat in (
            ("Cab aperture", 0.045, 0.012, black),
            ("Cab seal", 0.025, 0.023, gasket),
            ("Panorama", 0, 0.034, glass),
        ):
            _patch(name, sign * 0.581, 2.37, 1.055 + margin, 1.15 + margin, 0.078, depth, mat)
        _patch("Cab marker glass", sign * 1.216, 2.38, 0.147, 0.98, 0.041, 0.019, glass)
        for i in range(3):
            _patch("Demister", sign * 0.581, 1.843 + 0.018 * i, 0.95, 0.003, 0.001, 0.038, gasket)
        # Arms bend around the glazing, blades lie just proud of the rubber seal.
        for name, a, b, r, mat, offset in (
            ("Wiper arm", (0.125, 1.764), (0.782, 1.955), 0.015, gasket, 0.065),
            ("Wiper link", (0.146, 1.785), (0.788, 1.979), 0.006, alloy, 0.067),
            ("Blade", (0.38, 1.855), (1.047, 2.049), 0.019, black, 0.080),
        ):
            points = []
            for i in range(13):
                x = sign * (a[0] + (b[0] - a[0]) * i / 12)
                z = a[1] + (b[1] - a[1]) * i / 12
                points.append((x, _nose(x, z) - offset, z))
            _tube(name, points, r, mat)
        dial("Wiper pivot", (sign * 0.131, 0.08, 1.768), 0.038, 0.049, gasket)
        for name, w, h, offset, mat in (
            ("Lamp rim", 0.476, 0.254, 0.014, alloy),
            ("Lamp well", 0.45, 0.231, 0.024, black),
            ("Lens", 0.369, 0.176, 0.031, glass),
        ):
            _patch(name, sign * 0.925, 3.169, w, h, h * 0.41, offset, mat)
        for i in range(3):
            _patch("Daylight LED", sign * 0.948, 3.122 + 0.047 * i, 0.188, 0.029, 0.012, 0.045, lamp)
        _patch("Indicator", sign * 0.772, 3.166, 0.038, 0.111, 0.014, 0.041, amber)
        beam = bpy.data.lights.new("Dipped headlight", "SPOT")
        beam.energy, beam.color = 44, (0.82, 0.91, 1)
        beam.spot_size, beam.spot_blend, beam.shadow_soft_size = radians(31), 0.8, 0.076
        obj = bpy.data.objects.new("Dipped headlight", beam)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = (sign * 0.947, _nose(0.947, 3.17) - 0.103, 3.17)
        obj.rotation_euler = Vector((sign * 0.042, -1, -0.306)).to_track_quat("-Z", "Y").to_euler()
    pitch = -atan(0.447)
    for name, width, depth, height, y, mat in (
        ("Display bezel", 1.213, 0.124, 0.328, 0.416, gasket),
        ("Destination panel", 1.124, 0.036, 0.279, 0.347, black),
    ):
        obj = bezel(name, (0, y, 3.174), (width, depth, height), 0.047, mat, 0.003)
        obj.rotation_euler.x = pitch
    letters = print_on("Destination", font, "Lebak Bulus", (0, 0.316, 3.174), 0.162, amber, 1.03)
    letters.rotation_euler.x += pitch
    letters.data.extrude = 0.001
    letters.data.bevel_depth = 0.0006


def _gear(black, metal, alloy):
    _patch("Drawgear recess", 0, 0.697, 1.29, 0.561, 0.12, 0.023, black)
    bezel("Mounting plate", (0, 0.217, 0.675), (0.72, 0.10, 0.391), 0.048, metal, 0.008)
    bezel("Automatic coupler", (0, 0.119, 0.688), (0.455, 0.208, 0.245), 0.034, alloy, 0.009)
    bezel("Socket", (0, 0.013, 0.688), (0.373, 0.020, 0.175), 0.025, black, 0.002)
    bezel("Knuckle", (-0.107, 0.021, 0.698), (0.089, 0.042, 0.103), 0.019, metal, 0.005)
    bezel("Jaw", (0.111, 0.021, 0.677), (0.077, 0.042, 0.106), 0.019, metal, 0.005)
    for x in (-0.033, 0.033):
        dial("Retainer", (x, 0.009, 0.678), 0.016, 0.012, alloy, 0)
    for sign in (-1, 1):
        dial("Hose collar", (sign * 0.408, 0.167, 0.676), 0.089, 0.124, metal, 0.004)
        dial("Pneumatic fitting", (sign * 0.408, 0.085, 0.676), 0.059, 0.069, alloy, 0.004)
        dial("Port", (sign * 0.408, 0.046, 0.676), 0.039, 0.011, black, 0)
        points = [
            (sign * (0.293 + 0.24 * i / 16), 0.101 + 0.13 * (i / 16) ** 2, 0.555 - 0.107 * sin(i * pi / 16))
            for i in range(17)
        ]
        _tube("Brake line", points, 0.023, black)
        for z in (0.585, 0.801):
            dial("Locking pin", (sign * 0.283, 0.158, z), 0.026, 0.035, alloy, 0)
    for i in range(3):
        _patch("Air inlet", 0, 1.059 + 0.053 * i, 0.88, 0.024, 0.01, 0.012, black)


def _sides(alloy, black, glass, metal, blue, amber, gasket):
    for sign in (-1, 1):

        def part(name, y, z, w, h, mat, radius=0.022, face=1.432, depth=0.009):
            obj = bezel(name, (sign * face, y, z), (w, depth, h), radius, mat, 0)
            obj.rotation_euler.z = sign * pi / 2
            return obj

        part("Sill", 10.43, 1.093, 18.08, 0.074, metal)
        part("Continuous waist line", 10.49, 1.776, 17.97, 0.062, blue, 0.012)
        part("Roof gutter", 10.585, 3.139, 17.78, 0.043, metal, 0.011, 1.419)
        part("Header", 10.585, 3.05, 17.78, 0.065, blue, 0.011)
        for y in (4.1, 8.26, 12.42, 16.58):
            part("Pocket seal", y, 2.04, 1.49, 1.956, black, 0.065, 1.434)
            for section in (-1, 1):
                c = y + section * 0.362
                part("Sliding door", c, 2.041, 0.698, 1.895, alloy, 0.038, 1.44)
                part("Door seal", c, 2.417, 0.53, 0.923, black, 0.068, 1.444, 0.004)
                part("Door glass", c, 2.417, 0.476, 0.867, glass, 0.055, 1.448, 0.004)
                part("Door band", c, 1.776, 0.70, 0.062, blue, 0.012, 1.448, 0.004)
                part("Finger guard", y + section * 0.033, 2.04, 0.028, 1.77, metal, 0.008, 1.446, 0.004)
            part("Door status", y, 3.031, 0.125, 0.03, amber, 0.009, 1.443, 0.004)
        for y, length in ((2.36, 1.06), (6.18, 2.15), (10.34, 2.15), (14.50, 2.15), (18.34, 1.48)):
            part("Window seal", y, 2.39, length + 0.09, 1.065, black, 0.092, 1.434)
            part("Saloon pane", y, 2.39, length, 1.01, glass, 0.077, 1.44, 0.005)
            if length > 1.6:
                part("Window pillar", y, 2.39, 0.058, 1.017, metal, 0.011, 1.444, 0.006)
            for dz in (0, 0.044, 0.088):
                part("Sill extrusion", y, 0.921 + dz, length, 0.015, metal, 0.006, 1.374)
        for y in (1.714, 3.019):
            part("Cab service seam", y, 2.049, 0.013, 1.868, gasket, 0.006, 1.432)
        part("Cab door handle", 2.851, 1.58, 0.068, 0.207, gasket, 0.021, 1.437)
        part("Handle insert", 2.851, 1.58, 0.035, 0.156, alloy, 0.014, 1.444, 0.006)
        for i in range(7):
            part("Brake ventilation", 2.083 + i * 0.066, 1.457, 0.032, 0.257, black, 0.014, 1.44)


def _chassis(black, metal, alloy):
    for sign in (-1, 1):
        bezel("Antenna base", (sign * 0.45, 2.24, 3.593), (0.322, 0.346, 0.076), 0.022, metal, 0.005)
        bezel("Radio radome", (sign * 0.45, 2.24, 3.666), (0.154, 0.236, 0.108), 0.043, black, 0.006)
    for y in (3.04, 16.55):
        for sign in (-1, 1):
            bezel("Bogie beam", (sign * 0.794, y, 0.527), (0.163, 2.85, 0.231), 0.039, black, 0.012)
        for axle in (y - 1.045, y + 1.045):
            for sign in (-1, 1):
                for name, x, radius, depth, mat in (
                    ("Tread", 0.5645, 0.386, 0.11, metal),
                    ("Wheel flange", 0.516, 0.408, 0.023, black),
                    ("Brake disc", 0.612, 0.282, 0.053, alloy),
                    ("Axle box", 0.735, 0.148, 0.244, black),
                    ("Bearing", 0.875, 0.092, 0.044, metal),
                ):
                    wheel = dial(name, (sign * x, axle, 0.386), radius, depth, mat, 0)
                    wheel.rotation_euler.z = pi / 2
                    if name in {"Tread", "Wheel flange", "Brake disc"}:
                        wheel["rolling_radius"] = 0.386
    for y in (6.49, 9.55, 12.55):
        bezel("Equipment rack", (0, y, 0.72), (2.31, 2.41, 0.41), 0.036, metal, 0.011)
        bezel("Roof ventilator", (0, y, 3.632), (1.39, 2.36, 0.176), 0.073, alloy, 0.015)
        for x in (-0.43, 0, 0.43):
            bezel("Louvre", (x, y, 3.714), (0.326, 1.88, 0.012), 0.005, black, 0)
    bezel("Gangway", (0, 19.54, 2.095), (1.19, 0.12, 2.214), 0.113, black, 0.015)


def build(font):
    """Build a 19.6 × 2.9 m lead car without changing the camera or world."""
    scene = bpy.context.scene
    prior = set(scene.objects)
    navy = surface("Midnight enamel", (0.006, 0.021, 0.092), 0.51, 0.24, coat=0.74)
    cowl = surface("Blue black cowl", (0.006, 0.013, 0.027), 0.43, 0.21, coat=0.7)
    alloy = surface("Satin stainless", (0.488, 0.55, 0.58), 0.74, 0.305, coat=0.26, grain=145)
    black = surface("Carbon", (0.006, 0.008, 0.012), 0.21, 0.39)
    gasket = surface("Weatherstrip", (0.021, 0.025, 0.029), 0.09, 0.49)
    glass = surface("Solar glass", (0.014, 0.034, 0.042), 0.43, 0.172, coat=0.61)
    tree = glass.node_tree
    position = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    height = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(position, height.inputs[0])
    tint = tree.nodes.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].color = (0.009, 0.016, 0.019, 1)
    tint.color_ramp.elements[1].color = (0.012, 0.029, 0.033, 1)
    tint.color_ramp.elements.new(0.32).color = (0.045, 0.071, 0.077, 1)
    tree.links.new(height.outputs["Z"], tint.inputs[0])
    tree.links.new(tint.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    metal = surface("Gunmetal", (0.105, 0.127, 0.156), 0.71, 0.27)
    blue = surface("Electric blue", (0.018, 0.305, 0.827), 0.28, 0.22, coat=0.55)
    amber = surface("Amber LED", (1, 0.22, 0.026), 0.08, 0.28, glow=5.1)
    lamp = surface("Projector LED", (0.78, 0.881, 1), 0.04, 0.16, glow=24)
    _shell((navy, cowl, alloy, metal))
    _cab(font, black, gasket, glass, alloy, blue, amber, lamp)
    _gear(black, metal, alloy)
    _sides(alloy, black, glass, metal, blue, amber, gasket)
    _chassis(black, metal, alloy)
    root = bpy.data.objects.new("Lead car", None)
    scene.collection.objects.link(root)
    for obj in list(scene.objects):
        if obj != root and obj not in prior:
            obj.parent = root
    return root


def arrive(car, fps, last, brake=1.22):
    """Decelerate along -Y until parked at the platform mark. Keep fixed axleboxes upright."""
    rolling = [obj for obj in car.children if "rolling_radius" in obj]
    if fps <= 0 or brake <= 0 or last < 1 or not rolling:
        raise ValueError("Expected a railcar, braking distance and frame rate")
    origin = car.location.y
    for frame in range(last + 1):
        remaining = 0.5 * brake * ((last - frame) / fps) ** 2
        car.location.y = origin + remaining
        car.keyframe_insert("location", index=1, frame=frame)
        for wheel in rolling:
            # Each disc's local Y axis points west after the quarter-turn about Z.
            wheel.rotation_euler.y = remaining / wheel["rolling_radius"]
            wheel.keyframe_insert("rotation_euler", index=1, frame=frame)
