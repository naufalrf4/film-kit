"""Adapt the owner's existing MakeHuman assets to the location test."""

from shots.delivery.actors import Actor
from shots.delivery.handfit import restore

from modules.blender.characters.human import seat_driver, walk


def walker(cache, x, y, phase, female, color, fps, stop):
    actor = Actor(
        cache,
        "Pedestrian",
        female=female,
        shirt="shirt" if female else "jacket",
        color=color,
        hair="ponytail01" if female else "short04",
        detail=False,
    )
    return walk(
        actor,
        (x, y),
        1 if female else -1,
        phase,
        fps,
        stop,
        ground=0.151,
        speed=1.16 if female else 1.27,
        cadence=1.02 if female else 1.09,
    )


def driver(cache, body, female):
    actor = Actor(
        cache,
        "Driver",
        female=female,
        hair="ponytail01" if female else "short04",
        shirt="tshirt",
        color=(0.15, 0.19, 0.23) if female else (0.29, 0.16, 0.08),
        detail=False,
    )
    restore(cache, actor)
    return seat_driver(actor, body, glance=[(0, -0.09), (47, -0.05)])
