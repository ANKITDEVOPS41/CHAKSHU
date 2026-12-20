"""Check standalone built-frontend hosting without requiring a frontend build."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.main import mount_frontend


def test_absent_frontend_leaves_api_only(tmp_path):
    app = FastAPI()
    mount_frontend(app, tmp_path / "missing")
    with TestClient(app) as client:
        assert client.get("/").status_code == 404


def test_built_frontend_and_spa_routes_preserve_api_boundaries(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>CHAKSHU</html>", encoding="utf-8")
    (dist / "eye.svg").write_text("<svg/>", encoding="utf-8")
    (dist / "assets" / "main.js").write_text("export {}", encoding="utf-8")
    app = FastAPI()

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    mount_frontend(app, dist)
    with TestClient(app) as client:
        assert client.get("/").text == "<html>CHAKSHU</html>"
        head = client.head("/")
        assert head.status_code == 200 and not head.content
        assert client.get("/workbench/case/1").text == "<html>CHAKSHU</html>"
        assert client.get("/eye.svg").text == "<svg/>"
        assert client.get("/assets/main.js").text == "export {}"
        assert client.get("/assets/missing.js").status_code == 404
        assert client.get("/api/health").json() == {"status": "ok"}
        for path in ("/api", "/api/unknown", "/ws", "/ws/unknown"):
            assert client.get(path).status_code == 404
        assert client.post("/unknown").status_code == 405


def test_rejects_path_escape(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("app", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("outside", encoding="utf-8")
    app = FastAPI()
    mount_frontend(app, dist)
    with TestClient(app) as client:
        for path in ("/%2e%2e/secret.txt", "/%00"):
            response = client.get(path)
            assert response.status_code == 404
            assert "outside" not in response.text
