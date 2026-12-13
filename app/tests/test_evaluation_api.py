import json

from fastapi.testclient import TestClient

import app.main as main


def configure_api_keys(monkeypatch):
    monkeypatch.setenv("QUERYMIND_ADMIN_API_KEY", "admin-evaluation-secret")
    monkeypatch.setenv("QUERYMIND_ANALYST_API_KEY", "analyst-evaluation-secret")
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "viewer-evaluation-secret")
    monkeypatch.delenv("QUERYMIND_API_KEY", raising=False)


def test_evaluation_report_requires_authentication(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    monkeypatch.setattr(main, "REGRESSION_RESULTS_PATH", tmp_path / "results.json")

    response = TestClient(main.app).get("/api/evaluation/latest")

    assert response.status_code == 401


def test_evaluation_report_is_admin_only(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    monkeypatch.setattr(main, "REGRESSION_RESULTS_PATH", tmp_path / "results.json")
    client = TestClient(main.app)

    for api_key in ("viewer-evaluation-secret", "analyst-evaluation-secret"):
        response = client.get(
            "/api/evaluation/latest",
            headers={"X-API-Key": api_key},
        )
        assert response.status_code == 403


def test_evaluation_report_returns_unavailable_when_no_run_exists(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    monkeypatch.setattr(main, "REGRESSION_RESULTS_PATH", tmp_path / "missing.json")

    response = TestClient(main.app).get(
        "/api/evaluation/latest",
        headers={"X-API-Key": "admin-evaluation-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "available": False,
        "summary": None,
        "results": [],
    }


def test_admin_receives_latest_sanitized_evaluation_report(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    report_path = tmp_path / "results.json"
    monkeypatch.setattr(main, "REGRESSION_RESULTS_PATH", report_path)
    report_path.write_text(
        json.dumps({
            "generated_at": "2026-12-03T10:00:00+00:00",
            "summary": {"total": 2, "passed": 1, "failed": 1, "pass_rate": 50.0},
            "by_dataset": {"hr": {"total": 1, "passed": 1, "failed": 0, "pass_rate": 100.0}},
            "results": [
                {
                    "id": "REG-001",
                    "dataset_id": "hr",
                    "description": "Basic query",
                    "question": "Show employees",
                    "role": "admin",
                    "expectation_type": "sql_result_equivalence",
                    "passed": True,
                    "reason": "Results matched",
                    "latency_seconds": 0.42,
                    "confidence": 9,
                    "generated_sql": "SELECT name FROM employees",
                    "attempts": [{"internal": "detail"}],
                }
            ],
        }),
        encoding="utf-8",
    )

    response = TestClient(main.app).get(
        "/api/evaluation/latest",
        headers={"X-API-Key": "admin-evaluation-secret"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is True
    assert payload["summary"]["pass_rate"] == 50.0
    assert payload["by_dataset"]["hr"]["pass_rate"] == 100.0
    assert payload["results"][0]["id"] == "REG-001"
    assert payload["results"][0]["dataset_id"] == "hr"
    assert "generated_sql" not in payload["results"][0]
    assert "attempts" not in payload["results"][0]


def test_invalid_evaluation_report_returns_server_error(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    report_path = tmp_path / "results.json"
    monkeypatch.setattr(main, "REGRESSION_RESULTS_PATH", report_path)
    report_path.write_text("{invalid json", encoding="utf-8")

    response = TestClient(main.app).get(
        "/api/evaluation/latest",
        headers={"X-API-Key": "admin-evaluation-secret"},
    )

    assert response.status_code == 500
