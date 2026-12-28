import math

from modules.blender.architecture.city import mesh
from modules.blender.architecture.facade import finish


def markings(center):
    verts, faces = [], []
    for radius in (43.65, 46.95, 50.5):
        for i in range(90):
            angle = i * math.tau / 90
            base = len(verts)
            for r, t in (
                (radius - 0.07, angle),
                (radius + 0.07, angle),
                (radius + 0.07, angle + 0.034),
                (radius - 0.07, angle + 0.034),
            ):
                verts.append((center[0] + r * math.cos(t), center[1] + r * math.sin(t), 0.004))
            faces.append(tuple(range(base, base + 4)))
    mesh("Lane paint", verts, faces, finish("Paint", (0.56, 0.55, 0.48)))
