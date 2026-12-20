"""Online prediction boundary. No trajectory, scenario or retrospective labels."""
from dataclasses import dataclass, field
from math import hypot

from backend.core.braking import deceleration, stopping_distance
from backend.core.occlusion import regions
from backend.core.occupancy import Occupancy
from backend.core.reachability import zone, pair_windows
from backend.core.safety_state import invalid, SafetyState
from backend.schemas import Detection, Packet, Prediction, ReachableZone, Region, State


@dataclass
class Decision:
    state: State
    regions: list[Region]
    tracks: list[Detection] = field(default_factory=list)
    zones: list[ReachableZone] = field(default_factory=list)
    predictions: list[Prediction] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    hidden_ids: list[str] = field(default_factory=list)


class Engine:
    def __init__(self, model_unknown=True):
        self.occupancy = Occupancy(model_unknown)
        self.safety = SafetyState()
        self.pending: dict[tuple[str, str], int] = {}

    def step(self, tick: int, packets: tuple[Packet, Packet]) -> Decision:
        reasons = [reason for p in packets if (reason := invalid(p, tick))]
        if {p.sensor for p in packets} != {"approach", "kerb"}:
            reasons.append("missing_viewpoint")
        if reasons:
            self.occupancy.last.clear()
            self.pending.clear()
            return Decision(self.safety.update(State.DEGRADED), regions([], None, ()), reasons=reasons)
        tracks, cells, hidden = self.occupancy.update(tick, packets)
        zones = {d.id: zone(d) for d in tracks}
        people = [d for d in tracks if d.kind == "pedestrian"]
        rain = max(p.rain_intensity for p in packets)
        caution = critical = False
        predictions = []
        pending = {}
        for v in tracks:
            if v.kind != "motorcycle" or zones[v.id].crossing_interval_s is None:
                continue
            speed = hypot(v.vx, v.vy)
            passing = any(other.kind == "motorcycle" and other.id != v.id
                          and abs(v.x - other.x) < 12 and abs(v.vx - other.vx) > .8
                          for other in tracks)
            stop = stopping_distance(speed, a_eff=deceleration(rain))
            if (self.occupancy.model_unknown and any(r.status == "UNKNOWN" for r in cells)
                    and zones[v.id].crossing_interval_s[0] <= 2. + stop / max(speed, .1)):
                caution = True
            for p in people:
                intervals = pair_windows(v, p, zones[v.id], zones[p.id])
                if intervals is None:
                    continue
                tv, tp, simultaneous = intervals
                key = v.id, p.id
                pending[key] = self.pending.get(key, 0) + 1
                # Long-range projections can sweep across a pedestrian during
                # a lane change. Require 0.4 s of persistent geometric evidence.
                # Do not wait for confirmation inside the reaction window.
                if passing and simultaneous[0] > 2.0:
                    # Also test a rider who settles their lateral motion over
                    # the next second. Avoid extrapolating a turn indefinitely.
                    t = sum(simultaneous) / 2
                    settled_y = v.y + .5 * v.vy
                    if (pending[key] < 5 or
                            abs(settled_y - (p.y + t * p.vy)) > (v.width + p.width) / 2):
                        caution = True
                        continue
                # Distance along the approach to the first shared pavement.
                margin = speed * tv[0] - stop
                predictions.append(Prediction(vehicle=v.id, pedestrian=p.id,
                    t_v=tv, t_p=tp, overlap=simultaneous, stopping_distance_m=stop,
                    stopping_margin_m=margin, hidden=p.id in hidden))
                critical |= margin <= 0 and p.id not in hidden
        self.pending = pending
        candidate = (State.CRITICAL if critical else State.CONFLICT if predictions
                     else State.OCCLUDED if caution else State.MONITORING)
        state = self.safety.update(candidate)
        if state == State.DEGRADED:
            return Decision(state, cells, tracks, list(zones.values()), reasons=["recovery_pending"])
        return Decision(state, cells, tracks, list(zones.values()), predictions,
                        hidden_ids=sorted(hidden))
