import ast
import json
import socket

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.schemas import ROOT
from benchmark.run_benchmark import METHODS, run


@pytest.fixture
def local(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected external network access")

    # Windows initializes an asyncio loopback socketpair on entering TestClient.
    # Block every connection for the full duration of each application request.
    with TestClient(app) as client:
        monkeypatch.setattr(socket, "getaddrinfo", forbidden)
        monkeypatch.setattr(socket.socket, "connect", forbidden)
        monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
        monkeypatch.setattr(socket.socket, "sendto", forbidden)
        yield client


def test_full_offline_replay(local):
    health = local.get("/api/health").json()
    assert health["offline_capable"] and health["processing_hz"] == 10
    assert not health["site_surveyed"]
    assert len(local.get("/api/presets").json()) == 7
    config = {"faults": {"offline_mode": True}}
    result = local.post("/api/sim/run", json=config)
    assert result.status_code == 200
    frames = result.json()
    assert len(frames) == 72
    for i, f in enumerate(frames):
        assert f["tick"] == f["ground_truth"]["tick"] == i
        assert f["faults"]["offline_mode"]
        assert set(f["warnings"]) == set(METHODS)
        assert f["rider_blind"]["m1"] and f["rider_visibility"]["m1"]
        assert set(f["perception"]["blind_polygons"]) == {"approach", "kerb"}
    assert local.post("/api/sim/step", json={**config, "tick": 30}).json() == frames[30]
    assert frames[0]["predictions"] and frames[0]["reachable_zones"]
    last = frames[-1]["warnings"]
    assert last["chakshu"]["lead_s"] > last["line_of_sight"]["lead_s"] > 0
    assert any(p["hidden"] for f in frames for p in f["predictions"])
    assert any(f["warnings"]["chakshu"]["state"] != f["warnings"]["chakshu_no_unknown"]["state"]
               for f in frames)


def test_fault_injection_and_recovery(local):
    events = [{"tick": t, "faults": {"approach_sensor_dropped": down}}
              for t, down in [(3, True), (6, False)]]
    frames = local.post("/api/sim/run", json={"events": events}).json()
    states = [f["warnings"]["chakshu"]["state"] for f in frames]
    assert states[2] != "DEGRADED"
    assert states[3:7] == ["DEGRADED"] * 4
    assert states[7] != "DEGRADED"
    for preset in ("stale", "dropout"):
        f = local.post("/api/sim/step", json={"preset": preset, "tick": 14}).json()
        assert f["warnings"]["chakshu"]["state"] == "DEGRADED"
        assert not f["perception"]["tracks"] and not f["predictions"]
        assert f["perception"]["faults_detected"]


def test_websocket_live_fault(local):
    with local.websocket_connect("/ws/sim") as ws:
        ws.send_json({"preset": "stationary"})
        assert ws.receive_json()["tick"] == 0
        ws.send_json({"kerb_sensor_dropped": True})
        for _ in range(5):
            frame = ws.receive_json()
            if frame["faults"]["kerb_sensor_dropped"]:
                break
        assert frame["warnings"]["chakshu"]["state"] == "DEGRADED"


@pytest.mark.parametrize("payload", [{"tick": -1}, {"tick": 1000}, {"preset": "missing"},
                                     {"faults": {"night_glare": "true"}},
                                     {"faults": {"rain_intensity": 1.1}}, {"junk": True}])
def test_strict_inputs(local, payload):
    assert local.post("/api/sim/step", json=payload).status_code == 422


def test_benchmark_local_and_reproducible(local, tmp_path, monkeypatch):
    monkeypatch.setattr("backend.main.RESULTS", tmp_path)
    assert local.get("/api/benchmark/summary").status_code == 404
    report = run(8, 100, tmp_path)
    assert local.get("/api/benchmark/summary").json() == report
    other = local.post("/api/benchmark/run", json={"scenarios": 8, "seed": 100}).json()
    for group in ("nominal", "degraded"):
        for method in METHODS:
            for field, value in report[group][method].items():
                if "latency" not in field:
                    assert value == other[group][method][field]
    assert len((tmp_path / "benchmark_cases.csv").read_text().splitlines()) == 33
    assert json.loads((tmp_path / "benchmark_summary.json").read_text()) == report


def test_core_never_imports_simulation_or_labels():
    for path in (ROOT / "backend/core").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                assert all("simulation" not in n and "benchmark" not in n
                           and n not in {"Scene", "Actor"} for n in names)
