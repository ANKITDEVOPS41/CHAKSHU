"""Scenario-level alerts and frame-weighted service and caution metrics.

A miss is distinct from a late hit. Late-warning rate uses hits as denominator.
Availability measures time outside DEGRADED. A contiguous run of OCCLUDED
and/or DEGRADED counts as one general caution episode, never as an alert.
"""
import numpy as np

from backend.schemas import DT

ALERT = {"CONFLICT", "CRITICAL"}
CAUTION = {"OCCLUDED", "DEGRADED"}


def score(
    states: list[str], collision_s: float | None, stopping_lead_s: float | None = 2.0
) -> dict:
    """Score states from tick zero, excluding the impact and all later ticks."""
    conflict = collision_s is not None
    if conflict and stopping_lead_s is None:
        raise ValueError("Missing stopping lead for a physical conflict")
    first = None
    frames = caution = episodes = degraded = 0
    was_caution = False
    for i, state in enumerate(states):
        now = round(i * DT, 9)
        if conflict and now >= collision_s:
            break
        frames += 1
        if first is None and state in ALERT:
            first = now
        is_caution = state in CAUTION
        episodes += is_caution and not was_caution
        caution += is_caution
        degraded += state == "DEGRADED"
        was_caution = is_caution

    hit = conflict and first is not None
    lead = round(collision_s - first, 9) if hit else None
    return {
        "collision_s": collision_s,
        "first_warning_s": first,
        "lead_s": lead,
        "stopping_lead_s": stopping_lead_s if conflict else None,
        "hit": hit,
        "false_warning": not conflict and first is not None,
        "late": hit and lead < stopping_lead_s,
        "frames": frames,
        "degraded_frames": degraded,
        "caution_frames": caution,
        "caution_episodes": episodes,
    }


def _rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def _percentiles(values, q):
    if not values:
        return None, None
    return tuple(round(float(x), 6) for x in np.percentile(values, q))


def summarize(rows: list[dict], latencies_ms: list[float]) -> dict:
    """Aggregate one method and cohort. Undefined statistics are JSON null."""
    def total(key):
        return sum(row[key] for row in rows)

    conflicts = sum(r["collision_s"] is not None for r in rows)
    hits, false, late = total("hit"), total("false_warning"), total("late")
    frames, caution = total("frames"), total("caution_frames")
    leads = [r["lead_s"] for r in rows if r["hit"]]
    median, lower = _percentiles(leads, [50, 25])
    p50, p95 = _percentiles(latencies_ms, [50, 95])
    return {
        "scenarios": len(rows),
        "conflicts": conflicts,
        "hits": hits,
        "misses": conflicts - hits,
        "false_warnings": false,
        "late_warnings": late,
        "conflict_recall": _rate(hits, conflicts),
        "false_warning_rate": _rate(false, len(rows) - conflicts),
        "late_warning_rate": _rate(late, hits),
        "median_lead_s": median,
        "p25_lead_s": lower,
        "p50_latency_ms": p50,
        "p95_latency_ms": p95,
        "availability": _rate(frames - total("degraded_frames"), frames),
        "caution_fraction": _rate(caution, frames),
        "caution_episodes": total("caution_episodes"),
        "caution_seconds": round(caution * DT, 6),
        "frames": frames,
    }
