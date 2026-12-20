"""Local 10 Hz replay API. The simulator and retrospective labels stay outside core."""
import asyncio
import json
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException, Query, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field, ValidationError, model_validator

from backend import __version__
from backend.baselines.chakshu_no_unknown import NoUnknown
from backend.baselines.line_of_sight import line_of_sight
from backend.baselines.presence_based import presence
from backend.core.conflict_engine import Engine
from backend.core.occlusion import shadow, visibility
from backend.schemas import (
    DT, SITE, CaseAudit, CasePage, Condition, CustomAudit, CustomFrame, CustomSimulation,
    ExportFormat, FaultEvent, Faults, Method, Outcome, Perception, StrictModel, Telemetry, Warning,
)
from backend.simulation.physics_engine import frames
from backend.simulation.scenario_generator import PRESETS, Scenario, make_scenario
from backend.simulation.sensor_emulator import Sensors
from backend.workbench import (
    SandboxEngine, audit_download, case_page, case_scenario, custom_scenario, ruler, shift_bus,
)
from benchmark.ground_truth import first_conflict, time_to_collision
from benchmark.metrics import ALERT
from benchmark.run_benchmark import RESULTS, run

# No CDN-backed documentation pages. The local OpenAPI schema remains available.
app = FastAPI(title="CHAKSHU", version=__version__, docs_url=None, redoc_url=None)
benchmark_lock = Lock()


class Simulation(StrictModel):
    preset: str = "bus_occluded"
    seed: int = Field(default=2026, ge=0)
    faults: Faults = Field(default_factory=Faults)
    events: list[FaultEvent] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_scenario(self):
        if self.preset not in PRESETS:
            raise ValueError("Unknown preset. See GET /api/presets")
        count = make_scenario(self.preset, self.seed).ticks
        if any(event.tick >= count for event in self.events):
            raise ValueError("Event tick outside scenario")
        return self


class Step(Simulation):
    tick: int = Field(default=0, ge=0)


class PresetAudit(Simulation):
    format: ExportFormat = "json"


class BenchmarkRequest(StrictModel):
    scenarios: int = Field(default=100, ge=1, le=1000)
    seed: int = Field(default=2026, ge=0)


def patch(base: Faults, changes: Faults) -> Faults:
    return base.model_copy(update=changes.model_dump(exclude_unset=True))


class Replay:
    def __init__(self, config: Simulation | CustomSimulation | Scenario):
        if isinstance(config, CustomSimulation):
            scenario = custom_scenario(config)
        elif isinstance(config, Scenario):
            scenario = config
        else:
            scenario = make_scenario(config.preset, config.seed)
        self.scenes = list(frames(scenario))
        if isinstance(config, CustomSimulation):
            self.scenes = [shift_bus(scene, config.bus_offset_m) for scene in self.scenes]
            self.engine = SandboxEngine(config, model_unknown=True)
            self.ablation = SandboxEngine(config, model_unknown=False)
        else:
            self.engine = Engine()
            self.ablation = NoUnknown()
        self.collision = first_conflict(self.scenes)
        self.faults = (patch(scenario.faults, config.faults) if isinstance(config, Simulation)
                       else scenario.faults)
        self.events = [] if isinstance(config, Scenario) else config.events
        self.sensors = Sensors(scenario.seed)
        self.first = {}

    def stream(self):
        for scene in self.scenes:
            tick = scene.tick
            now = round(tick * DT, 9)
            for event in self.events:
                if event.tick == tick:
                    self.faults = patch(self.faults, event.faults)
            packets = self.sensors.step(scene, self.faults)
            decision = self.engine.step(tick, packets)
            states = {
                "chakshu": decision.state,
                "line_of_sight": line_of_sight(scene),
                "presence": presence(tick, packets[1]),
                "chakshu_no_unknown": self.ablation.step(tick, packets).state,
            }
            warnings = {}
            for name, state in states.items():
                if state in ALERT:
                    self.first.setdefault(name, now)
                first = self.first.get(name)
                lead = (round(self.collision - first, 9) if first is not None
                        and self.collision is not None and first < self.collision else None)
                warnings[name] = Warning(state=state, first_warning_s=first, lead_s=lead)

            riders = {a.id: (a.x, a.y) for a in scene.actors if a.kind == "motorcycle"}
            perception = Perception(
                packets=list(packets), tracks=decision.tracks, regions=decision.regions,
                faults_detected=decision.reasons, hidden_ids=decision.hidden_ids,
                blind_polygons={p.sensor: shadow(SITE["mounts"][p.sensor], p.bus) for p in packets},
            )
            yield Telemetry(
                tick=tick, time_s=now, ground_truth=scene,
                ttc_s=time_to_collision(self.collision, now),
                rider_visibility={key: visibility(pos, scene.bus) for key, pos in riders.items()},
                rider_blind={key: shadow(pos, scene.bus) for key, pos in riders.items()},
                perception=perception, reachable_zones=decision.zones,
                predictions=decision.predictions, warnings=warnings, faults=self.faults,
            )


