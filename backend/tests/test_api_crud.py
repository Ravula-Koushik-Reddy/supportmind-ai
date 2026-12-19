"""Phase 3 tests for SQLite schema and FastAPI CRUD endpoints."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db as db_module
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    test_db = tmp_path / "test_supportmind.db"

    def _override_db():
        with db_module.get_db_connection(test_db) as conn:
            yield conn

    db_module.init_db(test_db)
    monkeypatch.setattr(db_module, "init_db", lambda db_path=None: None)
    app.dependency_overrides[db_module.db_dependency] = _override_db

    # Ensure health check also hits temp db
    orig_get_conn = db_module.get_db_connection
    monkeypatch.setattr(
        "app.main.get_db_connection",
        lambda db_path=None: orig_get_conn(test_db),
    )

    with TestClient(app) as tc:
        yield tc

    app.dependency_overrides.clear()


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database_ok"] is True
    assert body["shared_playbook_enabled"] is False
    assert "api_key" not in str(body).lower()


def test_customer_ticket_message_lifecycle(client: TestClient) -> None:
    # Create customer
    c_resp = client.post(
        "/api/customers",
        json={
            "name": "Meera Kulkarni",
            "company": "FinEdge Payments",
            "email": "meera@finedge.in",
            "plan_tier": "Enterprise",
        },
    )
    assert c_resp.status_code == 201
    customer = c_resp.json()
    assert customer["hindsight_bank_id"] == customer["id"]

    # Duplicate email rejected
    dup = client.post(
        "/api/customers",
        json={
            "name": "Meera Duplicate",
            "company": "FinEdge Payments",
            "email": "meera@finedge.in",
            "plan_tier": "Pro",
        },
    )
    assert dup.status_code == 409

    # Create 2 tickets -> interaction_number increments
    t1 = client.post(
        f"/api/customers/{customer['id']}/tickets",
        json={"subject": "Checkout ERR_3DS_TIMEOUT", "category": "billing"},
    )
    assert t1.status_code == 201
    assert t1.json()["interaction_number"] == 1

    t2 = client.post(
        f"/api/customers/{customer['id']}/tickets",
        json={"subject": "Webhook 502 error", "category": "webhooks"},
    )
    assert t2.status_code == 201
    assert t2.json()["interaction_number"] == 2

    # Add and fetch message
    ticket_id = t1.json()["id"]
    m_resp = client.post(
        f"/api/tickets/{ticket_id}/messages",
        json={"role": "customer", "content": "Payment timed out on Safari 18.2."},
    )
    assert m_resp.status_code == 201
    assert m_resp.json()["retained_flag"] is False

    msgs = client.get(f"/api/tickets/{ticket_id}/messages")
    assert msgs.status_code == 200
    assert len(msgs.json()) == 1

    # Update ticket status
    patch = client.patch(f"/api/tickets/{ticket_id}", json={"status": "resolved"})
    assert patch.status_code == 200
    assert patch.json()["status"] == "resolved"

    # Activity log endpoint returns empty list cleanly
    act = client.get(f"/api/customers/{customer['id']}/memory-activity")
    assert act.status_code == 200
    assert act.json() == []


def test_invalid_requests_return_clean_errors(client: TestClient) -> None:
    assert client.get("/api/customers/does_not_exist").status_code == 404
    assert client.get("/api/tickets/99999/messages").status_code == 404
    bad_email = client.post(
        "/api/customers",
        json={"name": "Bad", "company": "Co", "email": "not-an-email"},
    )
    assert bad_email.status_code == 400
