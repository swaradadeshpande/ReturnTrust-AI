"""API-level integration tests (authenticated) against the real test database."""

from app.models.db_models import ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER


def test_health_is_public_and_reports_database(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "up"


def test_score_return_valid_payload(client, auth, high_payload):
    r = client.post("/api/returns/score", json=high_payload, headers=auth[ROLE_ANALYST])
    assert r.status_code == 200, r.text
    body = r.json()
    assert "risk_score" in body and "case_id" in body
    assert body["decision"] in {"APPROVE_RETURN", "REQUIRE_INSPECTION_PROOF", "DISABLE_COD", "REJECT_RETURN"}
    assert len(body["top_risk_drivers"]) >= 3
    assert set(body["risk_decomposition"]) == {"behavioral", "transaction", "network", "product"}


def test_score_return_invalid_payload_missing_fields(client, auth):
    r = client.post("/api/returns/score", json={"order_value": 100}, headers=auth[ROLE_ANALYST])
    assert r.status_code == 422


def test_score_return_invalid_payload_wrong_type(client, auth, high_payload):
    high_payload["order_value"] = "not-a-number"
    r = client.post("/api/returns/score", json=high_payload, headers=auth[ROLE_ANALYST])
    assert r.status_code == 422


def test_score_return_rejects_out_of_range_values(client, auth, high_payload):
    for field, bad in [("return_ratio_30d", 1.5), ("order_value", -5), ("days_to_return", -1),
                       ("device_id_user_count", 0), ("account_age_days", -3), ("zip_code_fraud_rate", 2)]:
        payload = dict(high_payload, **{field: bad})
        r = client.post("/api/returns/score", json=payload, headers=auth[ROLE_ANALYST])
        assert r.status_code == 422, f"{field}={bad} should be rejected"


def test_case_created_after_scoring(client, auth, high_payload):
    case_id = client.post("/api/returns/score", json=high_payload, headers=auth[ROLE_ANALYST]).json()["case_id"]
    r = client.get(f"/api/cases/{case_id}", headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200
    detail = r.json()
    assert detail["case_summary"]["case_id"] == case_id
    assert detail["intervention"]["intervention"]
    assert len(detail["shap_drivers"]) >= 3


def test_case_not_found_returns_404(client, auth):
    assert client.get("/api/cases/CASE-DOES-NOT-EXIST", headers=auth[ROLE_REVIEWER]).status_code == 404


def test_analytics_overview_works_with_no_data(client, auth):
    r = client.get("/api/analytics/overview", headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200
    assert r.json()["total_return_requests"] == 0


def test_review_endpoint_rejects_invalid_decision(client, auth, high_payload):
    case_id = client.post("/api/returns/score", json=high_payload, headers=auth[ROLE_ANALYST]).json()["case_id"]
    r = client.post(f"/api/review/{case_id}", json={"reviewer_decision": "NOT_A_REAL_DECISION"}, headers=auth[ROLE_REVIEWER])
    assert r.status_code == 400


def test_review_endpoint_accepts_valid_decision(client, auth, high_payload):
    case_id = client.post("/api/returns/score", json=high_payload, headers=auth[ROLE_ANALYST]).json()["case_id"]
    r = client.post(f"/api/review/{case_id}", headers=auth[ROLE_REVIEWER],
                    json={"reviewer_decision": "MARK_LEGITIMATE", "reviewer_notes": "checked manually"})
    assert r.status_code == 200
    assert r.json()["new_status"] == "RESOLVED"


def test_simulator_whatif_does_not_persist(client, auth, high_payload):
    r = client.post("/api/simulator/whatif", json=high_payload, headers=auth[ROLE_ANALYST])
    assert r.status_code == 200
    assert "case_id" not in r.json()
    assert client.get("/api/analytics/overview", headers=auth[ROLE_ADMIN]).json()["total_return_requests"] == 0
