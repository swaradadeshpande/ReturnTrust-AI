"""Tests for the endpoints added for the React frontend."""

from app.models.db_models import ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER


def _score(client, auth, payload, role=ROLE_ANALYST):
    r = client.post("/api/returns/score", json=payload, headers=auth[role])
    assert r.status_code == 200, r.text
    return r.json()


def test_returns_list_filters_and_total_header(client, auth, high_payload, low_payload):
    _score(client, auth, high_payload)
    _score(client, auth, low_payload)
    r = client.get("/api/returns", headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200
    assert r.headers["x-total-count"] == "2"
    assert len(r.json()) == 2

    r = client.get("/api/returns", params={"customer_id": "CUST-TEST-HIGH"}, headers=auth[ROLE_REVIEWER])
    assert r.headers["x-total-count"] == "1"
    assert r.json()[0]["customer_id"] == "CUST-TEST-HIGH"

    r = client.get("/api/returns", params={"limit": 1, "offset": 1}, headers=auth[ROLE_REVIEWER])
    assert len(r.json()) == 1 and r.headers["x-total-count"] == "2"


def test_return_detail_and_404(client, auth, high_payload):
    _score(client, auth, high_payload)
    first = client.get("/api/returns", headers=auth[ROLE_REVIEWER]).json()[0]
    rid = first.get("return_id") or first.get("id")
    r = client.get(f"/api/returns/{rid}", headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200
    assert client.get("/api/returns/RET-NOPE", headers=auth[ROLE_REVIEWER]).status_code == 404


def test_customers_list_hides_names_and_supports_search(client, auth, high_payload, low_payload):
    _score(client, auth, high_payload)
    _score(client, auth, low_payload)
    r = client.get("/api/customers", headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert all("customer_name" not in c for c in body["items"])
    r = client.get("/api/customers", params={"search": "HIGH"}, headers=auth[ROLE_REVIEWER])
    assert r.json()["total"] == 1


def test_customer_profile_and_timeline(client, auth, high_payload):
    _score(client, auth, high_payload)
    assert client.get("/api/customers/CUST-TEST-HIGH", headers=auth[ROLE_REVIEWER]).status_code == 200
    assert client.get("/api/customers/CUST-TEST-HIGH/timeline", headers=auth[ROLE_REVIEWER]).status_code == 200
    assert client.get("/api/customers/NOBODY", headers=auth[ROLE_REVIEWER]).status_code == 404


def test_dashboard_aggregates_match_scored_data(client, auth, high_payload, low_payload):
    empty = client.get("/api/analytics/dashboard", headers=auth[ROLE_REVIEWER])
    assert empty.status_code == 200 and empty.json()["total_scored"] == 0
    _score(client, auth, high_payload)
    _score(client, auth, low_payload)
    d = client.get("/api/analytics/dashboard", headers=auth[ROLE_REVIEWER]).json()
    assert d["total_scored"] == 2
    assert sum(x["count"] for x in d["decision_distribution"]) == 2
    assert sum(d["risk_histogram"][i]["count"] for i in range(len(d["risk_histogram"]))) == 2
    assert d["case_status_counts"]


def test_audit_filters_and_pagination(client, auth, high_payload):
    _score(client, auth, high_payload)
    r = client.get("/api/audit", headers=auth[ROLE_ANALYST])
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 2
    assert "MODEL_SCORED" in body["available_event_types"]
    r = client.get("/api/audit", params={"event_type": "MODEL_SCORED"}, headers=auth[ROLE_ANALYST])
    assert r.json()["total"] >= 1
    assert all(e["event_type"] == "MODEL_SCORED" for e in r.json()["events"])
    r = client.get("/api/audit", params={"limit": 1}, headers=auth[ROLE_ANALYST])
    assert len(r.json()["events"]) == 1


def test_network_clusters_include_links(client, auth, high_payload):
    for i in range(3):
        p = dict(high_payload, customer_id=f"CUST-NET-{i}", device_id="DEV-SHARED-1")
        _score(client, auth, p)
    r = client.get("/api/network", headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200
    clusters = r.json().get("clusters", r.json())
    assert clusters, "shared device should produce a cluster"
    assert "links" in clusters[0]


def test_demo_sample_return_is_scoreable(client, auth):
    for kind in ("random", "abuse", "legit"):
        r = client.get("/api/demo/sample-return", params={"kind": kind}, headers=auth[ROLE_ANALYST])
        assert r.status_code == 200
        sample = {k: v for k, v in r.json().items() if not k.startswith("_")}
        assert client.post("/api/returns/score", json=sample, headers=auth[ROLE_ANALYST]).status_code == 200


def test_demo_seed_creates_cases(client, auth):
    r = client.post("/api/demo/seed", params={"n": 5}, headers=auth[ROLE_ADMIN])
    assert r.status_code == 200, r.text
    assert client.get("/api/returns", headers=auth[ROLE_ADMIN]).headers["x-total-count"] == "5"


def test_case_assign_rules(client, auth, high_payload):
    case_id = _score(client, auth, high_payload)["case_id"]
    # reviewer may take a case themselves
    r = client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": "reviewer@test.local"}, headers=auth[ROLE_REVIEWER])
    assert r.status_code == 200, r.text
    # reviewer may NOT hand it to someone else
    r = client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": "admin@test.local"}, headers=auth[ROLE_REVIEWER])
    assert r.status_code in (400, 403)
    # admin may reassign
    r = client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": "reviewer@test.local"}, headers=auth[ROLE_ADMIN])
    assert r.status_code == 200
    # unknown assignee / unknown case
    assert client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": "ghost@x.com"}, headers=auth[ROLE_ADMIN]).status_code == 400
    assert client.post("/api/cases/CASE-NOPE/assign", json={"assignee_email": "reviewer@test.local"}, headers=auth[ROLE_ADMIN]).status_code == 404
    # analyst has no assign permission
    assert client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": "reviewer@test.local"}, headers=auth[ROLE_ANALYST]).status_code == 403


def test_cannot_assign_resolved_case(client, auth, high_payload):
    case_id = _score(client, auth, high_payload)["case_id"]
    client.post(f"/api/review/{case_id}", json={"reviewer_decision": "MARK_LEGITIMATE"}, headers=auth[ROLE_REVIEWER])
    r = client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": "reviewer@test.local"}, headers=auth[ROLE_ADMIN])
    assert r.status_code == 400


def test_validation_rejects_overlong_strings(client, auth, high_payload):
    high_payload["customer_id"] = "x" * 500
    assert client.post("/api/returns/score", json=high_payload, headers=auth[ROLE_ANALYST]).status_code == 422


def test_policy_simulator_reproduces_official_numbers_at_official_settings(client, auth):
    """Dashboard (official report) and simulator must agree at the same threshold and assumptions."""
    official = client.get("/api/analytics/financial", headers=auth[ROLE_ANALYST]).json()
    sim = client.get("/api/simulator/policy", headers=auth[ROLE_ANALYST]).json()
    ml = official["ml"]
    assert sim["confusion_matrix"] == {k: ml[k] for k in ("TP", "FP", "FN", "TN")}
    assert sim["financial_impact"]["net_impact"] == ml["net_margin_saved"]
    assert sim["financial_impact"]["fraud_loss_prevented"] == ml["fraud_loss_saved"]
    assert sim["financial_impact"]["false_negative_loss"] == ml["fn_loss"]
    fp_total = sim["financial_impact"]["false_positive_cost"] + sim["financial_impact"]["manual_review_cost"]
    assert fp_total == ml["fp_friction_cost"]
