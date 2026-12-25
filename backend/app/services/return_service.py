"""
return_service.py
-----------------
Read-side queries for return requests (the write side -- scoring -- lives in
scoring_service). Keeps SQL out of the API routes.
"""

from sqlalchemy import or_

from app.models.db_models import ReturnRequest, ReviewCase, RiskAssessment


def list_returns(db, limit=50, offset=0, decision=None, customer_id=None,
                 min_score=None, max_score=None, search=None):
    """Returns (items, total_matching)."""
    q = (
        db.query(ReturnRequest, RiskAssessment, ReviewCase)
        .join(RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id)
        .outerjoin(ReviewCase, ReviewCase.return_id == ReturnRequest.return_id)
    )
    if decision:
        q = q.filter(RiskAssessment.decision == decision)
    if customer_id:
        q = q.filter(ReturnRequest.customer_id == customer_id)
    if min_score is not None:
        q = q.filter(RiskAssessment.risk_score >= min_score)
    if max_score is not None:
        q = q.filter(RiskAssessment.risk_score <= max_score)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(
            ReturnRequest.return_id.ilike(like),
            ReturnRequest.customer_id.ilike(like),
            ReturnRequest.order_id.ilike(like),
        ))

    total = q.count()
    rows = q.order_by(ReturnRequest.created_at.desc(), ReturnRequest.return_id.asc()).offset(offset).limit(limit).all()

    items = [
        {
            "return_id": rr.return_id,
            "customer_id": rr.customer_id,
            "order_id": rr.order_id,
            "product_category": rr.product_category,
            "payment_mode": rr.payment_mode,
            "return_reason": rr.return_reason,
            "order_value": rr.order_value,
            "risk_score": a.risk_score,
            "decision": a.decision,
            "requires_human_confirmation": a.requires_human_confirmation,
            "case_id": case.case_id if case else None,
            "case_status": case.status if case else None,
            "created_at": rr.created_at.isoformat(),
        }
        for rr, a, case in rows
    ]
    return items, total


def get_return(db, return_id):
    row = (
        db.query(ReturnRequest, ReviewCase)
        .outerjoin(ReviewCase, ReviewCase.return_id == ReturnRequest.return_id)
        .filter(ReturnRequest.return_id == return_id)
        .first()
    )
    if not row:
        return None
    rr, case = row
    assessment = (
        db.query(RiskAssessment)
        .filter_by(return_id=return_id)
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )
    return {
        "return_id": rr.return_id,
        "customer_id": rr.customer_id,
        "order_id": rr.order_id,
        "product_category": rr.product_category,
        "order_value": rr.order_value,
        "payment_mode": rr.payment_mode,
        "return_reason": rr.return_reason,
        "risk_score": assessment.risk_score if assessment else None,
        "decision": assessment.decision if assessment else None,
        "case_id": case.case_id if case else None,
        "case_status": case.status if case else None,
    }
