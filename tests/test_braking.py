import pytest

from backend.core.braking import stopping_distance, stopping_margin


def test_stopping_distance_at_45_kmh():
    assert stopping_distance(45 / 3.6, 2, 3) == pytest.approx(51.0416667)
    assert stopping_margin(50, 12.5, 2, 3) == pytest.approx(-1.0416667)
    assert stopping_distance(12.5, 2, 2) > stopping_distance(12.5, 2, 3)


@pytest.mark.parametrize("args", [(-1, 2, 3), (5, -1, 3), (1, 2, 0)])
def test_invalid_inputs(args):
    with pytest.raises(ValueError):
        stopping_distance(*args)
