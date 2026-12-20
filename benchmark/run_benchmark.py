"""Run locally with python benchmark/run_benchmark.py --scenarios 1000 --seed 2026."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.baselines.chakshu_no_unknown import NoUnknown
from backend.baselines.line_of_sight import line_of_sight
from backend.baselines.presence_based import presence
from backend.core.braking import deceleration
from backend.core.conflict_engine import Engine
from backend.schemas import DT, ROOT, SITE
from backend.simulation.physics_engine import frames
from backend.simulation.scenario_generator import generate
from backend.simulation.sensor_emulator import Sensors
from benchmark.ground_truth import first_impact, minimum_lead
from benchmark.metrics import score, summarize

RESULTS = ROOT / "results"
METHODS = ("chakshu", "line_of_sight", "presence", "chakshu_no_unknown")


def evaluate(scenario, samples):
    scenes = list(frames(scenario))
    impact = first_impact(scenes)
    collision = impact[0] if impact else None
    deadline = minimum_lead(impact[1], deceleration(scenario.faults.rain_intensity)) if impact else None
    sensors = Sensors(scenario.seed)
    system, ablation = Engine(), NoUnknown()
    states = {name: [] for name in METHODS}

    def measure(name, function, *args):
        start = perf_counter_ns()
        result = function(*args)
        elapsed = perf_counter_ns() - start
        samples[name].append(elapsed / 1_000_000)
        states[name].append(getattr(result, "state", result).value)

    for scene in scenes:
        tick = scene.tick
        if collision is not None and round(tick * DT, 9) >= collision:
            break
        packets = sensors.step(scene, scenario.faults)
        measure("line_of_sight", line_of_sight, scene)
        measure("presence", presence, tick, packets[1])
        # Alternate order to distribute shared static geometry cache warm-up.
        engines = [("chakshu", system), ("chakshu_no_unknown", ablation)]
        for name, engine in engines[::(-1 if tick % 2 else 1)]:
            measure(name, engine.step, tick, packets)
    return {name: score(values, collision, deadline) for name, values in states.items()}


def run(scenarios: int, seed: int, output: Path | None = RESULTS) -> dict:
    if scenarios <= 0:
        raise ValueError("Expected at least one scenario")
    cohorts = ("nominal", "degraded")
    timings = {group: defaultdict(list) for group in cohorts}
    buckets = defaultdict(list)
    rows = []
    for i, scenario in enumerate(generate(scenarios, seed)):
        group = "degraded" if scenario.degraded else "nominal"
        for method, scores in evaluate(scenario, timings[group]).items():
            row = dict(case=i, seed=scenario.seed, cohort=group, motion=scenario.name,
                       bus_present=scenario.bus_present, **scenario.faults.model_dump(),
                       method=method, **scores)
            rows.append(row)
            buckets[group, method].append(row)
    summary = {
        "scenarios": scenarios, "seed": seed, "processing_hz": int(1 / DT),
        "site_surveyed": SITE["surveyed"],
        "definitions": {
            "cohorts": "Degraded includes rain, glare, dropout or stale injection. Others are nominal.",
            "hit": "First CONFLICT or CRITICAL strictly before first physical contact, per crossing.",
            "false_warning_rate": "Alerted non-conflict cases / non-conflict cases.",
            "late_warning_rate": "Hits with lead < 2 + speed/(2*a_eff) / hits. a_eff = 3 - rain intensity.",
            "availability": "Fraction of evaluated frames outside DEGRADED.",
            "caution_fraction": "Fraction OCCLUDED or DEGRADED. Consecutive caution frames form one episode.",
            "latency": "Wall-clock ms per method call, excluding synthesis, scoring and serialization.",
            "window": "10 Hz ticks before first impact, or full trajectory for non-conflicts.",
            "null": "Undefined denominator or empty sample."
        },
    }
    for group in cohorts:
        summary[group] = {name: summarize(buckets[group, name], timings[group][name])
                          for name in METHODS}
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output) as directory:
            cases = Path(directory) / "benchmark_cases.csv"
            with cases.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            report = Path(directory) / "benchmark_summary.json"
            report.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            cases.replace(output / cases.name)
            report.replace(output / report.name)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    print(json.dumps(run(args.scenarios, args.seed), indent=2))
