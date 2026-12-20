"""Shared wire types. Road users are axis-aligned rectangles in metres."""
import json
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
SITE = json.loads((ROOT / "data/site_geometry.json").read_text(encoding="utf-8-sig"))
DT = 0.1
Point = tuple[float, float]
Box = tuple[float, float, float, float]
Interval = tuple[float, float]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False, frozen=True)


class Actor(StrictModel):
    id: str
    kind: Literal["motorcycle", "pedestrian"]
    x: float
    y: float
    vx: float
    vy: float
    length: float = Field(gt=0)
    width: float = Field(gt=0)


class Scene(StrictModel):
    tick: int = Field(ge=0)
    actors: list[Actor]
    bus: Box | None


class Detection(Actor):
    sigma: float = Field(ge=0)


class Packet(StrictModel):
    sensor: Literal["approach", "kerb"]
    tick: int
    heartbeat: bool
    detections: list[Detection]
    bus: Box | None
    rain_intensity: float = Field(default=0, ge=0, le=1)
    night_glare: bool = False


class Faults(StrictModel):
    rain_intensity: float = Field(default=0.0, ge=0, le=1)
    night_glare: bool = False
    kerb_sensor_dropped: bool = False
    approach_sensor_dropped: bool = False
    stale_packet_ms: int = Field(default=0, ge=0, le=60000)
    offline_mode: bool = False


class Region(StrictModel):
    box: Box
    status: Literal["OBSERVED_EMPTY", "OCCUPIED", "UNKNOWN"]


class State(StrEnum):
    MONITORING = "MONITORING"
    OCCLUDED = "OCCLUDED"
    CONFLICT = "CONFLICT"
    CRITICAL = "CRITICAL"
    DEGRADED = "DEGRADED"


class ReachableZone(StrictModel):
    actor_id: str
    kind: Literal["motorcycle", "pedestrian"]
    envelope: Box
    crossing_interval_s: Interval | None
    horizon_s: float


class Prediction(StrictModel):
    vehicle: str
    pedestrian: str
    t_v: Interval
    t_p: Interval
    overlap: Interval
    stopping_distance_m: float
    stopping_margin_m: float
    hidden: bool


class Warning(StrictModel):
    state: State
    first_warning_s: float | None
    lead_s: float | None


class Perception(StrictModel):
    packets: list[Packet]
    tracks: list[Detection]
    hidden_ids: list[str]
    regions: list[Region]
    blind_polygons: dict[str, list[Point]]
    faults_detected: list[str]


class Telemetry(StrictModel):
    tick: int
    time_s: float
    ground_truth: Scene
    ttc_s: float | None
    rider_visibility: dict[str, list[Point]]
    rider_blind: dict[str, list[Point]]
    perception: Perception
    reachable_zones: list[ReachableZone]
    predictions: list[Prediction]
    warnings: dict[str, Warning]
    faults: Faults


class FaultEvent(StrictModel):
    tick: int = Field(ge=0)
    faults: Faults


class CustomSimulation(Faults):
    """An offset moves the bus upstream. Explicit nested faults override flat fields."""
    moto_speed_kmh: float = Field(default=45., ge=20, le=80)
    bus_offset_m: float = Field(default=0., ge=0, le=10)
    ped_speed_mps: float = Field(default=.92, ge=.5, le=2.5)
    reaction_time_s: float = Field(default=2., ge=1, le=3)
    decel_mps2: float = Field(default=3., ge=1.5, le=5)
    seed: int = Field(default=2026, ge=0)
    faults: Faults = Field(default_factory=Faults)
    events: list[FaultEvent] = Field(default_factory=list, max_length=200)


class CustomFrame(Telemetry):
    reaction_time_s: float
    decel_mps2: float
    stopping_distance_m: float
    available_distance_m: float
    stopping_margin_m: float


Condition = Literal["nominal", "degraded"]
Outcome = Literal["hit", "miss", "false_warning", "late_warning"]
Method = Literal["chakshu", "line_of_sight", "presence", "without_unknown"]
ExportFormat = Literal["csv", "json"]


class CaseRow(StrictModel):
    case_id: int
    seed: int
    condition: Condition
    motion: str
    method: Method
    collision_s: float | None
    first_warning_s: float | None
    lead_s: float | None
    hit: bool
    late: bool
    false_warning: bool
    kerb_sensor_dropped: bool
    approach_sensor_dropped: bool
    stale_packet_ms: int
    night_glare: bool
    rain_intensity: float


class CasePage(StrictModel):
    items: list[CaseRow]
    total: int
    page: int
    page_size: int


class CustomAudit(StrictModel):
    custom: CustomSimulation
    format: ExportFormat = "json"


class CaseAudit(StrictModel):
    case_id: int = Field(ge=0)
    format: ExportFormat = "json"
