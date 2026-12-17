"""Sample an orthogonal height grid in metres, south row first."""

import math

from modules.blender.architecture.city import mesh


def relief(rows, spacing, origin, material):
    width = len(rows[0]) if rows else 0
    if width < 2 or len(rows) < 2 or spacing <= 0:
        raise ValueError("A terrain needs at least two rows and columns")
    vertices, faces = [], []
    for y, row in enumerate(rows):
        if len(row) != width or not all(math.isfinite(z) for z in row):
            raise ValueError("Fill missing elevation samples before meshing")
        for x, z in enumerate(row):
            vertices.append((origin[0] + x * spacing, origin[1] + y * spacing, z))
            if x and y:
                i = y * width + x
                faces.append((i - width - 1, i - width, i, i - 1))
    surface = mesh("Relief", vertices, faces, material)
    for face in surface.data.polygons:
        face.use_smooth = True
    return surface
