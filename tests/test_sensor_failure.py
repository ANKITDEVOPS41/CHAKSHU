import pytest

from backend.core.conflict_engine import Engine
from backend.core.safety_state import SafetyState
from backend.schemas import Packet, State


@pytest.mark.parametrize("fault", [{"heartbeat": False}, {"tick": 0}, {"tick": 5}])
def test_invalid_packet_is_rejected_immediately(fault):
    approach = Packet(sensor="approach", tick=4, detections=[], bus=None, heartbeat=True)
    kerb = approach.model_copy(update=dict(sensor="kerb", **fault))
    decision = Engine().step(4, (approach, kerb))
    assert decision.state == State.DEGRADED
    assert decision.reasons and not decision.predictions
    assert all(cell.status == "UNKNOWN" for cell in decision.regions)


def test_hysteresis_never_delays_fault_or_escalation():
    fsm = SafetyState()
    assert fsm.update(State.CONFLICT) == State.CONFLICT
    assert fsm.update(State.MONITORING) == State.CONFLICT
    assert fsm.update(State.CRITICAL) == State.CRITICAL
    assert fsm.update(State.DEGRADED) == State.DEGRADED
    assert fsm.update(State.MONITORING) == State.DEGRADED
    assert fsm.update(State.MONITORING) == State.MONITORING
    assert {s.value for s in State} == {"MONITORING", "OCCLUDED", "CONFLICT", "CRITICAL", "DEGRADED"}


def test_independent_sensor_noise_delay_and_dropout():
    from backend.schemas import Faults
    from backend.simulation.physics_engine import frames
    from backend.simulation.scenario_generator import make_scenario
    from backend.simulation.sensor_emulator import Sensors

    s = make_scenario("bus_occluded")
    scenes = list(frames(s))[:10]
    original, injected = Sensors(s.seed), Sensors(s.seed)
    for scene in scenes:
        radar, kerb = original.step(scene, s.faults)
        other, lost = injected.step(scene, Faults(kerb_sensor_dropped=True))
        assert radar == other
        assert not lost.heartbeat and not lost.detections
        assert radar.tick == max(0, scene.tick - 1)
        assert kerb.tick == max(0, scene.tick - 2)
        assert radar.detections[0].x != scenes[radar.tick].actors[0].x
    assert {d.kind for d in radar.detections} == {"motorcycle"}
    assert {d.kind for d in kerb.detections} == {"pedestrian"}


def test_generator_covers_requested_conditions():
    from backend.simulation.scenario_generator import generate

    scenarios = list(generate(1000, 2026))
    assert len({s.seed for s in scenarios}) == 1000
    assert {"crossing", "overtake", "stationary", "reversal", "multi_motorcycle",
            "sudden_emergence", "empty_crossing"} == {s.motion for s in scenarios}
    for field in ("rain_intensity", "night_glare", "approach_sensor_dropped",
                  "kerb_sensor_dropped", "stale_packet_ms"):
        assert any(getattr(s.faults, field) for s in scenarios)
