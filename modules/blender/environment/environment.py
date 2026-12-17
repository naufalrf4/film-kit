"""Exterior lighting with a single sun and optional packed HDRI."""

import math
from pathlib import Path

import bpy


def exterior(elevation=15, azimuth=110, energy=3, sky_strength=0.35, hdri=None):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Exterior")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nodes = world.node_tree.nodes
    bg = nodes.get("Background")
    bg.inputs["Strength"].default_value = sky_strength
    if hdri:
        sky = nodes.new("ShaderNodeTexEnvironment")
        sky.image = bpy.data.images.load(str(Path(hdri).resolve()))
        sky.image.pack()
    else:
        sky = nodes.new("ShaderNodeTexSky")
        sky.sun_disc = False
        sky.sun_elevation = math.radians(elevation)
        sky.sun_rotation = math.radians(-azimuth)
    world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
    light = bpy.data.lights.new("Key", "SUN")
    light.energy = energy
    light.angle = math.radians(0.53)
    obj = bpy.data.objects.new("Sun", light)
    scene.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(90 - elevation), 0, math.radians(180 - azimuth))
    return obj


def haze(center, size, density=0.001, anisotropy=0.28):
    """Bound the scattering volume to the shot. Density is inverse metres."""
    if min(size) <= 0 or density <= 0 or not -1 < anisotropy < 1:
        raise ValueError("Invalid scattering parameters")
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    volume = bpy.context.object
    volume.name = "Aerial perspective"
    volume.scale = size
    volume.display_type = "WIRE"
    mat = bpy.data.materials.new("Haze")
    if mat.node_tree is None:
        mat.use_nodes = True
    graph = mat.node_tree
    graph.nodes.clear()
    scatter = graph.nodes.new("ShaderNodeVolumeScatter")
    scatter.inputs["Density"].default_value = density
    scatter.inputs["Anisotropy"].default_value = anisotropy
    output = graph.nodes.new("ShaderNodeOutputMaterial")
    graph.links.new(scatter.outputs[0], output.inputs["Volume"])
    volume.data.materials.append(mat)
    return volume


def dusk(*, hdri=None, rotation=0, strength=0.8, cloud_cover=0.46):
    """Twilight gradient with angular cloud variation and a separate HDR reflection plate."""
    from modules.blender.materials.surface import _mix, _noise, _range

    if strength < 0 or not 0 <= cloud_cover <= 1:
        raise ValueError("Invalid strength or cloud fraction")
    world = bpy.data.worlds.new("Twilight")
    bpy.context.scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    tree = world.node_tree
    nodes, link = tree.nodes, tree.links.new
    direction = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    split = nodes.new("ShaderNodeSeparateXYZ")
    link(direction, split.inputs[0])
    # A dark ground hemisphere prevents an orange cast underneath the set.
    gradient = nodes.new("ShaderNodeValToRGB")
    gradient.color_ramp.interpolation = "EASE"
    offset = _range(tree, split.outputs["Z"], 0, 1, -0.08, 0.64)
    link(offset, gradient.inputs[0])
    stops = gradient.color_ramp.elements
    stops[0].color = (0.045, 0.061, 0.082, 1)
    stops[1].color = (0.013, 0.048, 0.143, 1)
    stops.new(0.128).color = (1.56, 0.59, 0.30, 1)
    stops.new(0.262).color = (0.39, 0.27, 0.34, 1)
    stops.new(0.46).color = (0.090, 0.157, 0.33, 1)
    color = gradient.outputs["Color"]
    if cloud_cover:
        clouds = _noise(tree, direction, 5.4, detail=7, stretch=(1, 0.61, 4.8))
        mask = _range(
            tree,
            clouds,
            0,
            min(0.74, cloud_cover * 1.3),
            0.65 - cloud_cover * 0.31,
            0.86 - cloud_cover * 0.31,
        )
        shadow = _mix(
            tree, _range(tree, offset, 0, 1, 0.16, 0.53), (0.47, 0.235, 0.24), (0.021, 0.064, 0.138)
        )
        color = _mix(tree, mask, color, shadow)
    if hdri is not None:
        environment = nodes.new("ShaderNodeTexEnvironment")
        environment.image = bpy.data.images.load(str(Path(hdri).resolve(strict=True)))
        environment.image.pack()
        mapping = nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value.z = rotation
        link(direction, mapping.inputs["Vector"])
        link(mapping.outputs[0], environment.inputs["Vector"])
        # Keep HDR highlights for reflections and hide the photographic skyline.
        reflect = nodes.new("ShaderNodeMixRGB")
        reflect.blend_type = "ADD"
        reflect.inputs[0].default_value = 0.20
        reflect.inputs[1].default_value = (0.043, 0.089, 0.18, 1)
        link(environment.outputs[0], reflect.inputs[2])
        camera = nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"]
        color = _mix(tree, camera, reflect.outputs[0], color)
    bg = nodes.get("Background")
    bg.inputs["Strength"].default_value = strength
    link(color, bg.inputs["Color"])
    return world


