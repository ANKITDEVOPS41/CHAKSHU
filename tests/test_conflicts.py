from backend.core.conflict_engine import Engine
from backend.core.reachability import overlap
from backend.schemas import Detection, Packet, State


def packets(x=-50., y=-1., vy=1., lateral=0., tick=0):
    bike = Detection(id="m", kind="motorcycle", x=x, y=4., vx=10., vy=lateral,
                     length=2., width=.8, sigma=.02)
    person = Detection(id="p", kind="pedestrian", x=0., y=y, vx=0., vy=vy,
                       length=.5, width=.5, sigma=.02)
    return (Packet(sensor="approach", tick=tick, detections=[bike], bus=None, heartbeat=True),
            Packet(sensor="kerb", tick=tick, detections=[person], bus=None, heartbeat=True))


def test_intersection_and_braking_priority():
    early = Engine().step(0, packets())
    assert early.state == State.CONFLICT
    prediction = early.predictions[0]
    assert overlap(prediction.t_v, prediction.t_p) is not None
    assert prediction.stopping_margin_m > 0
    assert Engine().step(0, packets(-20, 2.)).state == State.CRITICAL
    assert overlap((1., 2.), (2., 3.)) == (2., 2.)


def test_stationary_kerb_and_separated_arrival():
    assert Engine().step(0, packets(vy=0.)).state == State.MONITORING
    assert Engine().step(0, packets(-10., -1.)).state == State.MONITORING
    assert Engine().step(0, packets(-20., 4., 0.)).state == State.CRITICAL


def test_lateral_motion_changes_pair_overlap():
    assert Engine().step(0, packets(lateral=.5)).state == State.MONITORING
    assert Engine().step(0, packets(y=1., lateral=.4)).state == State.CONFLICT


def test_passing_bikes_require_persistence_unless_urgent():
    system = Engine()
    for i in range(5):
        radar, kerb = packets(x=-50 + i, y=-1 + .1 * i, tick=i)
        bike = radar.detections[0]
        other = bike.model_copy(update={"id": "other", "x": bike.x + 4, "vx": 8., "y": 6.5})
        decision = system.step(i, (radar.model_copy(update={"detections": [bike, other]}), kerb))
        assert decision.state == (State.OCCLUDED if i < 4 else State.CONFLICT)
    radar, kerb = packets(-10, 3)
    other = other.model_copy(update={"x": -7.})
    assert Engine().step(0, (radar.model_copy(update={
        "detections": radar.detections + [other]}), kerb)).state == State.CRITICAL
