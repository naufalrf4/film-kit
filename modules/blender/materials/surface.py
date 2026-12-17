"""Cycles materials for metre-scale sets. Shader RGB inputs are scene-linear."""

from pathlib import Path

import bpy


def _material(name):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    return mat, mat.node_tree, mat.node_tree.nodes.get("Principled BSDF")


def _noise(tree, position, scale, detail=4, *, stretch=None):
    if stretch:
        mapping = tree.nodes.new("ShaderNodeVectorMath")
        mapping.operation = "MULTIPLY"
        tree.links.new(position, mapping.inputs[0])
        mapping.inputs[1].default_value = stretch
        position = mapping.outputs[0]
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    tree.links.new(position, noise.inputs["Vector"])
    return noise.outputs["Fac"]


def _range(tree, value, lower, upper, start=0.28, stop=0.72):
    remap = tree.nodes.new("ShaderNodeMapRange")
    for slot, number in zip(("From Min", "From Max", "To Min", "To Max"), (start, stop, lower, upper)):
        remap.inputs[slot].default_value = number
    tree.links.new(value, remap.inputs["Value"])
    return remap.outputs["Result"]


def _mix(tree, factor, left, right):
    mix = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(factor, mix.inputs[0])
    for slot, value in zip((1, 2), (left, right)):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, mix.inputs[slot])
        else:
            mix.inputs[slot].default_value = (*value, 1)
    return mix.outputs[0]


def _bump(tree, value, depth, bsdf):
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = depth
    tree.links.new(value, bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def stone(name, color, *, scale=3, roughness=(0.15, 0.65), relief=0.002):
    """World-space pores and aggregate for static architecture."""
    low, high = roughness
    if not (0 <= low <= high <= 1 and scale > 0 and relief >= 0):
        raise ValueError("Invalid stone surface")
    mat, tree, bsdf = _material(name)
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    stain = _noise(tree, position, scale, detail=5)
    tree.links.new(_range(tree, stain, low, high), bsdf.inputs["Roughness"])
    tint = _mix(
        tree, _range(tree, stain, 0, 1), tuple(0.75 * c for c in color), tuple(1.14 * c for c in color)
    )
    tree.links.new(tint, bsdf.inputs["Base Color"])
    if relief:
        _bump(tree, _noise(tree, position, scale * 12, detail=3), relief, bsdf)
    return mat


def pbr(name, maps, *, scale=1, normal_strength=1, height_m=0.003, uv=False):
    """Packed maps in UV or box space. Use applied scale on rigid meshes."""
    accepted = {"Base Color", "Roughness", "Metallic", "Height", "Normal"}
    if not maps or set(maps) - accepted or scale <= 0 or height_m < 0 or normal_strength < 0:
        raise ValueError("Check PBR map roles, scale and nonnegative relief")
    if "Normal" in maps and "Height" in maps:
        raise ValueError("Choose one normal or height map")
    files = {key: Path(path).resolve(strict=True) for key, path in maps.items()}
    use_uv = uv or "Normal" in maps
    mat, tree, bsdf = _material(name)
    nodes, link = tree.nodes, tree.links.new
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale,) * 3
    coords = nodes.new("ShaderNodeTexCoord")
    link(coords.outputs["UV" if use_uv else "Object"], mapping.inputs["Vector"])
    for key, path in files.items():
        tex = nodes.new("ShaderNodeTexImage")
        tex.label = key
        tex.image = bpy.data.images.load(str(path))
        if key != "Base Color":
            tex.image.colorspace_settings.name = "Non-Color"
        tex.image.pack()
        if not use_uv:
            tex.projection = "BOX"
            tex.projection_blend = 0.2
        link(mapping.outputs["Vector"], tex.inputs["Vector"])
        if key == "Normal":
            normal = nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = normal_strength
            link(tex.outputs["Color"], normal.inputs["Color"])
            link(normal.outputs["Normal"], bsdf.inputs["Normal"])
        elif key == "Height":
            _bump(tree, tex.outputs["Color"], height_m, bsdf)
        else:
            link(tex.outputs["Color"], bsdf.inputs[key])
    return mat


