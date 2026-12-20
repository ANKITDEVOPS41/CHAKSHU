"""Viewpoint-specific bus shadows and conservative kerb coverage."""

from functools import lru_cache
from math import ceil, dist, hypot

from backend.core.geometry import clip_polygon, convex_hull, corners
from backend.schemas import SITE, Box, Detection, Point, Region


BOUNDS = tuple(SITE["bounds"])
CELL_M = 0.5


def shadow(origin: Point, box: Box | None) -> list[Point]:
    """Project the bus (inside site bounds) and include its opaque footprint."""
    if box is None:
        return []
    x, y = origin
    nearest = hypot(max(box[0] - x, 0., x - box[2]), max(box[1] - y, 0., y - box[3]))
    if nearest == 0.:
        return corners(BOUNDS)
    vertices = corners(box)
    # Project even the nearest face beyond every site corner. The convex hull
    # of the original and scaled rectangles sweeps out all intercepted rays.
    scale = 1. + max(dist(origin, p) for p in corners(BOUNDS)) / nearest
    far = [(x + scale * (u - x), y + scale * (v - y)) for u, v in vertices]
    return clip_polygon(convex_hull(vertices + far), BOUNDS)


def _perimeter(point: Point) -> float | None:
    """CCW distance along the bounds from their bottom left corner."""
    x0, y0, x1, y1 = BOUNDS
    x, y = point
    if y == y0:
        return x - x0
    if x == x1:
        return x1 - x0 + y - y0
    if y == y1:
        return x1 - x0 + y1 - y0 + x1 - x
    if x == x0:
        return 2 * (x1 - x0) + y1 - y0 + y1 - y
    return None


def visibility(origin: Point, box: Box | None) -> list[Point]:
    """Complement the shadow by reversing its inner edge and closing via the rim."""
    if box is None:
        return corners(BOUNDS)
    blind = shadow(origin, box)
    rim = [_perimeter(p) for p in blind]
    if all(value is not None for value in rim):
        return []
    # The internal bus casts one connected shadow on the site perimeter.
    start = next(i for i, v in enumerate(rim) if v is None and rim[i - 1] is not None)
    inner = [blind[start - 1]]
    while rim[start] is None:
        inner.append(blind[start])
        start = (start + 1) % len(blind)
    inner.append(blind[start])
    length = 2 * (BOUNDS[2] - BOUNDS[0] + BOUNDS[3] - BOUNDS[1])
    offset = _perimeter(inner[0])
    end = (_perimeter(inner[-1]) - offset) % length
    outer = sorted(((_perimeter(p) - offset) % length, p) for p in corners(BOUNDS))
    return inner[::-1] + [p for delta, p in outer if 0 < delta < end]


@lru_cache(maxsize=32)
def _partition(bus: Box | None, active: tuple[str, ...]):
    """Cache immutable Region objects for this view, excluding dynamic occupancy."""
    views = [(SITE["mounts"][key], SITE["ranges"][key], shadow(SITE["mounts"][key], bus))
             for key in active]
    x0, y0, x1, y1 = SITE["entry"]
    cells = []
    for row in range(ceil((y1 - y0) / CELL_M)):
        for col in range(ceil((x1 - x0) / CELL_M)):
            x, y = x0 + col * CELL_M, y0 + row * CELL_M
            box = (x, y, min(x1, x + CELL_M), min(y1, y + CELL_M))
            # Only certify a whole cell if one live sensor covers it completely.
            covered = any(all(dist(mount, p) <= radius for p in corners(box))
                          and not clip_polygon(blind, box) for mount, radius, blind in views)
            cells.append((Region(box=box, status="OBSERVED_EMPTY" if covered else "UNKNOWN"),
                          Region(box=box, status="OCCUPIED")))
    return tuple(cells)


def regions(detections: list[Detection], bus: Box | None, active: tuple[str, ...]) -> list[Region]:
    """Overlay pedestrian footprints expanded by one position sigma on the entry grid."""
    cells = _partition(tuple(bus) if bus is not None else None, tuple(active))
    result = [empty for empty, _ in cells]
    for person in detections:
        if person.kind != "pedestrian":
            continue
        dx, dy = person.length / 2 + person.sigma, person.width / 2 + person.sigma
        left, right = person.x - dx, person.x + dx
        bottom, top = person.y - dy, person.y + dy
        for i, (_, occupied) in enumerate(cells):
            x0, y0, x1, y1 = occupied.box
            if x0 <= right and y0 <= top and x1 >= left and y1 >= bottom:
                result[i] = occupied
    return result
