import csv
import io
import socket

import pytest
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture
def client(monkeypatch):
    with TestClient(app) as local:
        def blocked(*args, **kwargs):
            pytest.fail("external access")
        monkeypatch.setattr(socket, "getaddrinfo", blocked)
        monkeypatch.setattr(socket.socket, "connect", blocked)
        yield local


def test_sandbox(client):
    body = dict(moto_speed_kmh=36, reaction_time_s=1.5, decel_mps2=2,
                ped_speed_mps=1.25, bus_offset_m=4, night_glare=True)
    response = client.post("/api/sim/custom", json=body)
    assert response.status_code == 200
    assert client.post("/api/sim/custom", json=body).content == response.content
    f = response.json()[0]
    assert f["ground_truth"]["bus"][0] == -17
    assert f["ground_truth"]["actors"][0]["vx"] == 10
    assert f["ground_truth"]["actors"][1]["vy"] == 1.25
    assert f["stopping_distance_m"] == 40
    assert f["faults"]["night_glare"]


def test_braking_priority(client):
    first = client.post("/api/sim/custom", json={}).json()[0]
    assert first["warnings"]["chakshu"]["state"] == "CONFLICT"
    wet = client.post("/api/sim/custom", json={"decel_mps2": 1.5, "reaction_time_s": 3}).json()[0]
    assert wet["warnings"]["chakshu"]["state"] == "CRITICAL"
    assert wet["predictions"][0]["stopping_margin_m"] < 0


@pytest.mark.parametrize("key,val", [("moto_speed_kmh", 81), ("reaction_time_s", 0), ("bus_offset_m", -1),
                                     ("ped_speed_mps", 3), ("decel_mps2", 1), ("rain_intensity", 2)])
def test_custom_limits(client, key, val):
    assert client.post("/api/sim/custom", json={key: val}).status_code == 422


@pytest.mark.parametrize("outcome,count", [("hit",270),("miss",2),("late_warning",131),("false_warning",48)])
def test_saved_cases(client, outcome, count):
    params = dict(condition="nominal", method="chakshu", outcome=outcome, page_size=1)
    page = client.get("/api/benchmark/cases", params=params).json()
    assert page["total"] == count and len(page["items"]) == 1
    assert page != client.get("/api/benchmark/cases", params=dict(params, page=2)).json()
    assert page == client.get("/api/benchmark/cases", params=params).json()


def test_exact_replay(client):
    row = client.get("/api/benchmark/cases?method=without_unknown&sensor_drop=true&outcome=miss").json()["items"][0]
    assert row["condition"] == "degraded"
    url = f"/api/benchmark/case/{row['case_id']}/replay"
    frames = client.get(url).json()
    assert frames == client.get(url).json()
    assert frames[0]["ttc_s"] == row["collision_s"]
    assert all(f["warnings"]["chakshu"]["state"] == "DEGRADED" for f in frames)
    assert client.get("/api/benchmark/case/99999/replay").status_code == 404


@pytest.mark.parametrize("body", [{"custom":{"moto_speed_kmh": 25}}, {"case_id":0},
                                  {"preset":"bus_occluded","events":[{"tick":2,"faults":{"stale_packet_ms":800}}]}])
def test_export(client, body):
    url = "/api/sim/export"
    response = client.post(url, json=body)
    assert response.content == client.post(url, json=body).content
    data = response.json()
    assert data["transitions"] and "attachment" in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(client.post(url, json=dict(body,format="csv")).text)))
    assert len(rows) == len(data["decisions"])
    assert float(rows[0]["stopping_margin_m"]) == data["decisions"][0]["stopping_margin_m"]
    if "events" in body:
        assert data["fault_events"][0]["tick"] == 2
        assert rows[2]["state"] == "DEGRADED"
