"""Request-local sandbox, saved benchmark selection and offline audit rendering."""
import csv
import io
import json
from dataclasses import replace
from math import ceil, hypot
from pathlib import Path

from fastapi import HTTPException, Response

from backend.core.braking import deceleration, stopping_distance
from backend.core.conflict_engine import Engine
from backend.core.safety_state import SafetyState
from backend.schemas import (
    DT, SITE, CasePage, CaseRow, Condition, CustomSimulation, ExportFormat, Faults,
    Method, Outcome, Packet, Scene, State, Telemetry,
)
from backend.simulation.scenario_generator import Scenario, make_scenario, trial


def custom_scenario(config: CustomSimulation) -> Scenario:
    base = make_scenario("bus_occluded", config.seed)
    speed = config.moto_speed_kmh / 3.6
    # Cover the same approach distance at every speed, including slower riders.
    ticks = ceil(base.ticks * base.speed / speed)
    if any(event.tick >= ticks for event in config.events):
        raise HTTPException(422, "Event tick outside custom scenario")
    flat = config.model_dump(include=set(Faults.model_fields))
    faults = Faults(**(flat | config.faults.model_dump(exclude_unset=True)))
    return replace(base, name="custom", ticks=ticks, speed=speed,
                   walking_speed=config.ped_speed_mps, faults=faults)


def shift_bus(scene: Scene, offset: float) -> Scene:
    if scene.bus is None or not offset:
        return scene
    left, bottom, right, top = scene.bus
    return scene.model_copy(update={"bus": (left - offset, bottom, right - offset, top)})


class SandboxEngine:
    """Apply user-selected braking to the same sensor-driven conflict predictions.

    The sandbox has one approaching motorcycle. Re-evaluate priority before
    applying hysteresis so the standard braking model cannot hold a critical
    warning after the custom margin becomes positive.
    """
    def __init__(self, config: CustomSimulation, model_unknown: bool):
        self.engine = Engine(model_unknown=model_unknown)
        self.safety = SafetyState()
        self.reaction = config.reaction_time_s
        self.decel = config.decel_mps2
        self.model_unknown = model_unknown

    def step(self, tick: int, packets: tuple[Packet, Packet]):
        decision = self.engine.step(tick, packets)
        if decision.reasons:
            # The engine already withholds predictions on the first fresh tick.
            self.safety.update(State.MONITORING if decision.reasons == ["recovery_pending"]
                               else State.DEGRADED)
            return decision
        candidate = State.MONITORING
        speeds = {d.id: hypot(d.vx, d.vy) for d in decision.tracks if d.kind == "motorcycle"}
        stops = {key: stopping_distance(v, self.reaction, self.decel) for key, v in speeds.items()}
        if self.model_unknown and any(r.status == "UNKNOWN" for r in decision.regions):
            for zone in decision.zones:
                if zone.kind == "motorcycle" and zone.crossing_interval_s:
                    horizon = self.reaction + stops[zone.actor_id] / max(speeds[zone.actor_id], .1)
                    if zone.crossing_interval_s[0] <= horizon:
                        candidate = State.OCCLUDED
        if decision.predictions:
            candidate = State.CONFLICT
            for index, p in enumerate(decision.predictions):
                stop = stops[p.vehicle]
                margin = speeds[p.vehicle] * p.t_v[0] - stop
                decision.predictions[index] = p.model_copy(update={
                    "stopping_distance_m": stop, "stopping_margin_m": margin,
                })
                if margin <= 0 and not p.hidden:
                    candidate = State.CRITICAL
        decision.state = self.safety.update(candidate)
        return decision


def ruler(frame: Telemetry, config: CustomSimulation | None = None) -> dict:
    """Scene reference only. The engine's sensor margins stay in predictions."""
    bike = next(a for a in frame.ground_truth.actors if a.kind == "motorcycle")
    reaction = config.reaction_time_s if config else 2.
    decel = config.decel_mps2 if config else deceleration(frame.faults.rain_intensity)
    stop = stopping_distance(hypot(bike.vx, bike.vy), reaction, decel)
    available = max(0., SITE["crossing"][0] - bike.x - bike.length / 2)
    return dict(reaction_time_s=reaction, decel_mps2=decel, stopping_distance_m=stop,
                available_distance_m=available, stopping_margin_m=available - stop)


