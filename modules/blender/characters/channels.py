"""Inspect existing animation before assigning ownership of a channel."""


def animated(data, paths):
    animation = data.animation_data
    if not animation:
        return False
    if animation.nla_tracks or any(c.data_path in paths for c in animation.drivers):
        return True
    if not animation.action:
        return False
    return any(
        c.data_path in paths
        for layer in animation.action.layers
        for strip in layer.strips
        for bag in strip.channelbags
        for c in bag.fcurves
    )


def intervals(substeps):
    """Shared offsets inside a frame interval. Endpoints belong to the next frame."""
    if type(substeps) is not int or not 1 <= substeps <= 16:
        raise ValueError("Set 1–16 time samples per frame interval")
    return tuple(i / substeps for i in range(1, substeps))
