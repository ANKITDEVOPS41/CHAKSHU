"""Retrospective physical labels. Nothing here reads observations or predictions."""
from math import hypot

from backend.schemas import DT, Actor, Scene

# Round-off in coordinate subtraction can separate nominally touching edges.
EPS = 1e-12


def _touch_fraction(v0: Actor, p0: Actor, v1: Actor, p1: Actor) -> float | None:
    """Sweep fixed-size rectangles linearly, intersecting both axes in time."""
    enter, leave = 0.0, 1.0
    for start, end, extent in (
        (v0.x - p0.x, v1.x - p1.x, (v0.length + p0.length) / 2),
        (v0.y - p0.y, v1.y - p1.y, (v0.width + p0.width) / 2),
    ):
        delta = end - start
        if abs(delta) <= EPS:
            if abs(start) > extent + EPS:
                return None
            continue
        a, b = (-extent - start) / delta, (extent - start) / delta
        enter = max(enter, min(a, b))
        leave = min(leave, max(a, b))
        if enter > leave + EPS:
            return None
    return min(enter, 1.0)


def first_impact(scenes: list[Scene]) -> tuple[float, Actor] | None:
    """Return the first contact time in seconds and its incoming motorcycle."""
    previous = {}
    last_tick = 0
    for scene in scenes:
        pedestrians = [p for p in scene.actors if p.kind == "pedestrian"]
        earliest = None
        for v in scene.actors:
            if v.kind != "motorcycle":
                continue
            for p in pedestrians:
                # An actor introduced this frame has no interpolated history.
                if v.id in previous and p.id in previous:
                    start_tick, v0, p0 = last_tick, previous[v.id], previous[p.id]
                else:
                    start_tick, v0, p0 = scene.tick, v, p
                fraction = _touch_fraction(v0, p0, v, p)
                if fraction is not None:
                    tick = start_tick + fraction * (scene.tick - start_tick)
                    seconds = round(tick * DT, 9)
                    if earliest is None or seconds < earliest[0]:
                        earliest = seconds, v0
        if earliest is not None:
            return earliest
        previous = {a.id: a for a in scene.actors}
        last_tick = scene.tick
    return None


def first_conflict(scenes: list[Scene]) -> float | None:
    impact = first_impact(scenes)
    return impact[0] if impact else None


def impacting_motorcycle(scenes: list[Scene]) -> str | None:
    impact = first_impact(scenes)
    return impact[1].id if impact else None


def time_to_collision(collision_s: float | None, now_s: float) -> float | None:
    if collision_s is None:
        return None
    remaining = round(collision_s - now_s, 9)
    return remaining if remaining >= 0 else None


def minimum_lead(actor: Actor, deceleration: float) -> float:
    """Stopping distance / incoming speed under constant-speed approach."""
    if deceleration <= 0:
        raise ValueError("Expected positive deceleration magnitude")
    return 2.0 + hypot(actor.vx, actor.vy) / (2 * deceleration)


def stopping_lead(
    scenes: list[Scene], collision_s: float | None, deceleration: float
) -> float | None:
    if collision_s is None:
        return None
    impact = first_impact(scenes)
    if impact is None or impact[0] != collision_s:
        raise ValueError("Stopping lead requires the first physical collision")
    return minimum_lead(impact[1], deceleration)