def saved_rows(results: Path):
    path = results / "benchmark_cases.csv"
    if not path.is_file():
        raise HTTPException(404, "Saved benchmark cases unavailable")
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def case_scenario(results: Path, case_id: int) -> Scenario:
    for row in saved_rows(results):
        if int(row["case"]) == case_id:
            return trial(int(row["seed"]))
    raise HTTPException(404, "Unknown benchmark case")


def case_page(results: Path, condition: Condition | None, method: Method | None,
              outcome: Outcome | None, sensor_drop: bool | None, page: int, size: int) -> CasePage:
    start = (page - 1) * size
    total = 0
    items = []
    for row in saved_rows(results):
        name = "without_unknown" if row["method"] == "chakshu_no_unknown" else row["method"]
        if (condition and row["cohort"] != condition) or (method and name != method):
            continue
        kerb = row["kerb_sensor_dropped"] == "True"
        approach = row["approach_sensor_dropped"] == "True"
        if sensor_drop is not None and (kerb or approach) != sensor_drop:
            continue
        hit = row["hit"] == "True"
        late = row["late"] == "True"
        false_warning = row["false_warning"] == "True"
        if outcome and not {
            "hit": hit, "miss": bool(row["collision_s"]) and not hit,
            "late_warning": late, "false_warning": false_warning,
        }[outcome]:
            continue
        if start <= total < start + size:
            times = {key: float(row[key]) if row[key] else None
                     for key in ("collision_s", "first_warning_s", "lead_s")}
            items.append(CaseRow(
                case_id=int(row["case"]), seed=int(row["seed"]), condition=row["cohort"],
                motion=row["motion"], method=name, hit=hit, late=late, false_warning=false_warning,
                kerb_sensor_dropped=kerb, approach_sensor_dropped=approach,
                stale_packet_ms=int(row["stale_packet_ms"]), night_glare=row["night_glare"] == "True",
                rain_intensity=float(row["rain_intensity"]), **times,
            ))
        total += 1
    return CasePage(items=items, total=total, page=page, page_size=size)


def audit_download(stream, source: str, seed: int, fmt: ExportFormat,
                   custom: CustomSimulation | None = None) -> Response:
    """Log elapsed simulation time. Never introduce wall-clock or random identifiers."""
    decisions, transitions, events = [], [], []
    previous = None
    faults = Faults().model_dump()
    errors = []
    for frame in stream:
        stamp = dict(tick=frame.tick, time_s=frame.time_s)
        state = frame.warnings["chakshu"].state.value
        changed = state != previous
        if changed:
            transitions.append(dict(**stamp, previous=previous, state=state))
        active = frame.faults.model_dump()
        delta = {key: v for key, v in active.items() if faults[key] != v}
        detected = frame.perception.faults_detected
        if delta or detected != errors:
            events.append(dict(**stamp, changes=delta, faults_detected=detected))
        row = dict(**stamp, state=state, previous_state=previous, transition=changed,
                   ttc_s=frame.ttc_s, **ruler(frame, custom),
                   prediction_margin_m=min((p.stopping_margin_m for p in frame.predictions),
                                           default=None),
                   faults_detected=detected, fault_changes=delta, **active)
        for packet in frame.perception.packets:
            row[f"{packet.sensor}_age_ms"] = round((frame.tick - packet.tick) * DT * 1000)
            row[f"{packet.sensor}_heartbeat"] = packet.heartbeat
        for name, warning in frame.warnings.items():
            row[f"{name}_state"] = warning.state.value
        decisions.append(row)
        previous, faults, errors = state, active, detected
    metadata = dict(source=source, seed=seed, processing_hz=int(1 / DT))
    if custom:
        metadata.update(custom.model_dump(include={"moto_speed_kmh", "ped_speed_mps", "bus_offset_m"}))
    headers = {"Content-Disposition": f'attachment; filename="chakshu-{source}-audit.{fmt}"'}
    if fmt == "json":
        body = dict(**metadata, decisions=decisions, transitions=transitions, fault_events=events)
        return Response(json.dumps(body, indent=2, allow_nan=False), media_type="application/json",
                        headers=headers)
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=[*metadata, *decisions[0]])
    writer.writeheader()
    for row in decisions:
        writer.writerow({**metadata, **row, "faults_detected": " | ".join(row["faults_detected"]),
                         "fault_changes": json.dumps(row["fault_changes"])})
    return Response(out.getvalue(), media_type="text/csv", headers=headers)
