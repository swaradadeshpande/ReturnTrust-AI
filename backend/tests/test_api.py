"""
API-level integration tests using FastAPI's TestClient. Each test that
needs a clean database gets its own via monkeypatched DB path, so these
don't collide with a developer's real risk_platform.db.
"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch):
    """Fresh app + fresh temp SQLite DB per test."""
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "test.db")

    # Patch config BEFORE importing app modules that read it at import time.
    import app.config as config
    monkeypatch.setattr(config, "DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setattr(config, "DB_PATH", type(config.DB_PATH)(db_path))

    # storage.db reads DATABASE_URL at import time, so reload it fresh.
    import importlib
    import app.storage.db as db_module
    importlib.reload(db_module)

    from app.main import app
    with TestClient(app) as c:
        yield c


VALID_PAYLOAD = {
    "customer_id": "CUST-API-TEST",
    "account_age_days": 12, "city_tier": "Tier-1", "city": "Mumbai", "pincode": "411001",
    "payment_mode": "COD", "product_category": "Electronics", "order_value": 18500.0,
    "days_to_return": 1, "return_reason": "Wrong Item Received", "return_ratio_30d": 0.71,
    "cod_to_prepaid_ratio": 0.88, "device_id_user_count": 4, "category_risk_score": 0.8,
    "zip_code_fraud_rate": 0.41,
}


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_score_return_valid_payload(client):
    r = client.post("/api/returns/score", json=VALID_PAYLOAD)
    assert r.status_code == 200
    body = r.json()
    assert "risk_score" in body
    assert "case_id" in body
    assert body["decision"] in {"APPROVE_RETURN", "REQUIRE_INSPECTION_PROOF", "DISABLE_COD", "REJECT_RETURN"}


def test_score_return_invalid_payload_missing_fields(client):
    r = client.post("/api/returns/score", json={"order_value": 100})
    assert r.status_code == 422  # FastAPI/Pydantic validation error


def test_score_return_invalid_payload_wrong_type(client):
    bad = dict(VALID_PAYLOAD)
    bad["order_value"] = "not-a-number"
    r = client.post("/api/returns/score", json=bad)
    assert r.status_code == 422


def test_case_created_after_scoring(client):
    r = client.post("/api/returns/score", json=VALID_PAYLOAD)
    case_id = r.json()["case_id"]

    r2 = client.get(f"/api/cases/{case_id}")
    assert r2.status_code == 200
    detail = r2.json()
    assert detail["case_summary"]["case_id"] == case_id


def test_case_not_found_returns_404(client):
    r = client.get("/api/cases/CASE-DOES-NOT-EXIST")
    assert r.status_code == 404


def test_analytics_overview_works_with_no_data(client):
    r = client.get("/api/analytics/overview")
    assert r.status_code == 200
    assert r.json()["total_return_requests"] == 0


def test_review_endpoint_rejects_invalid_decision(client):
    r = client.post("/api/returns/score", json=VALID_PAYLOAD)
    case_id = r.json()["case_id"]

    r2 = client.post(f"/api/review/{case_id}", json={"reviewer_decision": "NOT_A_REAL_DECISION"})
    assert r2.status_code == 400


def test_review_endpoint_accepts_valid_decision(client):
    r = client.post("/api/returns/score", json=VALID_PAYLOAD)
    case_id = r.json()["case_id"]

    r2 = client.post(f"/api/review/{case_id}", json={
        "reviewer_decision": "MARK_LEGITIMATE", "reviewer_notes": "checked manually",
    })
    assert r2.status_code == 200
    assert r2.json()["new_status"] == "RESOLVED"


def test_simulator_whatif_does_not_persist(client):
    r = client.post("/api/simulator/whatif", json=VALID_PAYLOAD)
    assert r.status_code == 200
    assert "case_id" not in r.json()

    overview = client.get("/api/analytics/overview").json()
    assert overview["total_return_requests"] == 0
