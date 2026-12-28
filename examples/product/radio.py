"""Original tabletop radio with an actual perforated grille and a mechanical tuner."""

from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from form import bezel, dial, mesh, print_on, rod, surface


def speaker(mat):
    verts, faces = [], []
    pitch = 0.00225
    for i in range(-21, 22):
        for j in range(-22, 23):
            x, z = i * pitch, j * pitch
            if max(0, abs(x) - 0.039) ** 2 + max(0, abs(z) - 0.041) ** 2 > 0.010**2:
                continue
            k = len(verts)
            for depth, r in ((0, 0), (0, 0.00088), (0.00022, 0.00074), (0.001, 0.00074)):
                for n in range(16):
                    a = tau * n / 16
                    size = r or pitch * 0.5 / max(abs(cos(a)), abs(sin(a)))
                    verts.append((x + size * cos(a), depth, z + size * sin(a)))
            for row in range(3):
                for n in range(16):
                    a, b = k + 16 * row + n, k + 16 * row + (n + 1) % 16
                    faces.append((a, b, b + 16, a + 16))
    return mesh("Punch plate", (-0.039, -0.044, 0.074), verts, faces, mat)


def build(fonts):
    cream = surface("Warm ivory", (0.82, 0.67, 0.43), 0.12, 0.33, grain=2800)
    shell = surface("Petrol enamel", (0.012, 0.104, 0.111), 0.28, 0.32, coat=0.34, grain=1700)
    dark = surface("Recess", (0.005, 0.009, 0.011), 0.07, 0.43)
    black = surface("Graphite", (0.016, 0.024, 0.025), 0.55, 0.29, grain=3200)
    trim = surface("Champagne aluminium", (0.74, 0.48, 0.21), 0.91, 0.235, grain=4200)
    grille = surface("Anodized grille", (0.48, 0.31, 0.16), 0.77, 0.36, grain=2700)
    red = surface("Enamel pointer", (0.96, 0.056, 0.009), 0.17, 0.23, coat=0.5, glow=0.38)
    warm = surface("Pilot lamp", (1, 0.295, 0.046), 0.03, 0.25, glow=4)
    ink = surface("Screen print", (0.93, 0.76, 0.48), 0.18, 0.4, glow=0.12)
    face = bpy.data.fonts.load(str(Path(fonts) / "NotoSans-Medium.ttf"))
    logo = bpy.data.fonts.load(str(Path(fonts) / "NotoSerifDisplay-Bold.ttf"))
    for x in (-0.074, 0.074):
        for y in (-0.024, 0.024):
            rod("Foot", (x, y, 0), (x, y, 0.008), 0.010, dark)
    bezel("Cabinet", (0, 0.002, 0.074), (0.210, 0.080, 0.136), 0.018, shell, 0.005)
    bezel("Gasket", (0, -0.037, 0.074), (0.207, 0.003, 0.133), 0.017, dark, 0.0006)
    bezel("Front trim", (0, -0.0386, 0.074), (0.206, 0.002, 0.132), 0.016, trim, 0.00055)
    bezel("Baffle", (0, -0.0397, 0.074), (0.202, 0.0023, 0.128), 0.014, shell, 0.00065)
    bezel("Speaker lip", (-0.039, -0.041, 0.074), (0.106, 0.004, 0.110), 0.014, trim, 0.00075)
    bezel("Speaker shadow", (-0.039, -0.0426, 0.074), (0.101, 0.0014, 0.105), 0.012, dark, 0.00025)
    speaker(grille)
    x = 0.054
    print_on("Foundry", logo, "Siar", (x, -0.0411, 0.121), 0.020, cream, 1.05)
    bezel("Tuning aperture", (x, -0.041, 0.097), (0.067, 0.004, 0.021), 0.0038, trim, 0.0007)
    bezel("Dial backdrop", (x, -0.043, 0.097), (0.064, 0.001, 0.018), 0.003, black)
    for i in range(41):
        u = x + (i - 20) * 0.00140
        h = 0.0042 if i % 8 == 0 else 0.00275 if i % 2 == 0 else 0.00165
        bezel("Scale", (u, -0.0436, 0.1017 - h / 2), (0.00022, 0.00012, h), 0.00006, ink, 0)
        if i % 8 == 0:
            print_on("MHz", face, str(88 + i // 2), (u, -0.0438, 0.0935), 0.00485, ink)
    indicator = bezel("Needle", (x, -0.0442, 0.097), (0.00078, 0.0006, 0.015), 0.00026, red, 0.0001)
    for f, dx in ((0, -0.021), (11, -0.021), (33, 0.006), (42, 0.005), (55, 0.013), (71, 0.013)):
        indicator.location.x = x + dx
        indicator.keyframe_insert("location", frame=f)
    for cx, r, label in ((0.035, 0.012, "VOL"), (0.072, 0.0165, "TUNE")):
        dial("Shadow", (cx, -0.042, 0.058), r + 0.0018, 0.003, dark)
        dial("Escutcheon", (cx, -0.043, 0.058), r + 0.0013, 0.0027, trim)
        knob = dial("Knurl", (cx, -0.049, 0.058), r, 0.011, trim, 0.000045, teeth=84)
        dial("Crown", (cx, -0.05455, 0.058), r - 0.00165, 0.0015, black, 0.0004)
        dial("Centre", (cx, -0.0554, 0.058), r - 0.0026, 0.0008, trim)
        tick = bezel("Notch", (0, -0.05596, 0), (0.0009, 0.00032, 0.0042), 0.00035, dark, 0.00008)
        pivot = bpy.data.objects.new(label, None)
        bpy.context.scene.collection.objects.link(pivot)
        pivot.location = (cx, 0, 0.058)
        tick.parent = pivot
        tick.location.z = r - 0.005
        keys = (
            ((0, -2), (4, -2), (10, -0.9))
            if label == "VOL"
            else ((0, -1.5), (11, -1.5), (33, 0.5), (42, 0.43), (55, 1.06))
        )
        for f, angle in keys:
            pivot.rotation_euler.y = angle
            pivot.keyframe_insert("rotation_euler", frame=f)
            knob.rotation_euler.y = angle
            knob.keyframe_insert("rotation_euler", frame=f)
        print_on("Control", face, label, (cx, -0.0411, 0.0325), 0.005, ink, 1.25)
    dial("Indicator rim", (0.028, -0.0416, 0.121), 0.0027, 0.002, trim)
    dial("Indicator", (0.028, -0.0427, 0.121), 0.0018, 0.001, warm)
    emission = warm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, value in ((0, 0), (5, 0), (7, 7), (10, 3)):
        emission.default_value = value
        emission.keyframe_insert("default_value", frame=f)
    print_on("Model", face, "F M     ·     0 1", (x, -0.0411, 0.0228), 0.0046, ink)
    for sy in (-1, 1):
        x = sy * 0.105
        rod("Pivot", (x, 0, 0.11), (x + sy * 0.004, 0, 0.11), 0.009, trim)
        rod("Bolt", (x + sy * 0.004, 0, 0.11), (x + sy * 0.0048, 0, 0.11), 0.003, black)
        for i in range(7):
            obj = bezel(
                "Air vent",
                (x + sy * 0.0001, 0.001, 0.04 + i * 0.0053),
                (0.033, 0.00065, 0.0025),
                0.0011,
                black,
                0.00015,
            )
            obj.rotation_euler.z = pi / 2
    for x in (-0.092, 0.092):
        for z in (0.018, 0.130):
            dial("Slotted brass screw", (x, -0.0412, z), 0.0017, 0.00085, trim, 0.00012)
            slot = bezel("Screw slot", (x, -0.0417, z), (0.00245, 0.0001, 0.00036), 0.00012, black, 0)
            slot.rotation_euler.y = x * 15 + z * 7
    rod("Aerial base", (-0.074, 0.022, 0.141), (-0.074, 0.022, 0.151), 0.006, trim)
    rod("Aerial", (-0.074, 0.022, 0.151), (0.063, 0.022, 0.151), 0.0028, trim)
    rod("Aerial stop", (0.063, 0.022, 0.151), (0.069, 0.022, 0.151), 0.0038, black)
    for x in (-0.074, 0.056):
        rod("Clip", (x, 0.022, 0.142), (x, 0.022, 0.150), 0.004, black)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.012, -0.042, 0.077))
    bpy.context.object.name = "Dial focus"
    return bpy.context.object