def feather_alpha(obj, weights):
    """Multiply a textured card's existing alpha by one weight per rest vertex.

    Use an editable single-user copy. A weight of one retains the original cutout.
    The attribute follows skinning and subdivision instead of sliding in world space.
    """
    if obj.type != "MESH" or obj.mode != "OBJECT" or len(obj.material_slots) != 1:
        raise ValueError("Select one mesh card with a single material in Object Mode")
    mesh, mat = obj.data, obj.active_material
    if (
        not mat
        or any(item.library or item.override_library or item.is_evaluated for item in (obj, mesh, mat))
        or mesh.users != 1
        or mat.users != 1
    ):
        raise ValueError("Use an unshared local copy of the mesh and material")
    name = "Card coverage"
    if mesh.attributes.get(name):
        raise ValueError("Card already has a coverage field")
    values = list(weights)
    if (
        len(values) != len(mesh.vertices)
        or not values
        or any(type(v) not in (float, int) or not 0 <= v <= 1 for v in values)
    ):
        raise ValueError("Supply one coverage value in [0, 1] per rest vertex")
    tree = mat.node_tree
    output = tree and tree.get_output_node("CYCLES")
    surface = output and output.inputs["Surface"].links
    shader = surface and surface[0].from_node
    if not shader or shader.type != "BSDF_PRINCIPLED" or not shader.inputs["Alpha"].is_linked:
        raise ValueError("Expected a Principled surface with connected alpha")
    alpha = shader.inputs["Alpha"]
    source = alpha.links[0].from_socket
    field = mesh.attributes.new(name, "FLOAT", "POINT")
    field.data.foreach_set("value", values)
    attr = tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = field.name
    mix = tree.nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY"
    mix.label = name
    mix.location = shader.location.x - 190, shader.location.y - 310
    attr.location = mix.location.x - 210, mix.location.y - 160
    tree.links.new(source, mix.inputs[0])
    tree.links.new(attr.outputs["Fac"], mix.inputs[1])
    tree.links.new(mix.outputs[0], alpha)
    return field


