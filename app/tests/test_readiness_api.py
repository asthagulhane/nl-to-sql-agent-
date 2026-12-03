import sqlite3

from fastapi.testclient import TestClient

import app.main as main


def clear_api_keys(monkeypatch):
    for name in (
        "QUERYMIND_ADMIN_API_KEY",
        "QUERYMIND_ANALYST_API_KEY",
        "QUERYMIND_VIEWER_API_KEY",
        "QUERYMIND_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)


def make_database(path):
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE readiness_probe (id INTEGER)")
    connection.commit()
    connection.close()


def test_readiness_returns_ready_when_database_and_authentication_are_available(
    monkeypatch, tmp_path
):
    clear_api_keys(monkeypatch)
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "viewer-readiness-secret")
    database_path = tmp_path / "querymind.db"
    make_database(database_path)
    monkeypatch.setattr(main, "DATABASE_PATH", str(database_path))
    legacy_frontend = tmp_path / "index.html"
    legacy_frontend.write_text("<html>QueryMind</html>", encoding="utf-8")
    monkeypatch.setattr(main, "FRONTEND_PATH", legacy_frontend)
    monkeypatch.setattr(main, "FRONTEND_DIST_PATH", tmp_path / "missing-dist")

    response = TestClient(main.app).get("/ready")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["checks"] == {
        "authentication": True,
        "database": True,
        "frontend": True,
    }


def test_readiness_returns_service_unavailable_when_database_is_missing(
    monkeypatch, tmp_path
):
    clear_api_keys(monkeypatch)
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "viewer-readiness-secret")
    monkeypatch.setattr(main, "DATABASE_PATH", str(tmp_path / "missing.db"))

    response = TestClient(main.app).get("/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["database"] is False


def test_readiness_fails_closed_when_authentication_is_not_configured(
    monkeypatch, tmp_path
):
    clear_api_keys(monkeypatch)
    database_path = tmp_path / "querymind.db"
    make_database(database_path)
    monkeypatch.setattr(main, "DATABASE_PATH", str(database_path))

    response = TestClient(main.app).get("/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["authentication"] is False
