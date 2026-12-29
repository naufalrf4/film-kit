"""Run under Blender, inside a temporary generated project."""

import sys
from pathlib import Path

import bpy

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / ".filmkit")]
from modules.blender.architecture.city import district
from modules.blender.crowds.cast import place
from modules.blender.environment.environment import exterior
from modules.blender.materials.surface import pbr

sample = bpy.data.images.new("test", 8, 8)
sample.filepath_raw = str(Path("map.png").resolve())
sample.file_format = "PNG"
sample.save()
stone = pbr("Wall", {"Base Color": "map.png", "Normal": "map.png"})
tile = pbr("Road", {"Roughness": "map.png", "Height": "map.png"})
for mat in (stone, tile):
    assert all(n.image.packed_file for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
city, road = district(
    dict(
        buildings=[dict(ring=[[0, 0], [2, 0], [2, 2], [0, 2]], height=4)],
        paths=[dict(points=[[5, 0], [5, 8]], width=2)],
    ),
    stone,
    tile,
)
assert len(city.data.polygons) == 6 and len(road.data.vertices) == 4
exterior()
coll = bpy.data.collections.new("Prop")
coll.objects.link(city)
obj = place(coll, [(0, 0, 0, 0, 0), (10, 10, 0, 0, 0)])
bpy.context.scene.frame_set(2)
assert abs(obj.location.x - 2) < 0.001
from modules.blender.crowds.cast import crowd
from modules.blender.environment.environment import haze
from modules.blender.environment.terrain import relief

assert len(relief([[1, 2], [3, 4]], 5, (0, 0), tile).data.polygons) == 1
assert haze((0, 0, 5), (10, 10, 10)).display_type == "WIRE"
assert len(crowd([coll], (0, 0, 0), (0, 12, 0), first=0, stop=24, fps=24)) == 4
