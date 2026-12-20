"""Independent random streams, visibility tests and transport delays per mount."""

from math import hypot
from random import Random

from backend.core.geometry import occluded
from backend.schemas import Detection, Faults, Packet, Scene, SITE
from backend.simulation.fault_injection import Link


class _Sensor:
    def __init__(self, name: str, seed: int, delay_ticks: int):
        self.name = name
        self.origin = tuple(SITE["mounts"][name])
        self.radius = SITE["ranges"][name]
        self.rng = Random(seed)
        self.link = Link(delay_ticks)

    def visible(self, scene: Scene, x: float, y: float) -> bool:
        return (hypot(x - self.origin[0], y - self.origin[1]) <= self.radius
                and not occluded(self.origin, (x, y), scene.bus))

    def observe(self, scene: Scene, faults: Faults) -> Packet:
        # Assumed PoC errors, in metres. The kerb camera is more glare sensitive.
        kerb = self.name == "kerb"
        weather = faults.rain_intensity + faults.night_glare * (0.85 if kerb else 0.15)
        sigma = (0.035 if kerb else 0.065) + 0.16 * weather
        heartbeat = self.rng.random() >= 0.018 * weather
        detections = []
        if heartbeat:
            noise = self.rng.gauss
            for actor in scene.actors:
                if not self.visible(scene, actor.x, actor.y):
                    continue
                detections.append(Detection(
                    id=actor.id, kind=actor.kind, length=actor.length, width=actor.width,
                    x=noise(actor.x, sigma), y=noise(actor.y, sigma),
                    vx=noise(actor.vx, sigma * 0.65), vy=noise(actor.vy, sigma * 0.65),
                    sigma=sigma,
                ))
            # A transient, uncorroborated return in the sensor's visible entry area.
            if weather and self.rng.random() < 0.035 * weather:
                x0, y0, x1, y1 = SITE["entry"]
                x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
                if self.visible(scene, x, y):
                    detections.append(Detection(
                        id=f"{self.name}-{scene.tick}", kind="pedestrian",
                        x=x, y=y, vx=noise(0, 0.3), vy=noise(0, 0.7),
                        length=0.55, width=0.55, sigma=sigma,
                    ))
        # The stationary bus footprint is treated as a mapped obstruction.
        packet = Packet(sensor=self.name, tick=scene.tick, heartbeat=heartbeat,
                        detections=detections, bus=scene.bus,
                        rain_intensity=faults.rain_intensity, night_glare=faults.night_glare)
        return self.link.deliver(packet, faults)


class Sensors:
    def __init__(self, seed: int):
        self.approach = _Sensor("approach", 2 * seed, 1)
        self.kerb = _Sensor("kerb", 2 * seed + 1, 2)

    def step(self, scene: Scene, faults: Faults) -> tuple[Packet, Packet]:
        return self.approach.observe(scene, faults), self.kerb.observe(scene, faults)
