from fastapi.testclient import TestClient

import app.main as main


def configure_api_keys(monkeypatch):
    monkeypatch.setenv("QUERYMIND_ADMIN_API_KEY", "admin-test-secret")
    monkeypatch.setenv("QUERYMIND_ANALYST_API_KEY", "analyst-test-secret")
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "viewer-test-secret")
    monkeypatch.delenv("QUERYMIND_API_KEY", raising=False)


def test_audit_endpoint_requires_authentication(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    monkeypatch.setattr(main, "AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))

    response = TestClient(main.app).get("/api/audit")

    assert response.status_code == 401


def test_audit_endpoint_is_admin_only(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    monkeypatch.setattr(main, "AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    client = TestClient(main.app)

    for api_key in ("viewer-test-secret", "analyst-test-secret"):
        response = client.get(
            "/api/audit",
            headers={"X-API-Key": api_key},
        )
        assert response.status_code == 403


def test_admin_receives_recent_valid_audit_events(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(main, "AUDIT_LOG_PATH", str(audit_path))
    audit_path.write_text(
        '{"request_id":"old","question":"old question","success":true}\n'
        'not valid json\n'
        '{"request_id":"new","question":"new question","success":false}\n',
        encoding="utf-8",
    )

    response = TestClient(main.app).get(
        "/api/audit?limit=1",
        headers={"X-API-Key": "admin-test-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "events": [
            {
                "request_id": "new",
                "question": "new question",
                "success": False,
            }
        ],
        "count": 1,
    }


def test_admin_receives_empty_audit_when_log_does_not_exist(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    monkeypatch.setattr(
        main,
        "AUDIT_LOG_PATH",
        str(tmp_path / "missing-audit.jsonl"),
    )

    response = TestClient(main.app).get(
        "/api/audit",
        headers={"X-API-Key": "admin-test-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {"events": [], "count": 0}

def test_audit_endpoint_retains_only_requested_number_of_valid_events(monkeypatch, tmp_path):
    configure_api_keys(monkeypatch)
    audit_path = tmp_path / "large-audit.jsonl"
    monkeypatch.setattr(main, "AUDIT_LOG_PATH", str(audit_path))
    audit_path.write_text(
        "".join(
            '{"request_id":"%s","success":true}\n' % index
            for index in range(2500)
        ),
        encoding="utf-8",
    )

    response = TestClient(main.app).get(
        "/api/audit?limit=2",
        headers={"X-API-Key": "admin-test-secret"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert [event["request_id"] for event in response.json()["events"]] == [
        "2499",
        "2498",
    ]
