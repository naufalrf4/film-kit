"""Check the rendered lead car against its actual rail heads and braking mark."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from filmkit.motion import wheel_error


def audit(scene):
    car = scene.objects["Lead car"]
    treads = [w for w in car.children if w.name.startswith("Tread")]
    rails = [obj for obj in scene.objects if obj.name.split(".")[0] == "Head" and abs(obj.location.x) < 1]
    if len(treads) != 8 or len(rails) != 2 or not car.parent or any(r.parent != car.parent for r in rails):
        raise ValueError("Expected a lead car with eight treads on two running rails")
    span = max(r.location.x - r.dimensions.x / 2 for r in rails) - min(
        r.location.x + r.dimensions.x / 2 for r in rails
    )
    before = scene.frame_current, scene.frame_subframe
    if scene.frame_end - scene.frame_start < 2:
        raise ValueError("Need an approach and at least two stopped samples")
    last = None
    previous = {}
    speeds = []
    max_offset = max_slip = max_height = 0
    try:
        for frame in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(frame)
            if last is not None:
                speeds.append((last - car.location.y) * scene.render.fps / scene.render.fps_base)
            last = car.location.y
            inverse = car.parent.matrix_world.inverted()
            for wheel in treads:
                center = inverse @ wheel.matrix_world.translation
                radius = wheel["rolling_radius"]
                rail = min(rails, key=lambda r: abs(r.location.x - center.x))
                max_height = max(max_height, abs(center.z - radius - rail.location.z - rail.dimensions.z))
                max_offset = max(max_offset, abs(center.x - rail.location.x))
                now = (*center.xy, wheel.rotation_euler.y)
                if wheel.name in previous:
                    max_slip = max(max_slip, wheel_error(previous[wheel.name], now, radius))
                previous[wheel.name] = now
        if max(abs(span - 1.067), max_slip, max_height, max_offset, abs(last)) > 0.001:
            raise ValueError("Check lateral and vertical alignment, stopping point and tread roll")
        if (
            min(speeds) < -0.001
            or speeds[0] <= 0
            or speeds[-1] > 0.001
            or any(b > a + 0.001 for a, b in zip(speeds, speeds[1:]))
        ):
            raise ValueError("Expected deceleration to rest with no rollback")
        return dict(
            frames=len(speeds) + 1,
            treads=len(treads),
            gauge_m=round(span, 4),
            peak_m_s=round(max(speeds), 4),
            stopped_at=scene.frame_start + next(i for i, v in enumerate(speeds) if abs(v) < 0.001),
            max_lateral_m=max_offset,
            max_ground_error_m=max_height,
            max_slip_m=max_slip,
        )
    finally:
        scene.frame_set(before[0], subframe=before[1])


if __name__ == "__main__":
    print("FILMKIT_QA " + json.dumps(audit(bpy.context.scene)))
