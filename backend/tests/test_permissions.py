"""
Backend authorization. The frontend hides controls, but THESE tests are what
prove the server enforces permissions on its own.
"""

import pytest

from app.models.db_models import ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER
from tests.conftest import USERS

A, N, R = ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER

# (method, path, {role: expected status}) for requests that need no pre-existing data.
READ_MATRIX = [
    ("/api/returns", {A: 200, N: 200, R: 200}),
    ("/api/customers", {A: 200, N: 200, R: 200}),
    ("/api/cases", {A: 200, N: 200, R: 200}),
    ("/api/analytics/overview", {A: 200, N: 200, R: 200}),
    ("/api/analytics/dashboard", {A: 200, N: 200, R: 200}),
    ("/api/analytics/financial", {A: 200, N: 200, R: 403}),
    ("/api/analytics/model", {A: 200, N: 200, R: 403}),
    ("/api/analytics/monitoring", {A: 200, N: 200, R: 403}),
    ("/api/network", {A: 200, N: 200, R: 200}),
    ("/api/model/info", {A: 200, N: 200, R: 200}),
    ("/api/simulator/policy", {A: 200, N: 200, R: 403}),
    ("/api/audit", {A: 200, N: 200, R: 403}),
    ("/api/users", {A: 200, N: 403, R: 403}),
    ("/api/users/roles", {A: 200, N: 403, R: 403}),
    ("/api/demo/sample-return", {A: 200, N: 200, R: 403}),
]


@pytest.mark.parametrize("path,expected", READ_MATRIX, ids=[p for p, _ in READ_MATRIX])
def test_read_endpoint_role_matrix(client, auth, path, expected):
    for role, status in expected.items():
        r = client.get(path, headers=auth[role])
        assert r.status_code == status, f"{role} GET {path}: expected {status}, got {r.status_code}"


def test_score_requires_analyst_or_admin(client, auth, low_payload):
    assert client.post("/api/returns/score", json=low_payload, headers=auth[R]).status_code == 403
    assert client.post("/api/returns/score", json=low_payload, headers=auth[N]).status_code == 200
    assert client.post("/api/returns/score", json=low_payload, headers=auth[A]).status_code == 200


def test_whatif_requires_simulator_permission(client, auth, low_payload):
    assert client.post("/api/simulator/whatif", json=low_payload, headers=auth[R]).status_code == 403
    assert client.post("/api/simulator/whatif", json=low_payload, headers=auth[N]).status_code == 200


def test_demo_seed_requires_demo_permission(client, auth):
    assert client.post("/api/demo/seed?n=1", headers=auth[R]).status_code == 403


def test_only_reviewer_or_admin_can_decide_cases(client, auth, high_payload):
    case_id = client.post("/api/returns/score", json=high_payload, headers=auth[N]).json()["case_id"]
    body = {"reviewer_decision": "APPROVE"}
    assert client.post(f"/api/review/{case_id}", json=body, headers=auth[N]).status_code == 403   # separation of duties
    assert client.post(f"/api/review/{case_id}/feedback", json={"actual_outcome": "LEGITIMATE"}, headers=auth[N]).status_code == 403
    assert client.post(f"/api/review/{case_id}", json=body, headers=auth[R]).status_code == 200
    assert client.post(f"/api/review/{case_id}", json=body, headers=auth[A]).status_code == 200


def test_only_reviewer_or_admin_can_assign_cases(client, auth, high_payload):
    case_id = client.post("/api/returns/score", json=high_payload, headers=auth[N]).json()["case_id"]
    assert client.post(f"/api/cases/{case_id}/assign", json={}, headers=auth[N]).status_code == 403
    assert client.post(f"/api/cases/{case_id}/assign", json={}, headers=auth[R]).status_code == 200


def test_user_management_is_admin_only(client, auth):
    body = {"email": "new@test.local", "full_name": "New", "password": "Valid-Passw0rd!", "role": R}
    assert client.post("/api/users", json=body, headers=auth[N]).status_code == 403
    assert client.post("/api/users", json=body, headers=auth[R]).status_code == 403
    assert client.post("/api/users", json=body, headers=auth[A]).status_code == 201


def test_reviewer_identity_cannot_be_spoofed(client, auth, high_payload):
    case_id = client.post("/api/returns/score", json=high_payload, headers=auth[N]).json()["case_id"]
    client.post(f"/api/review/{case_id}", headers=auth[R],
                json={"reviewer_decision": "REJECT", "reviewer": "someone.else@evil.test"})
    decision = client.get(f"/api/cases/{case_id}", headers=auth[A]).json()["human_decisions"][0]
    assert decision["reviewer"] == USERS[R][0]
    audit = client.get(f"/api/audit?case_id={case_id}&event_type=REVIEWER_DECISION", headers=auth[A]).json()["events"]
    assert audit[0]["actor"] == USERS[R][0]


def test_no_route_is_accidentally_public(client):
    """Every operation in the OpenAPI schema must declare a security requirement,
    except an explicit allow-list. Fails if someone adds a route and forgets auth."""
    PUBLIC = {("GET", "/"), ("GET", "/api/health"), ("POST", "/api/auth/login")}
    spec = client.get("/openapi.json").json()
    unprotected = set()
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            if method.upper() in {"GET", "POST", "PATCH", "PUT", "DELETE"} and not op.get("security"):
                unprotected.add((method.upper(), path))
    assert unprotected == PUBLIC, f"unexpected public routes: {unprotected - PUBLIC}; missing: {PUBLIC - unprotected}"


def test_permission_names_used_by_routes_all_exist():
    from app.auth.permissions import ALL_PERMISSIONS, ROLE_PERMISSIONS
    for role, perms in ROLE_PERMISSIONS.items():
        assert perms <= ALL_PERMISSIONS, role
    assert ROLE_PERMISSIONS[A] == ALL_PERMISSIONS
