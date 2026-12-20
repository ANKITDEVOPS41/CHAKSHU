"""Packet-time tracking with bounded memory across shared blind spots."""
from math import hypot

from backend.core.occlusion import regions
from backend.schemas import DT, Detection, Packet, Region


def project(d: Detection, seconds: float) -> Detection:
    return d.model_copy(update={"x": d.x + d.vx * seconds, "y": d.y + d.vy * seconds,
                                "sigma": d.sigma + .05 * seconds})


def in_unknown(track: Detection, cells: list[Region]) -> bool:
    dx = track.length / 2 + track.sigma
    dy = track.width / 2 + track.sigma
    for cell in cells:
        x0, y0, x1, y1 = cell.box
        if (cell.status == "UNKNOWN" and x0 - dx <= track.x <= x1 + dx
                and y0 - dy <= track.y <= y1 + dy):
            return True
    return False


class Occupancy:
    def __init__(self, model_unknown: bool):
        self.model_unknown = model_unknown
        self.last: dict[str, tuple[int, Detection]] = {}

    def update(self, tick: int, packets: tuple[Packet, Packet]):
        # Stable IDs stand in for local data association in this PoC.
        best = {}
        for packet in packets:
            for d in packet.detections:
                prev = best.get(d.id)
                if prev is None or (packet.tick, -d.sigma) > (prev[0], -prev[1].sigma):
                    best[d.id] = packet.tick, d
        seen = []
        for key, (stamp, d) in best.items():
            prior = self.last.get(key)
            if prior:
                old_stamp, old = prior
                if stamp <= old_stamp:
                    stamp, d = prior
                else:
                    # Smooth noise but follow actual turns and starts quickly.
                    pred = project(old, (stamp - old_stamp) * DT)
                    if hypot(old.vx - d.vx, old.vy - d.vy) < .25:
                        d = d.model_copy(update={
                            k: .7 * getattr(pred, k) + .3 * getattr(d, k)
                            for k in ("vx", "vy", "x", "y")
                        })
            self.last[key] = stamp, d
            seen.append(project(d, (tick - stamp) * DT))
        cells = regions(seen, packets[0].bus, ("approach", "kerb"))
        hidden = set()
        tracks = seen.copy()
        for key in sorted(self.last.keys() - best.keys()):
            stamp, d = self.last[key]
            age = (tick - stamp) * DT
            forecast = project(d, age)
            if (self.model_unknown and d.kind == "pedestrian" and age <= 3.5
                    and in_unknown(forecast, cells)):
                tracks.append(forecast)
                hidden.add(key)
            else:
                del self.last[key]
        return tracks, cells, hidden
