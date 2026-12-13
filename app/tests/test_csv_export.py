import csv

from fastapi.testclient import TestClient

import app.main as main


def _configure_viewer(monkeypatch):
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "viewer-csv-test-key")
    monkeypatch.delenv("QUERYMIND_ADMIN_API_KEY", raising=False)
    monkeypatch.delenv("QUERYMIND_ANALYST_API_KEY", raising=False)
    monkeypatch.delenv("QUERYMIND_API_KEY", raising=False)
    monkeypatch.setattr(main, "log_audit_entry", lambda **kwargs: None)
    monkeypatch.setattr(
        main,
        "classify_request",
        lambda question: {"allowed": True, "category": "analytics"},
    )


def test_query_can_export_governed_results_as_excel_friendly_csv(monkeypatch):
    _configure_viewer(monkeypatch)

    def fake_generate_and_run(question, role="viewer", **kwargs):
        assert role == "viewer"
        return {
            "final_sql": "SELECT customer_name, note FROM demo",
            "results": [
                {
                    "customer_name": "Asha",
                    "note": "=HYPERLINK(\"https://example.invalid\",\"open\")",
                },
                {
                    "customer_name": "Ravi",
                    "note": "normal feedback",
                },
            ],
            "error": None,
            "attempts": [],
        }

    monkeypatch.setattr(main, "generate_and_run", fake_generate_and_run)
    response = TestClient(main.app).post(
        "/query?format=csv",
        headers={"X-API-Key": "viewer-csv-test-key"},
        json={"question": "Show customer feedback"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment; filename=\"querymind-results.csv\"" in response.headers[
        "content-disposition"
    ]
    parsed = list(csv.reader(response.text.lstrip("\ufeff").splitlines()))
    assert parsed[0] == ["customer_name", "note"]
    assert parsed[1][1].startswith("'=HYPERLINK")
    assert parsed[2][1] == "normal feedback"


def test_query_defaults_to_json_response(monkeypatch):
    _configure_viewer(monkeypatch)
    monkeypatch.setattr(
        main,
        "generate_and_run",
        lambda question, role="viewer", **kwargs: {
            "final_sql": "SELECT 1",
            "results": [{"value": 1}],
            "error": None,
            "attempts": [],
        },
    )

    response = TestClient(main.app).post(
        "/query",
        headers={"X-API-Key": "viewer-csv-test-key"},
        json={"question": "Show customer feedback"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["results"] == [{"value": 1}]
