"""Small urban pools and arching jets. Designed for middle distance, not macro spray."""

import math
import random

import bpy
from mathutils import Vector

from modules.blender.architecture.city import mesh
from modules.blender.materials.surface import _bump, _material, _range


def _flow(tree, fps, scale, speed):
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    point = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    tree.links.new(point, noise.inputs["Vector"])
    scene = bpy.context.scene
    time = noise.inputs["W"]
    for frame in (scene.frame_start, scene.frame_end + 1):
        time.default_value = speed * (frame - scene.frame_start) / fps
        time.keyframe_insert("default_value", frame=frame)
    return noise.outputs["Fac"]


def ripples(name, *, fps=24, amplitude=0.009):
    """Shallow pool liner and reflective surface with slowly changing micro-normals."""
    if fps <= 0 or amplitude < 0:
        raise ValueError("Expected a positive frame rate and nonnegative wave height")
    mat, tree, bsdf = _material(name)
    bsdf.inputs["Base Color"].default_value = (0.008, 0.061, 0.087, 1)
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Coat Weight"].default_value = 0.76
    bsdf.inputs["Coat IOR"].default_value = 1.333
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    rippling = _flow(tree, fps, 3.8, 0.49)
    tree.links.new(_range(tree, rippling, 0.042, 0.174), bsdf.inputs["Roughness"])
    _bump(tree, rippling, amplitude, bsdf)
    tree.links.new(bsdf.inputs["Normal"].links[0].from_socket, bsdf.inputs["Coat Normal"])
    return mat


def _spray(name, fps, intensity):
    mat, tree, bsdf = _material(name)
    bsdf.inputs["Base Color"].default_value = (0.36, 0.64, 0.78, 1)
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.47
    bsdf.inputs["Roughness"].default_value = 0.21
    bsdf.inputs["Emission Color"].default_value = (0.19, 0.55, 0.86, 1)
    flowing = _flow(tree, fps, 13, 2.1)
    tree.links.new(_range(tree, flowing, 0.05 * intensity, intensity), bsdf.inputs["Emission Strength"])
    _bump(tree, flowing, 0.003, bsdf)
    return mat


def _droplets(rows, material, fps):
    """Render native Cycles spheres, with ballistic paths evaluated in geometry nodes."""
    cloud = bpy.data.pointclouds.new("Spray")
    cloud.resize(len(rows))
    cloud.materials.append(material)
    columns = list(zip(*rows))
    for name, values in zip(("position", "travel", "peak", "phase", "frequency", "radius"), columns):
        vector = name in ("position", "travel")
        attr = cloud.attributes.get(name) or cloud.attributes.new(
            name, "FLOAT_VECTOR" if vector else "FLOAT", "POINT"
        )
        if vector:
            attr.data.foreach_set("vector", [v for point in values for v in point])
        else:
            attr.data.foreach_set("value", values)
    spray = bpy.data.objects.new("Ballistic spray", cloud)
    bpy.context.scene.collection.objects.link(spray)
    # A looping particle would streak backwards across the pool at frame wrap.
    spray.cycles.use_motion_blur = False
    modifier = spray.modifiers.new("Trajectory", "NODES")
    graph = bpy.data.node_groups.new("Water under gravity", "GeometryNodeTree")
    modifier.node_group = graph
    for direction in ("INPUT", "OUTPUT"):
        graph.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    nodes, link = graph.nodes, graph.links.new

    def field(name, data_type="FLOAT"):
        attribute = nodes.new("GeometryNodeInputNamedAttribute")
        attribute.data_type = data_type
        attribute.inputs["Name"].default_value = name
        return attribute.outputs["Attribute"]

    def math_node(op, source, value=None):
        op_node = nodes.new("ShaderNodeMath")
        op_node.operation = op
        link(source, op_node.inputs[0])
        if isinstance(value, bpy.types.NodeSocket):
            link(value, op_node.inputs[1])
        elif value is not None:
            op_node.inputs[1].default_value = value
        return op_node.outputs[0]

    time = nodes.new("GeometryNodeInputSceneTime").outputs["Frame"]
    seconds = math_node("DIVIDE", time, fps)
    elapsed = math_node("MULTIPLY", seconds, field("frequency"))
    t = math_node("FRACT", math_node("ADD", elapsed, field("phase")))
    height = math_node("SUBTRACT", t, math_node("MULTIPLY", t, t))
    rise = nodes.new("ShaderNodeCombineXYZ")
    link(math_node("MULTIPLY", height, field("peak")), rise.inputs["Z"])
    travel = nodes.new("ShaderNodeVectorMath")
    travel.operation = "SCALE"
    link(field("travel", "FLOAT_VECTOR"), travel.inputs[0])
    link(t, travel.inputs["Scale"])
    offset = nodes.new("ShaderNodeVectorMath")
    offset.operation = "ADD"
    link(travel.outputs[0], offset.inputs[0])
    link(rise.outputs[0], offset.inputs[1])
    move = nodes.new("GeometryNodeSetPosition")
    link(nodes.new("NodeGroupInput").outputs["Geometry"], move.inputs["Geometry"])
    link(offset.outputs[0], move.inputs["Offset"])
    link(move.outputs["Geometry"], nodes.new("NodeGroupOutput").inputs["Geometry"])
    return spray


