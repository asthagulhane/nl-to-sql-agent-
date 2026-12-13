import os
from fastapi.testclient import TestClient


def test_ops_ticket_lifecycle_and_role_controls(tmp_path, monkeypatch):
    # Configure auth before importing the app's security module.
    monkeypatch.setenv("QUERYMIND_ADMIN_API_KEY", "ops-admin-test-key")
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "ops-viewer-test-key")
    from app.app import operations
    from app.main import app

    monkeypatch.setattr(operations, "DB_PATH", tmp_path / "ops-test.db")
    operations.init_db()
    client = TestClient(app)
    admin = {"X-API-Key": "ops-admin-test-key"}
    viewer = {"X-API-Key": "ops-viewer-test-key"}

    overview = client.get("/api/ops/overview", headers=admin)
    assert overview.status_code == 200
    assert overview.json()["metrics"]["open_tickets"] >= 1

    created = client.post("/api/ops/tickets", headers=admin, json={
        "title": "Investigate delayed invoice notifications",
        "description": "Invoice notifications are delayed after successful payment confirmation.",
        "requester": "Billing Operations",
        "category": "Notifications",
        "priority": "P2",
        "service_id": "svc-payments",
        "team": "Platform",
    })
    assert created.status_code == 201
    ticket = created.json()
    assert ticket["status"] == "open"
    assert ticket["sla_state"] in {"on_track", "at_risk", "breached"}

    denied = client.post("/api/ops/tickets", headers=viewer, json={
        "title": "Viewer should not create work",
        "description": "This action must be rejected by server-side authorization.",
        "requester": "Read Only",
        "category": "Test",
        "priority": "P3",
        "service_id": "svc-payments",
        "team": "Platform",
    })
    assert denied.status_code == 403

    invalid = client.post(f"/api/ops/tickets/{ticket['id']}/transition", headers=admin,
                          json={"status": "resolved", "expected_version": 1})
    assert invalid.status_code == 422

    started = client.post(f"/api/ops/tickets/{ticket['id']}/transition", headers=admin,
                          json={"status": "in_progress", "expected_version": 1})
    assert started.status_code == 200
    assert started.json()["version"] == 2

    stale = client.post(f"/api/ops/tickets/{ticket['id']}/transition", headers=admin,
                        json={"status": "resolved", "expected_version": 1})
    assert stale.status_code == 409

    resolved = client.post(f"/api/ops/tickets/{ticket['id']}/transition", headers=admin,
                           json={"status": "resolved", "expected_version": 2})
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    detail = client.get(f"/api/ops/tickets/{ticket['id']}", headers=admin)
    assert detail.status_code == 200
    assert any(event["action"] == "ticket.status_changed" for event in detail.json()["activity"])


def test_ops_incident_ticket_link_and_reports(tmp_path, monkeypatch):
    monkeypatch.setenv("QUERYMIND_ADMIN_API_KEY", "ops-admin-test-key")
    from app.app import operations
    from app.main import app
    monkeypatch.setattr(operations, "DB_PATH", tmp_path / "ops-incidents.db")
    operations.init_db()
    client = TestClient(app)
    headers = {"X-API-Key": "ops-admin-test-key"}

    incident = client.post("/api/ops/incidents", headers=headers, json={
        "title": "Identity login error spike",
        "severity": "SEV-2",
        "impact": "Customers are intermittently unable to sign in to the application.",
        "owner": "Incident Commander",
        "service_id": "svc-identity",
    })
    assert incident.status_code == 201
    incident_id = incident.json()["id"]

    linked = client.post(f"/api/ops/incidents/{incident_id}/tickets", headers=headers,
                         json={"ticket_id": "OP-1041"})
    assert linked.status_code == 201
    duplicate = client.post(f"/api/ops/incidents/{incident_id}/tickets", headers=headers,
                            json={"ticket_id": "OP-1041"})
    assert duplicate.status_code == 409

    items = client.get("/api/ops/incidents", headers=headers).json()["items"]
    assert any(x["id"] == incident_id and "OP-1041" in x["ticket_ids"] for x in items)
    assert client.get("/api/ops/reports", headers=headers).status_code == 200


def test_triage_is_explainable_and_requires_human_approval(tmp_path, monkeypatch):
    monkeypatch.setenv("QUERYMIND_ADMIN_API_KEY", "ops-admin-test-key")
    monkeypatch.setenv("GROQ_API_KEY", "ci-placeholder-not-a-real-key")
    from app.app import operations, llm_service
    from app.main import app
    monkeypatch.setattr(llm_service, "client", None)
    monkeypatch.setattr(operations, "DB_PATH", tmp_path / "ops-triage.db")
    operations.init_db()
    client = TestClient(app)
    headers = {"X-API-Key": "ops-admin-test-key"}

    recommendation = client.post("/api/ops/tickets/OP-1042/triage", headers=headers)
    assert recommendation.status_code == 201
    data = recommendation.json()
    assert data["requires_human_approval"] is True
    assert data["suggested_priority"] in {"P1", "P2", "P3", "P4"}
    assert data["evidence"]
    assert data["status"] == "pending"

    before = client.get("/api/ops/tickets/OP-1042", headers=headers).json()
    assert before["ticket"]["priority"] == "P1"
    assert before["ticket"]["version"] == 1

    reviewed = client.post(
        f"/api/ops/tickets/OP-1042/triage/{data['id']}/review",
        headers=headers,
        json={"action": "accept", "expected_version": 1},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "accepted"
    assert reviewed.json()["ticket"]["version"] == 2


def test_viewer_cannot_generate_triage_and_activity_is_immutable(tmp_path, monkeypatch):
    monkeypatch.setenv("QUERYMIND_ADMIN_API_KEY", "ops-admin-test-key")
    monkeypatch.setenv("QUERYMIND_VIEWER_API_KEY", "ops-viewer-test-key")
    from app.app import operations
    from app.main import app
    monkeypatch.setattr(operations, "DB_PATH", tmp_path / "ops-audit.db")
    operations.init_db()
    client = TestClient(app)

    denied = client.post("/api/ops/tickets/OP-1042/triage", headers={"X-API-Key":"ops-viewer-test-key"})
    assert denied.status_code == 403

    with operations.connect() as db:
        event_id = db.execute("SELECT id FROM activity LIMIT 1").fetchone()["id"]
        try:
            db.execute("UPDATE activity SET detail='tampered' WHERE id=?", (event_id,))
            assert False, "Activity records must reject updates."
        except Exception as error:
            assert "append-only" in str(error)