def cloud_bank(center, size, *, density=0.022, cover=0.48, scale=48):
    """Bounded 3D cloud bank. Centre and dimensions are world-space metres."""
    from modules.blender.materials.surface import _noise, _range

    if min(size) <= 0 or density <= 0 or not 0 < cover <= 1 or scale <= 0:
        raise ValueError("Invalid cloud dimensions, density, coverage or scale")
    obj = haze(center, size, density, anisotropy=0.39)
    obj.name = "Cloud bank"
    tree = obj.data.materials[0].node_tree
    nodes, link = tree.nodes, tree.links.new
    scatter = next(node for node in nodes if node.type == "VOLUME_SCATTER")
    scatter.inputs["Color"].default_value = (0.93, 0.96, 1, 1)
    noise = _noise(
        tree,
        nodes.new("ShaderNodeNewGeometry").outputs["Position"],
        1 / scale,
        detail=5,
        stretch=(1, 1, 1.63),
    )
    mask = _range(tree, noise, 0, density, 0.66 - 0.32 * cover, 0.87 - 0.32 * cover)
    # Fall off at all six box faces. Generated coordinates run from zero to one.
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    link(nodes.new("ShaderNodeTexCoord").outputs["Generated"], distance.inputs[0])
    distance.inputs[1].default_value = (0.5, 0.5, 0.5)
    boundary = _range(tree, distance.outputs["Value"], 1, 0, 0.26, 0.5)
    product = nodes.new("ShaderNodeMath")
    product.operation = "MULTIPLY"
    link(mask, product.inputs[0])
    link(boundary, product.inputs[1])
    link(product.outputs[0], scatter.inputs["Density"])
    return obj


def golden_hour(elevation=13, azimuth=39, energy=6.5, fill=0.5, cloud_cover=0.54, softness=1.1):
    """Warm low key in degrees clockwise from +Y, with a ray-aligned disc and cool fill."""
    from modules.blender.materials.surface import _mix, _noise, _range

    if not (
        0 < elevation < 90
        and 0 < softness < 10
        and 0 <= cloud_cover <= 1
        and min(energy, fill) >= 0
        and math.isfinite(azimuth)
    ):
        raise ValueError("Check sun direction, angular diameter, power and cloud coverage")
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Late afternoon")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    tree = world.node_tree
    nodes, link = tree.nodes, tree.links.new
    sun_data = bpy.data.lights.new("Late sun", "SUN")
    sun_data.energy, sun_data.angle = energy, math.radians(softness)
    sun_data.color = (1, 0.512, 0.213)
    sun = bpy.data.objects.new("Late sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(90 - elevation), 0, math.radians(180 - azimuth))
    direction = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    height = nodes.new("ShaderNodeSeparateXYZ")
    link(direction, height.inputs[0])
    up = height.outputs["Z"]
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    link(direction, distance.inputs[0])
    # A sun emits down local -Z. Its visible disc is on the opposite ray.
    distance.inputs[1].default_value = sun.rotation_euler.to_matrix().col[2]
    chord = distance.outputs["Value"]

    def add(color, tint, factor):
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "ADD"
        link(color, mix.inputs[1])
        if isinstance(tint, bpy.types.NodeSocket):
            link(tint, mix.inputs[2])
        else:
            mix.inputs[2].default_value = (*tint, 1)
        link(factor, mix.inputs[0])
        return mix.outputs[0]

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    stops = ramp.color_ramp.elements
    stops[0].color = (2.6, 1.01, 0.29, 1)
    stops[1].color = (0.022, 0.116, 0.32, 1)
    stops.new(0.24).color = (0.95, 0.47, 0.22, 1)
    stops.new(0.45).color = (0.31, 0.28, 0.33, 1)
    stops.new(0.78).color = (0.073, 0.178, 0.366, 1)
    link(_range(tree, up, 0, 1, 0.02, 0.74), ramp.inputs[0])
    color = ramp.outputs["Color"]
    if cloud_cover:
        noise = _noise(tree, direction, 5.35, detail=6, stretch=(1, 0.72, 4.1))
        threshold = 0.685 - 0.29 * cloud_cover
        mask = _range(tree, noise, 0, 0.90, threshold - 0.04, threshold + 0.081)
        haze_tint = _mix(tree, _range(tree, up, 0, 1, 0.13, 0.56), (0.53, 0.196, 0.105), (0.058, 0.091, 0.18))
        inner = _range(tree, noise, 0, 1, threshold - 0.023, threshold + 0.077)
        fringe = _mix(tree, _range(tree, up, 0, 1, 0.13, 0.65), (2.56, 1.35, 0.61), (0.26, 0.264, 0.36))
        color = _mix(tree, mask, color, _mix(tree, inner, fringe, haze_tint))
    color = add(color, (1.2, 0.37, 0.062), _range(tree, chord, 1, 0, 0, 0.37))
    color = add(color, (2.4, 0.78, 0.129), _range(tree, chord, 1, 0, 0, 0.128))
    color = add(color, (4.4, 2.02, 0.49), _range(tree, chord, 1, 0, 0, 0.041))
    path = nodes.new("ShaderNodeLightPath").outputs
    sky_fill = _mix(
        tree,
        _range(tree, up, 0, 1, -0.22, 0.68),
        tuple(fill * c for c in (0.29, 0.29, 0.32)),
        tuple(fill * c for c in (0.55, 0.77, 1.12)),
    )
    visible = _mix(tree, path["Is Glossy Ray"], sky_fill, color)
    r = 2 * math.sin(sun_data.angle / 4)
    disc = _range(tree, chord, 1, 0, 0.92 * r, 1.08 * r)
    direct = add(color, (92, 60, 24), disc)
    background = nodes.get("Background")
    background.inputs["Strength"].default_value = 1
    link(_mix(tree, path["Is Camera Ray"], visible, direct), background.inputs["Color"])
    return sun