@app.get("/api/health")
def health():
    return {"status": "ok", "offline_capable": True, "processing_hz": int(1 / DT),
            "version": __version__, "site_surveyed": SITE["surveyed"]}


@app.get("/api/presets")
def presets():
    return [{"id": key, "name": label, "ticks": make_scenario(key).ticks}
            for key, label in PRESETS.items()]


@app.post("/api/sim/run")
def simulate(config: Simulation) -> list[Telemetry]:
    """One synchronized frame per tick, including the physical scene and four methods."""
    return list(Replay(config).stream())


@app.post("/api/sim/step")
def step(config: Step) -> Telemetry:
    """Rebuild causal history so seeking to a tick matches sequential replay."""
    replay = Replay(config)
    if config.tick >= len(replay.scenes):
        raise HTTPException(422, "Tick outside scenario")
    return next(frame for frame in replay.stream() if frame.tick == config.tick)


@app.websocket("/ws/sim")
async def live(socket: WebSocket):
    """Send a Simulation object to begin. Send partial Faults objects during replay."""
    await socket.accept()
    try:
        replay = Replay(Simulation.model_validate_json(await socket.receive_text()))
        loop = asyncio.get_running_loop()
        deadline = loop.time()
        for frame in replay.stream():
            await socket.send_text(frame.model_dump_json())
            deadline += DT
            while (remaining := deadline - loop.time()) > 0:
                try:
                    message = await asyncio.wait_for(socket.receive_text(), remaining)
                except asyncio.TimeoutError:
                    break
                replay.faults = patch(replay.faults, Faults.model_validate_json(message))
        await socket.close()
    except ValidationError as exc:
        await socket.close(code=1008, reason=exc.errors()[0]["type"])
    except WebSocketDisconnect:
        pass


@app.get("/api/benchmark/summary")
def summary():
    path = RESULTS / "benchmark_summary.json"
    if not path.exists():
        raise HTTPException(404, "Run the full benchmark first")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/benchmark/run")
def benchmark(config: BenchmarkRequest = BenchmarkRequest()):
    """Subsets return a report in memory. Only full runs replace the saved report."""
    if not benchmark_lock.acquire(blocking=False):
        raise HTTPException(409, "Benchmark already running")
    try:
        return run(config.scenarios, config.seed, RESULTS if config.scenarios == 1000 else None)
    finally:
        benchmark_lock.release()


@app.post("/api/sim/custom")
def sandbox(config: CustomSimulation) -> list[CustomFrame]:
    """Replay a custom approach with an upstream bus offset and effective deceleration."""
    return [CustomFrame(**dict(frame), **ruler(frame, config)) for frame in Replay(config).stream()]


@app.get("/api/benchmark/cases")
def cases(condition: Condition | None = None, method: Method | None = None,
          outcome: Outcome | None = None, sensor_drop: bool | None = None,
          page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=100)) -> CasePage:
    """Select saved case-method rows. Late warnings are a subset of hits."""
    return case_page(RESULTS, condition, method, outcome, sensor_drop, page, page_size)


@app.get("/api/benchmark/case/{case_id}/replay")
def replay_case(case_id: int) -> list[Telemetry]:
    """Recreate all frames from the saved per-case seed, including post-impact frames."""
    return list(Replay(case_scenario(RESULTS, case_id)).stream())


@app.post("/api/sim/export")
def export_audit(config: PresetAudit | CustomAudit | CaseAudit) -> Response:
    """Download the chosen preset, sandbox run or saved benchmark case."""
    if isinstance(config, CaseAudit):
        scenario = case_scenario(RESULTS, config.case_id)
        return audit_download(Replay(scenario).stream(), f"case-{config.case_id}",
                              scenario.seed, config.format)
    if isinstance(config, CustomAudit):
        return audit_download(Replay(config.custom).stream(), "custom", config.custom.seed,
                              config.format, config.custom)
    return audit_download(Replay(config).stream(), config.preset, config.seed, config.format)


def mount_frontend(application: FastAPI, directory: Path) -> None:
    """Serve a built local UI after the API routes, when a frontend is present."""
    directory = directory.resolve()
    index = directory / "index.html"
    if not index.is_file():
        return

    assets = directory / "assets"
    if assets.is_dir():
        application.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")

    @application.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    @application.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend(path: str = ""):
        # Never return an HTML page for an unknown API or websocket endpoint.
        if "\0" in path or path.split("/", 1)[0] in {"api", "ws", "assets"}:
            raise HTTPException(status_code=404, detail="Not Found")
        try:
            candidate = (directory / path).resolve()
        except (OSError, RuntimeError, ValueError):
            raise HTTPException(status_code=404, detail="Not Found") from None
        if not candidate.is_relative_to(directory):
            raise HTTPException(status_code=404, detail="Not Found")
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index)


mount_frontend(app, Path(__file__).resolve().parents[1] / "frontend" / "dist")
