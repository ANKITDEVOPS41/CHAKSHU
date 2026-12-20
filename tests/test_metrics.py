import pytest

from backend.schemas import Actor, Scene
from benchmark.ground_truth import (
    first_conflict,
    first_impact,
    impacting_motorcycle,
    minimum_lead,
    stopping_lead,
    time_to_collision,
)
from benchmark.metrics import score, summarize


def bike(x, y=3.0, key="bike"):
    return Actor(id=key, kind="motorcycle", x=x, y=y, vx=12.5, vy=0.0,
                 length=1.8, width=0.8)


def frame(tick, *bikes, y=3.0):
    person = Actor(id="p", kind="pedestrian", x=0.0, y=y, vx=0.0, vy=0.0,
                   length=0.6, width=0.6)
    return Scene(tick=tick, actors=[*bikes, person], bus=None)


def test_swept_footprints_find_between_tick_collision_and_correct_rider():
    scenes = [frame(10, bike(-2.5), bike(-2.0, key="other")),
              frame(11, bike(1.5), bike(2.0, key="other"))]
    collision_s = first_conflict(scenes)
    assert collision_s == pytest.approx(1.02)
    assert impacting_motorcycle(scenes) == "other"
    assert time_to_collision(collision_s, 1.0) == pytest.approx(0.02)
    assert time_to_collision(collision_s, 1.1) is None
    assert stopping_lead(scenes, collision_s, 3.0) == pytest.approx(2.0 + 12.5 / 6.0)
    assert minimum_lead(bike(-2.0), 2.0) > minimum_lead(bike(-2.0), 3.0)


def test_spatial_crossing_at_different_times_does_not_count():
    # X overlaps through fraction 0.4, while Y overlaps from fraction 0.65.
    assert first_impact([frame(0, bike(-2.0), y=1.0),
                         frame(1, bike(6.0), y=3.0)]) is None
    assert first_conflict([frame(0, bike(0.0, 4.0))]) is None
    assert first_conflict([frame(0, bike(0.0))]) == 0.0
    assert time_to_collision(None, 0.0) is None


def test_touching_edges_and_new_actor_have_exact_contact_times():
    assert first_conflict([frame(0, bike(0.0, 3.7))]) == 0.0
    assert first_conflict([frame(0, bike(0.0, 3.700001))]) is None
    assert first_conflict([frame(0), frame(1, bike(0.0))]) == 0.1


def test_declared_deadline_and_strict_preimpact_window():
    assert score(["CONFLICT"], 0.0)["hit"] is False
    assert score(["MONITORING"] * 3 + ["CONFLICT"], 0.3)["hit"] is False
    assert score(["CRITICAL"], 4.1, 4.1)["late"] is False
    assert score(["CONFLICT"], 4.1, 4.2)["late"] is True


def test_cohort_denominators_and_caution_burden():
    rows = [
        score(["OCCLUDED", "DEGRADED", "CRITICAL"], 1.2),
        score(["CONFLICT"], 3.0),
        score(["DEGRADED"], 1.0),
        score(["CONFLICT"], None),
        score(["OCCLUDED", "MONITORING", "OCCLUDED"], None),
    ]
    result = summarize(rows, list(range(9)))
    assert result["conflict_recall"] == pytest.approx(2 / 3)
    assert result["false_warning_rate"] == 0.5
    assert result["late_warning_rate"] == 0.5
    assert result["median_lead_s"] == 2.0
    assert result["p25_lead_s"] == 1.5
    assert result["p50_latency_ms"] == 4.0
    assert result["p95_latency_ms"] == 7.6
    assert result["availability"] == pytest.approx(7 / 9)
    assert result["caution_fraction"] == pytest.approx(5 / 9)
    assert result["caution_episodes"] == 4
    assert result["caution_seconds"] == 0.5


def test_no_eligible_examples_yields_null_not_perfect_rates():
    result = summarize([score(["DEGRADED"], 1.0)], [0.01])
    assert result["conflict_recall"] == result["availability"] == 0.0
    for field in ("late_warning_rate", "false_warning_rate", "median_lead_s", "p25_lead_s"):
        assert result[field] is None
    assert summarize([], [])["p50_latency_ms"] is None
