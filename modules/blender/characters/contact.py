"""Calibrated contact patches on the undecomposed deformation cage."""

from math import isfinite

from filmkit.articulation import CONTACT_PEAK, CONTACTS
from mathutils.bvhtree import BVHTree


class _Patch:
    def __init__(self, rig, mesh, name):
        if (
            mesh.type != "MESH"
            or name not in mesh.vertex_groups
            or not any(
                m.type == "ARMATURE" and m.object == rig and m.show_viewport and m.show_render
                for m in mesh.modifiers
            )
            or any(m.show_render != m.show_viewport and m.type != "MASK" for m in mesh.modifiers)
        ):
            raise ValueError("Select a vertex group on a mesh deformed by the speaking actor")
        group = mesh.vertex_groups[name].index
        vertices = {
            v.index for v in mesh.data.vertices if any(g.group == group and g.weight >= 0.5 for g in v.groups)
        }
        self.faces = {
            p.index: tuple(p.vertices) for p in mesh.data.polygons if vertices.issuperset(p.vertices)
        }
        if not self.faces:
            raise ValueError(f"{mesh.name} / {name} needs a complete polygon")
        self.mesh = mesh
        self.indices = sorted({i for face in self.faces.values() for i in face})
        local = {i: j for j, i in enumerate(self.indices)}
        self.polygons = [[local[i] for i in face] for face in self.faces.values()]

    def sample(self, graph, origin):
        mesh = self.mesh.evaluated_get(graph)
        data = mesh.data
        if (
            len(data.vertices) != len(self.mesh.data.vertices)
            or len(data.polygons) != len(self.mesh.data.polygons)
            or any(tuple(data.polygons[p].vertices) != face for p, face in self.faces.items())
        ):
            raise ValueError("Check contacts before topology-changing modifiers")
        matrix = mesh.matrix_world.copy()
        matrix.translation -= origin
        pts = [matrix @ data.vertices[i].co for i in self.indices]
        if not all(isfinite(n) for pt in pts for n in pt):
            raise ValueError("Nonfinite contact geometry")
        return pts, BVHTree.FromPolygons(pts, self.polygons)


def _nearest(points, tree):
    for point in points:
        distance = tree.find_nearest(point)[3]
        if distance is None or not isfinite(distance):
            raise ValueError("Degenerate contact patch")
        yield distance


class Contact:
    """Test intersections throughout the shot and a conservative distance at held targets."""

    def __init__(self, rig, a, group_a, b, group_b, *, channels=None, channel=None, limit_m=None):
        self.report = dict(patches=[[a.name, group_a], [b.name, group_b]])
        self.index = None
        if channels is not None:
            if channel not in CONTACTS or channel not in channels or not 0 < limit_m < float("inf"):
                raise ValueError("Choose a requested contact channel and a positive finite distance")
            self.index = channels.index(channel)
            self.report.update(channel=channel, max_m=limit_m, peaks=[])
        self.a = _Patch(rig, a, group_a)
        self.b = _Patch(rig, b, group_b)
        if a == b and set(self.a.indices).intersection(self.b.indices):
            raise ValueError("Choose disjoint contact patches")

    def measure(self, graph, frame, expected, unit):
        origin = self.a.mesh.evaluated_get(graph).matrix_world.translation
        pts_a, a = self.a.sample(graph, origin)
        pts_b, b = self.b.sample(graph, origin)
        crosses = a.overlap(b)
        if self.index is None:
            return "surface_intersection" if crosses else None
        if expected is not None and expected[self.index] >= CONTACT_PEAK:
            # Vertex to surface gives an upper bound. An edge pair may get even closer.
            gap = 0.0 if crosses else min(min(_nearest(pts_a, b)), min(_nearest(pts_b, a))) * unit
            self.report["peaks"].append(dict(frame=frame, upper_bound_m=gap))
            if gap > self.report["max_m"]:
                return "contact_gap"
        if crosses:
            return "contact_intersection"
