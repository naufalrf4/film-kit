"""Blender vehicle baking. Local +Y is forward, +X right, all distances in metres."""

import json
from math import asin, atan2, cos, hypot, isfinite, pi, sin, sqrt, tau
from random import Random

from filmkit.motion import Body, collisions, wheel_error


def lane(radius, speed, count, seed, *, length=4.6, gap=2.0):
    if (
        type(count) is not int
        or count < 1
        or min(radius, speed, length) <= 0
        or gap < 0
        or not all(map(isfinite, (radius, speed, length, gap)))
        or radius * tau / count < length + gap
    ):
        raise ValueError("Insufficient headway for this lane")
    rng = Random(seed)
    step = tau / count
    slack = step - (length + gap) / radius
    phase = rng.random() * step
    return [phase + i * step + rng.uniform(-0.45, 0.45) * slack for i in range(count)]


def pose(center, radius, speed, phase, seconds):
    angle = phase - speed * seconds / radius
    x = center[0] + radius * cos(angle)
    y = center[1] + radius * sin(angle)
    return x, y, angle + pi


def _axles(wheels):
    if not wheels:
        raise ValueError("Pass wheel objects with origins at their hubs")
    ys = [w.location.y for w in wheels]
    if max(ys) - min(ys) < 0.1:
        raise ValueError("Expected front and rear axles")
    return min(ys), max(ys)


def _bake(car, wheels, motion, tire, lamps=(), body=None):
    if not isfinite(tire) or tire <= 0 or any(w.parent != car for w in wheels):
        raise ValueError("Use positive tire radius and wheels parented to the vehicle")
    if body is not None and (body.parent != car or body in wheels):
        raise ValueError("Suspension requires a child chassis separate from wheels")
    rear, _ = _axles(wheels)
    car["filmkit_vehicle"] = json.dumps({"wheels": [w.name for w in wheels], "tire": tire})
    power = [(lamp.data, lamp.data.energy) for lamp in lamps]
    previous = {}
    rolls = {w.name: w.rotation_euler.x for w in wheels}
    for frame, x, y, yaw, curve, speed, acceleration in motion:
        car.location.xy = x, y
        car.rotation_euler.z = yaw
        car.keyframe_insert("location", frame=frame)
        car.keyframe_insert("rotation_euler", frame=frame)
        c, s = cos(yaw), sin(yaw)
        for wheel in wheels:
            dx, dy = wheel.location.xy
            hub = x + c * dx - s * dy, y + s * dx + c * dy
            if wheel.name in previous:
                a, b = previous[wheel.name]
                rolls[wheel.name] -= hypot(hub[0] - a, hub[1] - b) / tire
            previous[wheel.name] = hub
            wheel.rotation_euler.x = rolls[wheel.name]
            wheel.rotation_euler.z = atan2((dy - rear) * curve, 1 + dx * curve)
            wheel.keyframe_insert("rotation_euler", frame=frame)
        for light, watts in power:
            light.energy = watts if speed < 0.1 or acceleration < -0.45 else watts * 0.16
            light.keyframe_insert("energy", frame=frame)
        if body is not None:
            body.rotation_euler.x = max(-0.035, min(0.035, 0.008 * acceleration))
            body.rotation_euler.y = max(-0.035, min(0.035, 0.005 * speed * speed * curve))
            body.keyframe_insert("rotation_euler", frame=frame)


def animate(
    car,
    wheels,
    center,
    radius,
    speed,
    phase,
    first,
    stop,
    fps,
    tire=0.318,
    *,
    variation=0.0,
    lamps=(),
    body=None,
):
    """Clockwise roundabout. A common speed wave preserves headway in each lane."""
    if not (first < stop and fps > 0 and speed > 0 and 0 <= variation <= 0.25) or not all(
        map(isfinite, (*center, radius, speed, phase, fps, variation))
    ):
        raise ValueError("Invalid time range, speed or variation")
    rear, _ = _axles(wheels)
    if not radius > abs(rear) + max(abs(w.location.x) for w in wheels):
        raise ValueError("Turning circle too small for these wheels")
    rear_radius = sqrt(radius**2 - rear**2)
    offset = asin(-rear / radius)

    def motion():
        for frame in range(first, stop):
            t = (frame - first) / fps
            initial = radius * 0.53
            frequency = 1.15
            a = initial + t * frequency
            time = t + variation * (sin(a) - sin(initial)) / frequency
            x, y, yaw = pose(center, radius, speed, phase, time)
            yield (
                frame,
                x,
                y,
                yaw + offset,
                -1 / rear_radius,
                speed * (1 + variation * cos(a)),
                -speed * frequency * variation * sin(a),
            )

    _bake(car, wheels, motion(), tire, lamps, body)


def follow(car, wheels, route, samples, *, tire=0.318, lamps=(), body=None):
    """Apply a queue timeline. The rear axle tracks the lane tangent through bends."""
    rear, _ = _axles(wheels)

    def motion():
        last = None
        for sample in samples:
            x, y, yaw, curve = route.sample(sample.distance + rear)
            if last is not None:
                yaw = last + (yaw - last + pi) % tau - pi
            last = yaw
            yield (
                sample.frame,
                x + sin(yaw) * rear,
                y - cos(yaw) * rear,
                yaw,
                curve,
                sample.speed,
                sample.acceleration,
            )

    _bake(car, wheels, motion(), tire, lamps, body)


def audit_cars(
    cars, first, stop, *, ground=0.0, width=2.25, length=4.6, slip=0.008, height=0.005, pedestrians=()
):
    """Evaluate ground-plane footprints, wheel height and forward roll on the baked shot."""
    import bpy

    scene = bpy.context.scene
    cars = list(cars)
    pedestrians = tuple(pedestrians)
    if not cars or stop <= first or min(slip, height) < 0 or not all(map(isfinite, (ground, slip, height))):
        raise ValueError("Expected vehicles, frames, and non-negative tolerances")
    wheels = []
    for car in cars:
        spec = json.loads(car["filmkit_vehicle"])
        wheels.extend((bpy.data.objects[w], spec["tire"]) for w in spec["wheels"])
    before, subframe = scene.frame_current, scene.frame_subframe
    previous, issues = {}, []
    max_slip = max_height = 0.0
    try:
        for f in range(first, stop):
            scene.frame_set(f)
            bodies = {}
            for obj in (*cars, *pedestrians):
                matrix = obj.matrix_world
                dims = (0.56, 0.55) if obj in pedestrians else (width, length)
                bodies[obj.name] = Body(*matrix.translation.xy, matrix.to_euler().z, *dims)
            for pair in collisions(bodies):
                issues.append({"frame": f, "objects": pair, "type": "collision"})
            for wheel, radius in wheels:
                hub = wheel.matrix_world.translation
                z = hub.z - radius - ground
                max_height = max(max_height, abs(z))
                if abs(z) > height:
                    kind = "floating" if z > 0 else "penetration"
                    issues.append({"frame": f, "object": wheel.name, "type": kind, "metres": z})
                now = (*hub.xy, wheel.rotation_euler.x)
                if wheel.name in previous:
                    error = wheel_error(previous[wheel.name], now, radius)
                    max_slip = max(max_slip, error)
                    if error > slip:
                        issues.append(
                            {"frame": f, "object": wheel.name, "type": "wheel_slip", "metres": error}
                        )
                previous[wheel.name] = now
        return {
            "frames": stop - first,
            "cars": len(cars),
            "max_slip_m": max_slip,
            "max_ground_error_m": max_height,
            "issues": issues,
        }
    finally:
        scene.frame_set(before, subframe=subframe)
