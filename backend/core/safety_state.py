"""Immediate fault / escalation, two healthy updates for recovery, release debounce."""
from backend.schemas import Packet, State

MAX_AGE_TICKS = 3
PRIORITY = {state: i for i, state in enumerate(State)}


def invalid(packet: Packet, tick: int) -> str | None:
    if not packet.heartbeat:
        return f"{packet.sensor}:heartbeat"
    if not 0 <= tick - packet.tick <= MAX_AGE_TICKS:
        return f"{packet.sensor}:timestamp"
    return None


class SafetyState:
    def __init__(self):
        self.state = State.MONITORING
        self.release = 0

    def update(self, candidate: State) -> State:
        if PRIORITY[candidate] < PRIORITY[self.state]:
            self.release += 1
            if self.release < (2 if self.state == State.DEGRADED else 3):
                return self.state
        self.state = candidate
        self.release = 0
        return self.state
