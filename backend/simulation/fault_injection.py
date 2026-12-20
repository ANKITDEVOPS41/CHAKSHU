"""Apply live link faults to captured packets, never to physical trajectories."""

from collections import deque

from backend.schemas import Faults, Packet


class Link:
    def __init__(self, delay_ticks: int):
        self.delay_ticks = delay_ticks
        self.history: deque[Packet] = deque(maxlen=601)  # 60 s max injected age at 10 Hz

    def deliver(self, captured: Packet, faults: Faults) -> Packet:
        self.history.append(captured)
        down = (faults.kerb_sensor_dropped if captured.sensor == "kerb"
                else faults.approach_sensor_dropped)
        age = (faults.stale_packet_ms + 99) // 100
        # Prime a healthy link with its first reading, then stream buffered captures.
        offset = max(age, min(self.delay_ticks, len(self.history) - 1))
        if down or offset >= len(self.history):
            return captured.model_copy(update={
                "tick": captured.tick - offset, "heartbeat": False, "detections": [],
            })
        return self.history[-offset - 1]
