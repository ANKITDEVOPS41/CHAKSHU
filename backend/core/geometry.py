"""Closed, axis-aligned metre coordinates. A tangent counts as blocked."""

from backend.schemas import Box, Point


def corners(box: Box) -> list[Point]:
    x0, y0, x1, y1 = box
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _turn(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    for axis in (0, 1):
        if (max(a[axis], b[axis]) < min(c[axis], d[axis])
                or max(c[axis], d[axis]) < min(a[axis], b[axis])):
            return False
    return (_turn(a, b, c) * _turn(a, b, d) <= 0
            and _turn(c, d, a) * _turn(c, d, b) <= 0)


def occluded(origin: Point, point: Point, box: Box | None) -> bool:
    """Clip the finite sightline p(t) against each Cartesian slab, 0 <= t <= 1."""
    if box is None:
        return False
    enter, leave = 0., 1.
    for axis in (0, 1):
        start = origin[axis]
        delta = point[axis] - start
        low, high = box[axis], box[axis + 2]
        if delta == 0.:
            if not low <= start <= high:
                return False
            continue
        t0, t1 = (low - start) / delta, (high - start) / delta
        if t0 > t1:
            t0, t1 = t1, t0
        enter, leave = max(enter, t0), min(leave, t1)
        if enter > leave:
            return False
    return True


def point_in_polygon(p: Point, polygon: list[Point]) -> bool:
    """Even-odd crossing rule, including the boundary."""
    x, y = p
    inside = False
    for i, b in enumerate(polygon):
        a = polygon[i - 1]
        ax, ay = a
        bx, by = b
        if (_turn(a, b, p) == 0 and min(ax, bx) <= x <= max(ax, bx)
                and min(ay, by) <= y <= max(ay, by)):
            return True
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            inside = not inside
    return inside


def convex_hull(points: list[Point]) -> list[Point]:
    """Counterclockwise monotone chain with redundant collinear vertices removed."""
    ordered = sorted(set(points))
    if len(ordered) <= 1:
        return ordered

    def chain(vertices):
        result = []
        for v in vertices:
            while len(result) >= 2 and _turn(result[-2], result[-1], v) <= 0:
                result.pop()
            result.append(v)
        return result[:-1]

    return chain(ordered) + chain(reversed(ordered))


def clip_polygon(polygon: list[Point], box: Box) -> list[Point]:
    """Sutherland–Hodgman clipping for a convex polygon and rectangular window."""
    for i, edge in enumerate(box):
        axis = i % 2
        sign = 1 if i < 2 else -1
        result = []
        for j, b in enumerate(polygon):
            a = polygon[j - 1]
            a_in = sign * (a[axis] - edge) >= 0
            b_in = sign * (b[axis] - edge) >= 0
            if a_in != b_in:
                t = (edge - a[axis]) / (b[axis] - a[axis])
                other = a[1 - axis] + t * (b[1 - axis] - a[1 - axis])
                result.append((other, edge) if axis else (edge, other))
            if b_in:
                result.append(b)
        polygon = result
    return polygon
