"""Follow the active Cycles output. Unconnected textures do not count as surfacing."""

import re

DATA = {"Roughness", "Metallic", "Height", "Normal", "Coat Normal", "Displacement", "Anisotropic"}
MAPS = {"TEX_IMAGE", "TEX_ENVIRONMENT"}
PROCEDURAL = {
    "TEX_BRICK",
    "TEX_CHECKER",
    "TEX_GABOR",
    "TEX_GRADIENT",
    "TEX_MAGIC",
    "TEX_NOISE",
    "TEX_SKY",
    "TEX_VORONOI",
    "TEX_WAVE",
    "TEX_WHITE_NOISE",
    "TEX_IES",
    "TEX_POINTDENSITY",
}


def _source(inputs, identifier):
    return next((s for s in inputs if s.identifier == identifier), None)


def _graph(root):
    """Follow only the group output in use, passing group inputs back to their caller."""
    pending = [
        (socket, (), socket.name if socket.name in DATA else "") for socket in root.inputs if socket.is_linked
    ]
    seen = set()
    while pending:
        socket, parents, data = pending.pop()
        if not socket or not socket.enabled:
            continue
        for edge in socket.links:
            if not edge.is_valid or edge.is_muted:
                continue
            n, output = edge.from_node, edge.from_socket
            state = (output.as_pointer(), tuple(g.as_pointer() for g in parents), data)
            if state in seen:
                continue
            seen.add(state)
            if n.mute:
                pending.extend(
                    (link.from_socket, parents, data) for link in n.internal_links if link.to_socket == output
                )
                continue
            if n.type == "GROUP_INPUT" and parents:
                pending.append((_source(parents[-1].inputs, output.identifier), parents[:-1], data))
                continue
            if n.type == "GROUP":
                group = n.node_tree
                active = (
                    next(
                        (
                            node
                            for node in group.nodes
                            if node.type == "GROUP_OUTPUT" and node.is_active_output
                        ),
                        None,
                    )
                    if group
                    else None
                )
                if not active:
                    yield n, output, data
                    continue
                pending.append((_source(active.inputs, output.identifier), parents + (n,), data))
                continue
            yield n, output, data
            for slot in n.inputs:
                if slot.is_linked:
                    use_data = slot.name if slot.name in DATA else data
                    if slot.name in ("Vector", "Scale", "Strength"):
                        use_data = ""
                    pending.append((slot, parents, use_data))


def inspect(owner, *, world=False):
    """Return graph facts, separately for file integrity and the look review."""
    facts = dict(technical=[], visual=[], uv=[], images={}, patterns=[], world_space=False)
    if not owner:
        facts["technical"].append("missing_world" if world else "missing_material")
        return facts
    tree = owner.node_tree
    root = tree.get_output_node("CYCLES") if tree else None
    if not root or not any(root.inputs[k].is_linked for k in ("Surface", "Volume")):
        facts["technical"].append("disconnected_output")
        return facts
    is_volume = root.inputs["Volume"].is_linked and not root.inputs["Surface"].is_linked
    uv, shaders, patterns = set(), set(), set()
    color_usage = {}
    response = []
    for node, out, data in _graph(root):
        kind = node.type
        if kind == "GROUP":
            facts["technical"].append("broken_node_group")
        if out.type == "SHADER":
            shaders.add(kind)
        if kind == "BSDF_PRINCIPLED" and not data:
            fields = {}
            for label in (
                "Roughness",
                "Metallic",
                "IOR",
                "Coat Weight",
                "Subsurface Weight",
                "Transmission Weight",
                "Normal",
            ):
                slot = node.inputs.get(label)
                if slot is not None and (label != "Normal" or slot.is_linked):
                    fields[label] = "linked" if slot.is_linked else round(slot.default_value, 5)
            response.append(fields)
        if kind == "TEX_COORD" and out.name == "UV":
            uv.add("")
        if kind == "UVMAP" or (kind == "NORMAL_MAP" and node.space == "TANGENT"):
            uv.add(node.uv_map)
        if kind == "NEW_GEOMETRY" and out.name == "Position":
            facts["world_space"] = True
        if kind in PROCEDURAL or kind in {"VERTEX_COLOR", "ATTRIBUTE"}:
            patterns.add(kind)
        if kind not in MAPS:
            continue
        image = node.image
        if not image:
            facts["technical"].append("missing_image")
            continue
        if kind == "TEX_IMAGE" and not node.inputs["Vector"].is_linked:
            uv.add("")
        if image.source not in ("GENERATED", "VIEWER") and not image.packed_files:
            facts["technical"].append(f"external_image:{image.name}")
        if image.source in ("MOVIE", "SEQUENCE", "VIEWER"):
            facts["technical"].append(f"unbaked_image:{image.name}")
        if min(image.size) < 1:
            facts["technical"].append(f"unreadable_image:{image.name}")
        if out.name != "Alpha" and not image.colorspace_settings.is_data:
            color_usage.setdefault(image.name, set()).add(data)
        facts["images"][image.name] = list(image.size)
    for name, uses in color_usage.items():
        # Some card-based hair derives bump from the same linearised colour as albedo.
        if uses == {"", "Height"}:
            facts["visual"].append(f"color_derived_bump:{name}")
        elif uses - {""}:
            facts["technical"].append(f"data_map_color_transform:{name}")
    facts["response"] = response
    facts["shaders"] = sorted(shaders)
    facts["uv"] = sorted(uv)
    facts["patterns"] = sorted(patterns)
    if not shaders:
        facts["technical"].append("no_active_shader")
    if re.search(r"(?:^|[ _.\-])(placeholder|temp|clay|dummy|test)(?:$|[ _.\-])", owner.name, re.I):
        facts["visual"].append("placeholder_name")
    if not is_volume and not facts["images"] and not patterns:
        reason = owner.get("filmkit_texture_exception")
        if isinstance(reason, str) and reason.strip():
            facts["exception"] = reason.strip()
        else:
            facts["visual"].append("flat_world" if world else "no_surface_texture")
    facts["technical"] = sorted(set(facts["technical"]))
    return facts
