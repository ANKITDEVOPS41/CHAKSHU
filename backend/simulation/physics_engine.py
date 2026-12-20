"""Open-loop kinematics evaluated analytically at 10 Hz, independent of warnings."""

from collections.abc import Iterator
from math import cos, pi, sin

from backend.schemas import Actor, DT, SITE, Scene
from backend.simulation.scenario_generator import Scenario


def _pedestrian(s: Scenario, t: float) -> Actor:
    elapsed = max(0.0, t - s.starts_at)
    v = s.walking_speed
    y = s.pedestrian_y + elapsed * v
    if s.starts_at > 0.0:
        # Accelerate from rest over the first half-second.
        ramp = min(elapsed, 0.5)
        y -= v * (ramp - ramp**2)
        v *= 2 * ramp
    if s.reverses_at is not None and t > s.reverses_at:
        # Constant acceleration through zero, then continue back towards the kerb.
        turn_time = t - s.reverses_at
        ramp = min(turn_time, 1.0)
        y -= v * (ramp**2 + 2 * (turn_time - ramp))
        v *= 1 - 2 * ramp
    return Actor(id="p1", kind="pedestrian", x=s.pedestrian_x, y=y, vx=0.0,
                 vy=v, length=0.55, width=0.55)


def _motorcycle(uid: str, x: float, y: float, vx: float, vy: float = 0.0) -> Actor:
    return Actor(id=uid, kind="motorcycle", x=x, y=y, vx=vx, vy=vy, length=1.95, width=0.78)


def frames(s: Scenario) -> Iterator[Scene]:
    bus = tuple(SITE["bus"]) if s.bus_present else None
    for tick in range(s.ticks):
        t = tick * DT
        x = -s.distance + t * s.speed
        y = s.lateral
        vy = 0.0
        if s.motion == "overtake":
            # Move laterally by 1.65 m in 2.8 seconds with zero initial/final drift.
            phase = min(t / 2.8, 1.0) * pi
            y += 0.825 * (1.0 - cos(phase))
            vy = 0.825 * pi / 2.8 * sin(phase)
        actors = [_motorcycle("m1", x, y, s.speed, vy)]
        if s.motion == "overtake":
            actors.append(_motorcycle("m2", x + 6.0 - t * 2.5, s.lateral, s.speed - 2.5))
        elif s.motion == "multi_motorcycle":
            actors.append(_motorcycle("m2", x + 5.0, y + 1.55, s.speed))
        if s.motion != "empty_crossing":
            actors.append(_pedestrian(s, t))
        yield Scene(tick=tick, actors=actors, bus=bus)
