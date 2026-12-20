"""Synthetic trial inputs only. Conflict labels come from physical footprints."""

from collections.abc import Iterator
from dataclasses import dataclass
from math import ceil
from random import Random

from backend.schemas import Faults

PRESETS = {
    "bus_occluded": "Bus-Occluded Multiple-Threat 45km/h",
    "overtake": "Motorcycle Overtake",
    "stationary": "Stationary Pedestrian",
    "reversal": "Pedestrian Reversal",
    "rain": "Heavy Monsoon Rain",
    "dropout": "Kerb Sensor Dropout",
    "stale": "Stale Packet Injection",
}


@dataclass(frozen=True)
class Scenario:
    name: str
    seed: int
    faults: Faults
    degraded: bool
    ticks: int
    motion: str
    speed: float
    distance: float
    lateral: float
    pedestrian_x: float
    pedestrian_y: float
    walking_speed: float
    starts_at: float = 0.0
    reverses_at: float | None = None
    bus_present: bool = True


def make_scenario(preset: str, seed: int = 2026) -> Scenario:
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset {preset!r}")
    faults = {
        "rain": Faults(rain_intensity=0.95),
        "dropout": Faults(kerb_sensor_dropped=True),
        "stale": Faults(stale_packet_ms=800),
    }
    motion = "crossing" if preset in faults or preset == "bus_occluded" else preset
    return Scenario(
        name=preset, seed=seed, faults=faults.get(preset, Faults()),
        degraded=preset in faults, ticks=72, motion=motion,
        speed=12.5, distance=72.5, lateral=3.5,
        pedestrian_x=0.1, pedestrian_y=-1.8,
        walking_speed={"stationary": 0.0, "overtake": 1.2}.get(motion, 0.92),
        reverses_at=3.1 if motion == "reversal" else None,
    )


def trial(seed: int) -> Scenario:
    """Replay one case from its seed. Environment is independent of movement."""
    rng = Random(seed)
    environment = rng.choices(
        ["clear", "rain", "glare", "kerb_loss", "approach_loss", "stale"],
        weights=[60, 12, 10, 6, 6, 6],
    )[0]
    faults = Faults(
        rain_intensity=rng.uniform(0.3, 1.0) if environment == "rain" else 0.0,
        night_glare=environment == "glare",
        kerb_sensor_dropped=environment == "kerb_loss",
        approach_sensor_dropped=environment == "approach_loss",
        stale_packet_ms=rng.randint(4, 15) * 100 if environment == "stale" else 0,
    )
    motion = rng.choices(
        ["crossing", "overtake", "multi_motorcycle", "stationary", "reversal", "sudden_emergence"],
        weights=[34, 15, 13, 12, 10, 16],
    )[0]
    speed = rng.uniform(9.0, 16.5)
    eta = rng.uniform(4.2, min(6.6, 94.0 / speed))
    lateral = rng.uniform(3.15, 4.45)
    px = rng.uniform(-0.1, 1.4)
    py = rng.uniform(-1.85, -0.85)
    start = 0.0
    turn = None
    # Sample near-synchronous crossings alongside unrelated arrivals.
    target_y = lateral + (1.65 if motion == "overtake" else 0.0)
    walk = max(0.65, min(1.9, (target_y - py + rng.gauss(0, 1.05)) / eta))
    if motion == "stationary":
        walk = 0.0
    elif motion == "reversal":
        turn = eta * rng.uniform(0.4, 0.95)
    elif motion == "sudden_emergence":
        py = rng.uniform(-0.2, 1.4)
        walk = rng.uniform(1.6, 2.8)
        start = max(0.5, eta - (lateral - py) / walk + rng.uniform(-0.65, 0.65))

    bus_present = motion == "sudden_emergence" or rng.random() < 0.85
    # Include genuinely empty crossings as controls for the false-warning rate.
    if rng.random() < 0.08:
        motion = "empty_crossing"
    return Scenario(
        name=motion, seed=seed, faults=faults, degraded=environment != "clear",
        ticks=ceil(10 * (eta + 1.35)), motion=motion,
        speed=speed, distance=speed * eta, lateral=lateral,
        pedestrian_x=px, pedestrian_y=py, walking_speed=walk,
        starts_at=start, reverses_at=turn,
        bus_present=bus_present,
    )


def generate(count: int, seed: int) -> Iterator[Scenario]:
    rng = Random(seed)
    for _ in range(count):
        yield trial(rng.getrandbits(32))
