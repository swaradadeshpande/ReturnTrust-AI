"""The 12-step end-to-end workflow, exercised through the real HTTP API and database."""

from sqlalchemy import select

from app.models.db_models import AuditLog, ReviewCase, ReviewDecision
from app.models.db_models import ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER
from app.storage.db import SessionLocal
from tests.conftest import PASSWORD, USERS


def test_full_workflow(client, db, high_payload):
    # 1. user logs in
    email = USERS[ROLE_ANALYST][0]
    r = client.post("/api/auth/login", data={"username": email, "password": PASSWORD})
    assert r.status_code == 200
    analyst = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/api/auth/me", headers=analyst).json()["email"] == email

    before = client.get("/api/analytics/dashboard", headers=analyst).json()
    assert before["total_scored"] == 0

    # 2-6. submit return -> FastAPI -> XGBoost -> SHAP -> decision
    scored = client.post("/api/returns/score", json=high_payload, headers=analyst).json()
    assert 0 <= scored["risk_score"] <= 1 or 0 <= scored["risk_score"] <= 100
    assert scored["decision"]
    assert len(scored["top_risk_drivers"]) >= 3
    assert all("feature" in d or "name" in d for d in scored["top_risk_drivers"])

    # 7. case created / retrievable
    case_id = scored["case_id"]
    rev_email, rev_pw = USERS[ROLE_REVIEWER][0], PASSWORD
    tok = client.post("/api/auth/login", data={"username": rev_email, "password": rev_pw}).json()["access_token"]
    reviewer = {"Authorization": f"Bearer {tok}"}
    assert client.get(f"/api/cases/{case_id}", headers=reviewer).json()["case_summary"]["status"] in {"NEW", "HIGH_RISK", "HUMAN_REVIEW"}
    assert any(c["case_id"] == case_id for c in client.get("/api/cases", headers=reviewer).json())

    # 8. reviewer investigates (claims the case, reads detail + customer profile)
    assert client.post(f"/api/cases/{case_id}/assign", json={"assignee_email": rev_email}, headers=reviewer).status_code == 200
    detail = client.get(f"/api/cases/{case_id}", headers=reviewer).json()
    assert detail["shap_drivers"]
    assert client.get(f"/api/customers/{high_payload['customer_id']}", headers=reviewer).status_code == 200

    # 9. reviewer records a decision (identity comes from the token, not the body)
    r = client.post(f"/api/review/{case_id}", headers=reviewer,
                    json={"reviewer_decision": "MARK_CONFIRMED_ABUSE", "reviewer_notes": "device shared by 6 accounts", "reviewer": "someone-else"})
    assert r.status_code == 200, r.text
    assert r.json()["new_status"] == "RESOLVED"

    # 10. persisted in the database (checked directly, not through the API)
    s = SessionLocal()
    try:
        case = s.scalars(select(ReviewCase).where(ReviewCase.case_id == case_id)).one()
        assert case.status == "RESOLVED"
        decisions = s.scalars(select(ReviewDecision).where(ReviewDecision.case_id == case_id)).all()
        assert len(decisions) == 1
        assert decisions[0].reviewer == rev_email
        assert decisions[0].reviewer_decision == "MARK_CONFIRMED_ABUSE"

        # 11. audit log
        events = {e.event_type for e in s.scalars(select(AuditLog).where(AuditLog.case_id == case_id)).all()}
        assert {"CASE_CREATED", "MODEL_SCORED"} <= events
        assert {"CASE_ASSIGNED", "REVIEWER_DECISION"} <= events, events
        actors = {e.actor for e in s.scalars(select(AuditLog).where(AuditLog.case_id == case_id)).all()}
        assert rev_email in actors
    finally:
        s.close()

    # 12. dashboard reflects the update
    after = client.get("/api/analytics/dashboard", headers=reviewer).json()
    assert after["total_scored"] == 1
    statuses = {x["status"]: x["count"] for x in after["case_status_counts"]}
    assert statuses.get("RESOLVED") == 1
    assert not any(c["case_id"] == case_id for c in after["top_open_cases"])
