import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.core.admin_auth import require_admin
from backend.app.models.entities import (
    User,
    ModelVersion,
    DomainPolicy,
)

ADMIN = "/api/v1/admin"


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    Session = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    metrics = json.loads(
        Path("models/final_metrics.json").read_text(
            encoding="utf-8"
        )
    )

    with Session() as db:
        db.add_all([
            User(
                email="demo@phishguard.example",
                role="user",
            ),
            DomainPolicy(
                domain="example.com",
                policy="allow",
            ),
            DomainPolicy(
                domain="blocked-phishing.example",
                policy="block",
            ),
            ModelVersion(
                version="0.2.0",
                artifact_path="models/final.joblib",
                metrics=metrics,
                threshold=0.5,
                is_active=True,
            ),
        ])
        db.commit()

    def override_db():
        with Session() as db:
            yield db

    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_db

    try:
        with TestClient(app, headers={"X-API-Key": __import__("os").environ["PREDICTION_API_KEY"]}) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)
        engine.dispose()


@pytest.fixture
def admin(client):
    app.dependency_overrides[require_admin] = lambda: None
    return client


def predict(client, url):
    response = client.post(
        "/api/v1/predict",
        json={"url": url},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_admin_missing_key(client):
    response = client.get(f"{ADMIN}/dashboard")
    assert response.status_code in (401, 403)


def test_admin_invalid_key(client):
    response = client.get(
        f"{ADMIN}/dashboard",
        headers={"X-Admin-Key": "invalid-test-key"},
    )
    assert response.status_code in (401, 403)


def test_dashboard(admin):
    response = admin.get(f"{ADMIN}/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert data["total_checks"] == 0
    assert data["allowlist_count"] == 1
    assert data["blocklist_count"] == 1
    assert data["active_model"] == "0.2.0"


def test_prediction_history(admin):
    result = predict(
        admin,
        "https://blocked-phishing.example/login",
    )

    response = admin.get(f"{ADMIN}/history")
    assert response.status_code == 200

    record = response.json()[0]

    assert record["id"] == result["check_id"]
    assert record["verdict"] == "phishing"
    assert record["decision_source"] == "blocklist"
    assert record["phishing_score"] is None
    assert record["user"] == "demo@phishguard.example"
    assert record["created_at"]
    assert len(record["reasons"]) >= 2


def test_history_privacy(admin):
    predict(
        admin,
        "https://example.com/private?token=test-secret#fragment",
    )

    record = admin.get(
        f"{ADMIN}/history"
    ).json()[0]

    assert record["url"] == "https://example.com"
    assert "test-secret" not in record["url"]
    assert "/private" not in record["url"]


def test_history_filter(admin):
    predict(admin, "https://example.com")
    predict(admin, "https://blocked-phishing.example")

    response = admin.get(
        f"{ADMIN}/history",
        params={"verdict": "phishing"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["verdict"] == "phishing"


def test_history_invalid_pagination(admin):
    response = admin.get(
        f"{ADMIN}/history",
        params={"limit": 501},
    )
    assert response.status_code == 422


def test_create_policy(admin):
    response = admin.post(
        f"{ADMIN}/policies",
        json={
            "domain": "integration-test.example",
            "policy": "block",
            "reason": "Automated test",
        },
    )

    assert response.status_code == 201
    assert response.json()["policy"] == "block"

    result = predict(
        admin,
        "https://integration-test.example/login",
    )

    assert result["verdict"] == "phishing"
    assert result["decision_source"] == "blocklist"


def test_update_policy(admin):
    policies = admin.get(f"{ADMIN}/policies").json()

    policy = next(
        p for p in policies
        if p["domain"] == "blocked-phishing.example"
    )

    response = admin.put(
        f"{ADMIN}/policies/{policy['id']}",
        json={
            "domain": policy["domain"],
            "policy": "allow",
            "reason": "Updated policy",
        },
    )

    assert response.status_code == 200

    result = predict(
        admin,
        "https://blocked-phishing.example/login",
    )

    assert result["verdict"] == "benign"
    assert result["decision_source"] == "allowlist"


def test_delete_policy(admin):
    policies = admin.get(f"{ADMIN}/policies").json()
    policy_id = policies[0]["id"]

    response = admin.delete(
        f"{ADMIN}/policies/{policy_id}"
    )

    assert response.status_code == 200
    assert response.json()["deleted"] is True

    remaining = admin.get(
        f"{ADMIN}/policies"
    ).json()

    assert all(
        p["id"] != policy_id for p in remaining
    )


def test_duplicate_policy(admin):
    response = admin.post(
        f"{ADMIN}/policies",
        json={
            "domain": "example.com",
            "policy": "block",
        },
    )
    assert response.status_code == 409


def test_invalid_domain(admin):
    response = admin.post(
        f"{ADMIN}/policies",
        json={
            "domain": "https://invalid.example/path",
            "policy": "allow",
        },
    )
    assert response.status_code == 422


def test_allowlist_subdomain(admin):
    result = predict(
        admin,
        "https://login.example.com/verify",
    )
    assert result["verdict"] == "benign"
    assert result["decision_source"] == "allowlist"


def test_report_workflow(admin):
    result = predict(
        admin,
        "https://blocked-phishing.example/login",
    )

    response = admin.post(
        "/api/v1/reports",
        json={
            "check_id": result["check_id"],
            "report_type": "false_positive",
            "reason": "Integration test",
        },
    )

    assert response.status_code == 201
    report = response.json()
    assert report["status"] == "pending"

    reports = admin.get(f"{ADMIN}/reports").json()
    assert reports[0]["id"] == report["id"]

    response = admin.patch(
        f"{ADMIN}/reports/{report['id']}",
        json={"status": "resolved"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"

    reports = admin.get(f"{ADMIN}/reports").json()
    assert reports[0]["status"] == "resolved"


def test_report_missing_prediction(client):
    response = client.post(
        "/api/v1/reports",
        json={
            "check_id": 999999,
            "report_type": "false_positive",
        },
    )
    assert response.status_code == 404


def test_report_type_mismatch(client):
    result = predict(client, "https://example.com")

    response = client.post(
        "/api/v1/reports",
        json={
            "check_id": result["check_id"],
            "report_type": "false_positive",
        },
    )

    assert response.status_code == 422


def test_invalid_report_status(admin):
    response = admin.patch(
        f"{ADMIN}/reports/1",
        json={"status": "invalid"},
    )
    assert response.status_code == 422


def test_model_metrics(admin):
    response = admin.get(f"{ADMIN}/models")
    assert response.status_code == 200

    models = response.json()
    active = [m for m in models if m["is_active"]]

    assert len(active) == 1
    assert active[0]["version"] == "0.2.0"
    assert active[0]["threshold"] == 0.5

    metrics = active[0]["metrics"]

    assert metrics["held_out_test"]["f1"] >= 0.92
    assert metrics["test_samples"] == 33624
    assert metrics["feature_count"] == 42
    assert metrics["acceptance_target_met"] is True


def test_dashboard_after_predictions(admin):
    predict(admin, "https://example.com")
    predict(admin, "https://blocked-phishing.example")

    data = admin.get(f"{ADMIN}/dashboard").json()

    assert data["total_checks"] == 2
    assert data["benign_checks"] == 1
    assert data["phishing_checks"] == 1

