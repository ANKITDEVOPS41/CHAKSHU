"""Continuous time windows for expanding 2D rectangular footprints.

Each edge advances at constant measured velocity +/- a bounded drift rate.
Clipping linear inequalities gives entry and exit times without a lane grid.
"""

from backend.schemas import Box, Detection, Interval, ReachableZone, SITE

HORIZON = 6.0
CROSSING = tuple(SITE["crossing"])


def overlap(a: Interval | None, b: Interval | None) -> Interval | None:
    if a is None or b is None:
        return None
    start, end = max(a[0], b[0]), min(a[1], b[1])
    return (start, end) if start <= end else None


def _clip(window, gap, closing_speed):
    # gap <= closing_speed * t
    if closing_speed > 0:
        return max(window[0], gap / closing_speed), window[1]
    if closing_speed < 0:
        return window[0], min(window[1], gap / closing_speed)
    return window if gap <= 0 else (1., 0.)


def bounds(d: Detection):
    bike = d.kind == "motorcycle"
    growth = (0.12 if bike else 0.045) + 0.15 * d.sigma
    return (d.length / 2 + d.sigma, d.width / 2 + d.sigma,
            growth if bike else growth * .55, growth * .4 if bike else growth)


def window(d: Detection, box: Box) -> Interval | None:
    hx, hy, gx, gy = bounds(d)
    t = (0., HORIZON)
    for pos, velocity, half, spread, lo, hi in (
        (d.x, d.vx, hx, gx, box[0], box[2]),
        (d.y, d.vy, hy, gy, box[1], box[3]),
    ):
        t = _clip(t, lo - pos - half, velocity + spread)
        t = _clip(t, pos - half - hi, spread - velocity)
        if t[0] > t[1]:
            return None
    return t


def zone(d: Detection) -> ReachableZone:
    hx, hy, gx, gy = bounds(d)
    envelope = (
        d.x - hx + min(0., d.vx - gx) * HORIZON,
        d.y - hy + min(0., d.vy - gy) * HORIZON,
        d.x + hx + max(0., d.vx + gx) * HORIZON,
        d.y + hy + max(0., d.vy + gy) * HORIZON,
    )
    return ReachableZone(actor_id=d.id, kind=d.kind, envelope=envelope,
                         horizon_s=HORIZON, crossing_interval_s=window(d, CROSSING))


def pair_windows(v: Detection, p: Detection, zv: ReachableZone, zp: ReachableZone):
    """Clip to shared pavement, then require simultaneous pairwise intersection."""
    if overlap(zv.crossing_interval_s, zp.crossing_interval_s) is None:
        return None
    boxes = CROSSING, zv.envelope, zp.envelope
    common = (max(b[0] for b in boxes), max(b[1] for b in boxes),
              min(b[2] for b in boxes), min(b[3] for b in boxes))
    if common[0] > common[2] or common[1] > common[3]:
        return None
    tv, tp = window(v, common), window(p, common)
    t = overlap(tv, tp)
    if t is None:
        return None
    # Separate possible overlap of uncertainty envelopes from a predictive
    # alert. Require overlapping physical footprints along estimated motion.
    # At longer horizons demand penetration beyond velocity noise. Taper
    # this evidence threshold to zero for conflicts within one second.
    uncertainty = min(.30, .65 * (v.sigma + p.sigma) * max(0., t[0] - 1.))
    for delta, velocity, half in (
        (v.x - p.x, v.vx - p.vx, (v.length + p.length) / 2),
        (v.y - p.y, v.vy - p.vy, (v.width + p.width) / 2 - uncertainty),
    ):
        t = _clip(t, delta - half, -velocity)
        t = _clip(t, -delta - half, velocity)
        if t[0] > t[1]:
            return None
    return tv, tp, t
