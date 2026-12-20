from backend.core.safety_state import invalid
from backend.schemas import Packet, State


def presence(tick: int, kerb: Packet) -> State:
    if invalid(kerb, tick):
        return State.DEGRADED
    if any(d.kind == "pedestrian" for d in kerb.detections):
        return State.CONFLICT
    return State.MONITORING
