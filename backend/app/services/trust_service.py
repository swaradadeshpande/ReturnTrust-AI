"""
trust_service.py
-----------------
Feature A: Customer Return Trust Profile
Feature B: Return Risk Timeline

Builds an aggregated, non-punitive risk/trust profile from the return
requests this platform has actually scored for a customer (via the DB) --
not a fabricated full order history, since this system only ever sees
return requests, not a merchant's full order ledger. That limitation is
stated explicitly in the profile's `data_scope_note`.

States are proportional and return-specific by design -- never
"criminal"/"banned" labels. See README "Guardrails".
"""

import datetime as dt

from sqlalchemy import func

from app.models.db_models import Customer, ReturnRequest, RiskAssessment, ReviewDecision, ReviewCase, Feedback

SUSPICIOUS_REASONS = {"Wrong Item Received", "Didn't Fit", "Not as Described"}


def _risk_state(avg_score, confirmed_abuse_count, false_positive_count):
    if confirmed_abuse_count >= 2:
        return "HIGH_RISK"
    if confirmed_abuse_count == 1 or avg_score >= 60:
        return "REVIEW"
    if avg_score >= 35:
        return "WATCH"
    if avg_score < 15 and false_positive_count == 0:
        return "LOW_RISK"
    return "NORMAL"


def get_trust_profile(db, customer_id):
    returns = (
        db.query(ReturnRequest, RiskAssessment)
        .join(RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id)
        .filter(ReturnRequest.customer_id == customer_id)
        .order_by(ReturnRequest.created_at.asc())
        .all()
    )

    if not returns:
        return None

    total_returns = len(returns)
    order_values = [r.order_value for r, _ in returns]
    risk_scores = [a.risk_score for _, a in returns]
    avg_order_value = round(sum(order_values) / total_returns, 2)
    avg_risk_score = round(sum(risk_scores) / total_returns, 2)
    high_value_return_count = sum(1 for v in order_values if v > 5000)
    suspicious_reason_count = sum(1 for r, _ in returns if r.return_reason in SUSPICIOUS_REASONS)

    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    returns_7d = sum(1 for r, _ in returns if (now - r.created_at).days <= 7)
    returns_30d = sum(1 for r, _ in returns if (now - r.created_at).days <= 30)
    returns_90d = sum(1 for r, _ in returns if (now - r.created_at).days <= 90)

    case_ids = [r.return_id for r, _ in returns]
    cases = db.query(ReviewCase).filter(ReviewCase.return_id.in_(case_ids)).all()
    case_id_list = [c.case_id for c in cases]

    decisions = db.query(ReviewDecision).filter(ReviewDecision.case_id.in_(case_id_list)).all()
    feedback = db.query(Feedback).filter(Feedback.case_id.in_(case_id_list)).all()

    confirmed_abuse = sum(1 for f in feedback if f.actual_outcome == "CONFIRMED_ABUSE")
    false_positives = sum(
        1 for d in decisions if d.reviewer_decision == "MARK_LEGITIMATE"
    )
    legitimate_confirmed = sum(1 for f in feedback if f.actual_outcome == "LEGITIMATE")

    # simple, bounded, explainable trust score -- not a black box
    trust_score = 100 - avg_risk_score - (confirmed_abuse * 15) + (legitimate_confirmed * 3)
    trust_score = max(0, min(100, round(trust_score, 1)))

    risk_state = _risk_state(avg_risk_score, confirmed_abuse, false_positives)

    return {
        "customer_id": customer_id,
        "total_returns_observed": total_returns,
        "returns_last_7d": returns_7d,
        "returns_last_30d": returns_30d,
        "returns_last_90d": returns_90d,
        "avg_order_value": avg_order_value,
        "avg_risk_score": avg_risk_score,
        "high_value_return_count": high_value_return_count,
        "suspicious_return_reason_count": suspicious_reason_count,
        "confirmed_abuse_count": confirmed_abuse,
        "false_positive_count": false_positives,
        "legitimate_confirmed_count": legitimate_confirmed,
        "trust_score": trust_score,
        "risk_state": risk_state,
        "data_scope_note": (
            "Based only on return requests this platform has scored for this customer -- "
            "not a full order history, which this system does not have access to."
        ),
    }


def get_timeline(db, customer_id):
    rows = (
        db.query(ReturnRequest, RiskAssessment, ReviewCase)
        .join(RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id)
        .outerjoin(ReviewCase, ReviewCase.return_id == ReturnRequest.return_id)
        .filter(ReturnRequest.customer_id == customer_id)
        .order_by(ReturnRequest.created_at.asc())
        .all()
    )

    timeline = []
    for rr, assessment, case in rows:
        timeline.append({
            "return_id": rr.return_id,
            "timestamp": rr.created_at.isoformat(),
            "product_category": rr.product_category,
            "order_value": rr.order_value,
            "risk_score": assessment.risk_score,
            "decision": assessment.decision,
            "case_id": case.case_id if case else None,
            "case_status": case.status if case else None,
        })
    return timeline


def list_customers(db, search=None, limit=100, offset=0):
    """One row per customer that has at least one scored return, with a quick
    risk summary. Deliberately excludes customer_name (demo-only PII) -- see
    docs/PRIVACY.md."""
    q = (
        db.query(
            ReturnRequest.customer_id.label("customer_id"),
            func.count(ReturnRequest.return_id).label("total_returns"),
            func.avg(RiskAssessment.risk_score).label("avg_risk_score"),
            func.max(RiskAssessment.risk_score).label("max_risk_score"),
            func.sum(ReturnRequest.order_value).label("total_return_value"),
            func.max(ReturnRequest.created_at).label("last_return_at"),
        )
        .join(RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id)
        .group_by(ReturnRequest.customer_id)
    )
    if search:
        q = q.filter(ReturnRequest.customer_id.ilike(f"%{search}%"))

    total = q.count()
    rows = q.order_by(func.max(RiskAssessment.risk_score).desc(), ReturnRequest.customer_id.asc()).offset(offset).limit(limit).all()

    customers = {
        c.customer_id: c
        for c in db.query(Customer).filter(Customer.customer_id.in_([r.customer_id for r in rows])).all()
    } if rows else {}

    items = []
    for r in rows:
        c = customers.get(r.customer_id)
        items.append({
            "customer_id": r.customer_id,
            "city": c.city if c else None,
            "account_age_days": c.account_age_days if c else None,
            "total_returns": int(r.total_returns),
            "avg_risk_score": round(float(r.avg_risk_score or 0), 1),
            "max_risk_score": round(float(r.max_risk_score or 0), 1),
            "total_return_value": round(float(r.total_return_value or 0), 2),
            "last_return_at": r.last_return_at.isoformat() if r.last_return_at else None,
        })
    return {"total": total, "items": items}
