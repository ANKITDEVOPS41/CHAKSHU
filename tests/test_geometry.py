import pytest

from backend.core.geometry import corners, occluded, point_in_polygon, segments_intersect
from backend.core.occlusion import regions, shadow, visibility
from backend.schemas import SITE, Detection


BUS = tuple(SITE["bus"])


def area(polygon):
    return abs(sum(x * b - a * y for (x, y), (a, b)
                   in zip(polygon, polygon[1:] + polygon[:1]))) / 2


def test_segments_include_tangency_and_collinear_contact():
    assert segments_intersect((0, 0), (2, 2), (0, 2), (2, 0))
    assert segments_intersect((0, 0), (0, 4), (0, 3), (0, 5))
    assert not segments_intersect((0, 0), (0, 4), (0, 5), (0, 6))
    assert not segments_intersect((1, 0), (1, 4), (0, 0), (0, 4))


def test_bus_requires_intersection_on_finite_sightline():
    box = (1., 1., 3., 4.)
    assert occluded((2., 0.), (2., 5.), box)
    assert occluded((0., 0.), (2., 2.), box)
    assert occluded((0., 2.), (2., 0.), box)  # tangent to one corner
    assert not occluded((0., 2.), (0.5, 2.), box)
    assert not occluded((0., 0.), (0., 7.), box)
    assert not occluded((0., 0.), (2., 2.), None)


def test_moving_rider_and_independent_kerb_view():
    pedestrian = (0.1, -1.5)
    assert occluded((-60., 3.5), pedestrian, BUS)
    assert not occluded((0., 3.5), pedestrian, BUS)
    assert not occluded(SITE["mounts"]["kerb"], pedestrian, BUS)
    assert occluded(SITE["mounts"]["approach"], pedestrian, BUS)


@pytest.mark.parametrize("observer", [
    *SITE["mounts"].values(), (-70., 3.5), (-13., 4.), (0., 0.), (32., 4.),
])
def test_shadow_and_visibility_are_complementary(observer):
    blind = shadow(observer, BUS)
    visible = visibility(observer, BUS)
    assert area(visible) + area(blind) == pytest.approx(area(corners(SITE["bounds"])))
    for x in range(-100, 30, 3):
        for y in range(-5, 10):
            p = (x + .123, y + .456)
            blocked = occluded(observer, p, BUS)
            assert point_in_polygon(p, blind) == blocked
            assert point_in_polygon(p, visible) != blocked


def test_empty_and_blocked_viewpoints():
    world = corners(SITE["bounds"])
    assert not shadow((0., 0.), None)
    assert visibility((0., 0.), None) == world
    assert shadow((-3., 2.), BUS) == world
    assert not visibility((-3., 2.), BUS)


def test_kerb_partition_uses_coverage_and_detections():
    both = ("approach", "kerb")
    cells = regions([], BUS, both)
    assert {r.status for r in cells} == {"UNKNOWN", "OBSERVED_EMPTY"}
    assert sum(area(corners(r.box)) for r in cells) == pytest.approx(area(corners(SITE["entry"])))
    assert all(r.status == "UNKNOWN" for r in regions([], BUS, ()))
    assert all(r.status == "OBSERVED_EMPTY" for r in regions([], None, both))
    person = Detection(id="p", kind="pedestrian", x=0.1, y=-1.5, vx=0., vy=1.,
                       length=.5, width=.5, sigma=.02)
    occupied = regions([person], BUS, both)
    assert any(r.status == "OCCUPIED" for r in occupied)
    assert cells == regions([], BUS, both)


def test_partly_occluded_entry_cells_are_unknown():
    origin = SITE["mounts"]["kerb"]
    partial = []
    for cell in regions([], BUS, ("kerb",)):
        blocked = [occluded(origin, p, BUS) for p in corners(cell.box)]
        if any(blocked) and not all(blocked):
            partial.append(cell)
        if cell.status == "OBSERVED_EMPTY":
            assert not any(blocked)
    assert partial and all(cell.status == "UNKNOWN" for cell in partial)