def wet(mat, amount=0.6):
    """Vary the coating and darken damp asphalt. Apply once per static material."""
    if not 0 <= amount <= 1:
        raise ValueError("Surface wetness must lie in [0, 1]")
    if not amount:
        return mat
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF") if tree else None
    if not bsdf or tree.nodes.get("Wet patches"):
        raise ValueError("Expected an untreated Principled material")
    link = tree.links.new
    position = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    pooled = _noise(tree, position, 0.48, detail=5, stretch=(1.28, 0.72, 1))
    mask = _range(tree, pooled, amount * 0.36, 1, 0.61 - 0.33 * amount, 0.82 - 0.33 * amount)
    mask.node.name = "Wet patches"
    rough = bsdf.inputs["Roughness"]
    if rough.is_linked:
        dry = _range(tree, rough.links[0].from_socket, 0.28, 0.77, 0, 1)
    else:
        dry = tree.nodes.new("ShaderNodeValue").outputs[0]
        dry.default_value = rough.default_value
    blend = tree.nodes.new("ShaderNodeMix")
    blend.data_type = "FLOAT"
    link(mask, blend.inputs[0])
    link(dry, blend.inputs[2])
    blend.inputs[3].default_value = 0.085
    link(blend.outputs[0], rough)
    link(mask, bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat IOR"].default_value = 1.333
    bsdf.inputs["Coat Roughness"].default_value = 0.055
    base = bsdf.inputs["Base Color"]
    rgb = base.links[0].from_socket if base.is_linked else tuple(base.default_value[:3])
    stain = tree.nodes.new("ShaderNodeMixRGB")
    stain.blend_type = "MULTIPLY"
    link(mask, stain.inputs[0])
    if isinstance(rgb, bpy.types.NodeSocket):
        link(rgb, stain.inputs[1])
    else:
        stain.inputs[1].default_value = (*rgb, 1)
    stain.inputs[2].default_value = (0.36, 0.41, 0.48, 1)
    link(stain.outputs[0], base)
    return mat


def bronze(name, *, patina=0.3):
    """Object-space bronze for rigid sculpture with vertical rain streaks."""
    if not 0 <= patina <= 1:
        raise ValueError("Patina must lie in [0, 1]")
    mat, tree, bsdf = _material(name)
    point = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    weather = _noise(tree, point, 3.3, stretch=(1.55, 1.55, 0.44))
    oxidation = _range(tree, weather, 0, 1, 0.85 - 0.74 * patina, 1.03 - 0.74 * patina)
    color = _mix(tree, oxidation, (0.44, 0.245, 0.089), (0.039, 0.158, 0.119))
    tree.links.new(color, bsdf.inputs["Base Color"])
    tree.links.new(_range(tree, oxidation, 0.89, 0.07, 0, 1), bsdf.inputs["Metallic"])
    tree.links.new(_range(tree, oxidation, 0.31, 0.73, 0, 1), bsdf.inputs["Roughness"])
    _bump(tree, _noise(tree, point, 62, detail=2), 0.0009, bsdf)
    return mat


def painted(name, color, *, metal=0, roughness=0.39):
    """Satin exterior coating with uneven oxidation at a few centimetres."""
    if not 0 <= metal <= 1 or not 0 <= roughness <= 1:
        raise ValueError("Check metal fraction and roughness")
    mat, tree, bsdf = _material(name)
    point = tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    weather = _noise(tree, point, 5.1, stretch=(1, 1, 0.46))
    tint = _mix(
        tree,
        _range(tree, weather, 0, 1),
        tuple(0.77 * c for c in color),
        tuple(0.94 * c + 0.033 for c in color),
    )
    tree.links.new(tint, bsdf.inputs["Base Color"])
    sheen = _range(tree, weather, max(0, roughness - 0.098), min(1, roughness + 0.14))
    tree.links.new(sheen, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = 0.18
    _bump(tree, _noise(tree, point, 72, detail=2), 0.00045, bsdf)
    return mat


def wood(name, *, axis="Z", color=(0.23, 0.088, 0.032)):
    """Tight grain along a rigid timber's local axis. Dimensions in metres."""
    if axis not in ("X", "Y", "Z"):
        raise ValueError("Choose X, Y or Z for wood grain")
    mat, tree, bsdf = _material(name)
    point = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    direction = tuple(0.043 if a == axis else 1 for a in "XYZ")
    grain = _noise(tree, point, 33, stretch=direction)
    tint = _mix(
        tree,
        _range(tree, grain, 0, 1, 0.35, 0.64),
        tuple(0.32 * c for c in color),
        tuple(1.3 * c for c in color),
    )
    tree.links.new(tint, bsdf.inputs["Base Color"])
    tree.links.new(_range(tree, grain, 0.28, 0.52), bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.16
    _bump(tree, grain, 0.00082, bsdf)
    return mat


def roof_tiles(name, color=(0.089, 0.096, 0.105), *, width=0.267, course=0.34, relief=0.028):
    """Ribbed tile profile and courses. Assign scene.roof.tile_uv to the mesh."""
    import math

    if min(width, course) <= 0 or not 0 <= relief < min(width, course):
        raise ValueError("Invalid tile pitch or relief")
    mat, tree, bsdf = _material(name)
    nodes, link = tree.nodes, tree.links.new
    coords = nodes.new("ShaderNodeUVMap")
    coords.uv_map = "Roof metres"
    axis = nodes.new("ShaderNodeSeparateXYZ")
    link(coords.outputs["UV"], axis.inputs[0])
    angle = nodes.new("ShaderNodeMath")
    angle.operation = "MULTIPLY"
    link(axis.outputs["X"], angle.inputs[0])
    angle.inputs[1].default_value = math.tau / width
    rib = nodes.new("ShaderNodeMath")
    rib.operation = "COSINE"
    link(angle.outputs[0], rib.inputs[0])
    crest = _range(tree, rib.outputs[0], 0, 1, -0.23, 1)
    rows = nodes.new("ShaderNodeMath")
    rows.operation = "DIVIDE"
    link(axis.outputs["Y"], rows.inputs[0])
    rows.inputs[1].default_value = course
    saw = nodes.new("ShaderNodeMath")
    saw.operation = "FRACT"
    link(rows.outputs[0], saw.inputs[0])
    joint = _range(tree, saw.outputs[0], 0.045, 0.45, 0.93, 1)
    depth = nodes.new("ShaderNodeMath")
    depth.operation = "ADD"
    link(crest, depth.inputs[0])
    link(joint, depth.inputs[1])
    tiles = nodes.new("ShaderNodeTexBrick")
    tiles.offset = 0
    link(coords.outputs["UV"], tiles.inputs["Vector"])
    for slot, value in {
        "Scale": 1,
        "Brick Width": width,
        "Row Height": course,
        "Mortar Size": 0.005,
        "Mortar Smooth": 0.65,
    }.items():
        tiles.inputs[slot].default_value = value
    for slot, factor in (("Color1", 0.75), ("Color2", 1.26), ("Mortar", 0.38)):
        tiles.inputs[slot].default_value = (*(v * factor for v in color), 1)
    link(tiles.outputs["Color"], bsdf.inputs["Base Color"])
    weathering = _noise(tree, coords.outputs["UV"], 1.1)
    link(_range(tree, weathering, 0.29, 0.58), bsdf.inputs["Roughness"])
    _bump(tree, depth.outputs[0], relief, bsdf)
    return mat