def fountain(center, *, radius=16, z=0.4, count=66, fps=24, seed=53, light=1):
    """Build a ring of ballistic streams, breakup spray and impact foam above z."""
    if radius <= 0 or fps <= 0 or light < 0 or not isinstance(count, int) or count <= 0:
        raise ValueError("Check fountain radius, count, fps and lighting")
    if not all(math.isfinite(v) for v in (*center, z, radius, fps, light)):
        raise ValueError("Nonfinite fountain parameter")
    rng = random.Random(seed)
    verts, faces, drops = [], [], []

    def droplet(start, travel, height, size):
        duration = math.sqrt(8 * height / 9.81)
        drops.append((start, travel, 4 * height, rng.random(), 1 / duration, size))

    for index in range(count):
        a = math.tau * index / count
        radial = Vector((math.cos(a), math.sin(a), 0))
        across = Vector((-math.sin(a), math.cos(a), 0))
        origin = Vector((*center, z)) + radial * radius
        peak = (1.35 + 0.55 * math.cos(6 * a)) * rng.uniform(0.91, 1.08)
        span = rng.uniform(3.5, 4.7)

        def position(t):
            return origin + radial * (span * t) + Vector((0, 0, 4 * peak * t * (1 - t)))

        # The coherent core breaks up near the apex. No continuous tube at impact.
        start = len(verts)
        for ring in range(24):
            t = 0.58 * ring / 23
            point = position(t)
            tangent = radial * span + Vector((0, 0, 4 * peak * (1 - 2 * t)))
            normal = tangent.cross(across).normalized()
            thickness = (0.037 - 0.052 * t) * rng.uniform(0.93, 1.1)
            for k in range(5):
                angle = k * math.tau / 5
                verts.append(point + thickness * (math.cos(angle) * across + math.sin(angle) * normal))
            if ring:
                for k in range(5):
                    i = start + 5 * (ring - 1)
                    faces.append((i + k, i + (k + 1) % 5, i + (k + 1) % 5 + 5, i + k + 5))
        for _ in range(510):
            scatter = rng.uniform(0.026, 0.24)
            drift = radial * rng.gauss(span, scatter) + across * rng.gauss(0, scatter)
            droplet(origin, drift, peak * rng.uniform(0.94, 1.06), rng.uniform(0.006, 0.021))
        impact = position(1)
        for _ in range(210):
            root = impact + radial * rng.gauss(0, 0.20) + across * rng.gauss(0, 0.14)
            drift = radial * rng.gauss(0.08, 0.13) + across * rng.gauss(0, 0.16)
            droplet(root, drift, rng.uniform(0.032, 0.25), rng.uniform(0.009, 0.026))
    body = mesh("Fountain", verts, faces, _spray("Jet", fps, 0.61 * light))
    body.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    _droplets(drops, _spray("Aerated spray", fps, 1.31 * light), fps)
    # A pressure pulse lifts the crest without moving the fixed nozzle and pool.
    body.shape_key_add(name="Basis")
    wave = body.shape_key_add(name="Pressure")
    for p in wave.data:
        if p.co.z < z + 0.045:
            continue
        phi = math.atan2(p.co.y - center[1], p.co.x - center[0])
        p.co.z += 0.087 * (p.co.z - z) * math.cos(3 * phi)
    scene = bpy.context.scene
    interval = max(1, round(fps * 0.31))
    for i, frame in enumerate(range(scene.frame_start, scene.frame_end + interval + 1, interval)):
        wave.value = i % 2
        wave.keyframe_insert("value", frame=frame)
    return body
